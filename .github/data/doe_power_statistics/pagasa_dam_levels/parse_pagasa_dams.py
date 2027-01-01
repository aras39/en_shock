"""Parse PAGASA "Dam Water Level Update" tables (page text copied from Wayback Machine captures of
www.pagasa.dost.gov.ph/flood) into one CSV.

Usage: python3 parse_pagasa_dams.py SRC_DIR OUT_CSV
Each table gives, for each dam, the reading of the observation day and of the day before (both at 06:00 or
08:00): reservoir water level (RWL), normal high water level (NHWL) and rule curve elevation (m).
Zero NHWL or rule curve (Ipo, La Mesa, Caliraya) means PAGASA gives none; they are left empty.
"""
import csv, glob, os, re, sys
from datetime import datetime

MON = {m: i for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], 1)}
DAMS = ['Angat', 'Ipo', 'La Mesa', 'Ambuklao', 'Binga', 'San Roque', 'Pantabangan', 'Magat Dam', 'Caliraya']
NUM = r'(-?\d+(?:\.\d+)?)'
ROW1 = re.compile(r'^(' + '|'.join(DAMS) + r')\s+\d{1,2}:\d{2}\s*AM\s+' + NUM + r'\s+24\s+' + NUM + r'\s+' + NUM + r'\s+' + NUM + r'\s+' + NUM + r'\s+' + NUM)
ROW2 = re.compile(r'^\d{1,2}:\d{2}\s*am\s+' + NUM + r'\s+' + NUM + r'\s+' + NUM + r'\s+' + NUM)
DAY = re.compile(r'^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)-(\d{1,2})\s*$')
HEAD = re.compile(r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(\d{4})')


def val(x):
    x = float(x)
    return '' if x == 0 else x


def parse(path):
    lines = [l.strip() for l in open(path, encoding='utf-8', errors='ignore')]
    text = '\n'.join(lines)
    src = os.path.basename(path)
    if 'Dam,date,RWL_m' in text:                      # table typed from the page as CSV
        h = HEAD.search(text)
        rows = []
        for l in lines:
            p = l.split(',')
            if len(p) == 5 and p[0] in DAMS:
                rows.append(dict(dam=p[0].replace(' Dam', ''), date=p[1], rwl_m=float(p[2]), nhwl_m=p[3] and float(p[3]),
                                 rule_curve_m=p[4] and float(p[4]), table_date=datetime.strptime(' '.join(h.groups()), '%B %d %Y').date().isoformat(), source_file=src))
        return rows
    h = HEAD.search(text[text.find('Dam Water Level Update'):])
    tdate = datetime.strptime(' '.join(h.groups()), '%B %d %Y').date()
    rows, cur, pending = [], None, None
    for l in lines:
        m = ROW1.match(l)
        if m:
            cur = m.group(1).replace(' Dam', '')
            rwl, dev, nhwl, dnhwl, rc, drc = m.groups()[1:]
            pending = dict(dam=cur, rwl_m=float(rwl), nhwl_m=val(nhwl), rule_curve_m=val(rc))
            continue
        m = ROW2.match(l)
        if m and cur:
            rwl, dnhwl, rc, drc = m.groups()
            pending = dict(dam=cur, rwl_m=float(rwl), nhwl_m=round(float(rwl) - float(dnhwl), 2) if float(dnhwl) else '', rule_curve_m=val(rc))
            continue
        m = DAY.match(l)
        if m and pending:
            d = datetime(tdate.year if not (tdate.month == 1 and m.group(1) == 'Dec') else tdate.year - 1, MON[m.group(1)], int(m.group(2))).date()
            pending.update(date=d.isoformat(), table_date=tdate.isoformat(), source_file=src)
            rows.append(pending); pending = None
    return rows


def main(src, out):
    allrows = []
    for f in sorted(glob.glob(os.path.join(src, 'raw_*.txt'))):
        allrows += parse(f)
    seen, res = set(), []
    for r in allrows:
        k = (r['dam'], r['date'])
        if k not in seen:
            seen.add(k); res.append(r)
    res.sort(key=lambda r: (r['dam'], r['date']))
    with open(out, 'w', newline='') as fh:
        w = csv.DictWriter(fh, ['dam', 'date', 'rwl_m', 'nhwl_m', 'rule_curve_m', 'table_date', 'source_file'])
        w.writeheader(); w.writerows(res)
    print(len(res), 'dam-days from', len(glob.glob(os.path.join(src, 'raw_*.txt'))), 'pages')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
