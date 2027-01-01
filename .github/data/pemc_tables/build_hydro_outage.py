"""Hydro outages from the outage lists of the PEMC monthly reports (page texts), 2017-2026.

Usage: python3 build_hydro_outage.py PAGE_TEXT_DIR OUT_DIR
Each hydro row (starting "HYD") gives plant/unit, MW, date out, date in (blank if still out) and cause.
Water-related: cause mentions water supply/level/inflow, reservoir, forebay or low elevation, hydrological
constraints, rule curve or drought (leaks and cooling water excluded). Overlapping outages of one unit are merged.
Average MW out = MW-days within the billing period (26th to 25th) / days in the period.
"""
import glob, os, re, sys
import pandas as pd

ROW = re.compile(r'^\s*HYD\s+(?P<plant>.+?)\s+(?P<mw>\d+(?:\.\d+)?)\s+(?P<out>\d{1,2}/\d{1,2}/\d{4})\s+(?P<tout>\d{1,2}:\d{2})'
                 r'(?:\s+(?P<inn>\d{1,2}/\d{1,2}/\d{4})\s+(?P<tin>\d{1,2}:\d{2}))?\s*(?P<rest>.*)$')
WATER = re.compile(r'(?<!cooling )water|hydrolog|reservoir|inflow|drought|el ni|rule curve|(?:low|forebay|water|reservoir) elevation|low elevation', re.I)


def avg_mw(g):
    ps, pe = g.p_start.iloc[0], g.p_end.iloc[0]
    tot = 0.0
    for _, gu in g.groupby('unit'):
        iv = sorted((max(a, ps), min(b, pe)) for a, b in zip(gu.t_out, gu.t_in.fillna(pe)) if pd.notna(a))
        mw, cur = gu.mw.max(), None
        for a, b in iv:
            if b <= a:
                continue
            if cur and a <= cur[1]:
                cur = (cur[0], max(cur[1], b))
            else:
                if cur:
                    tot += mw * (cur[1] - cur[0]).total_seconds() / 86400
                cur = (a, b)
        if cur:
            tot += mw * (cur[1] - cur[0]).total_seconds() / 86400
    return round(tot / (pe - ps).days, 1)


def main(pt, out):
    recs = []
    for d in sorted(glob.glob(os.path.join(pt, '*/'))):
        rep = os.path.basename(d.rstrip('/'))
        m = re.search(r'(\d{4})[-_](\d{2})', rep)
        for f in sorted(glob.glob(os.path.join(d, 'p*.txt'))):
            for line in open(f, errors='ignore'):
                r = ROW.match(re.sub(r'[ \t]+', ' ', line))
                if r:
                    recs.append(dict(report=rep, billing_month=f'{m.group(1)}-{m.group(2)}', page=os.path.basename(f)[1:4], **r.groupdict()))
    o = pd.DataFrame(recs)
    o['mw'] = o.mw.astype(float)
    o['water_related'] = o.rest.str.contains(WATER) & ~o.rest.str.contains(r'leak|cooling', case=False, regex=True)
    o['t_out'] = pd.to_datetime(o.out + ' ' + o.tout, format='%m/%d/%Y %H:%M', errors='coerce')
    o['t_in'] = pd.to_datetime(o.inn + ' ' + o.tin, format='%m/%d/%Y %H:%M', errors='coerce')
    o = o.drop_duplicates(['report', 'plant', 'mw', 'out', 'tout'])
    bm = pd.PeriodIndex(o.billing_month, freq='M')
    o['p_start'] = (bm - 1).to_timestamp() + pd.Timedelta(days=25)
    o['p_end'] = bm.to_timestamp() + pd.Timedelta(days=25)
    o['unit'] = o.plant.str.replace(r'\s+', ' ', regex=True).str.strip()
    res = [dict(billing_month=b, hydro_outage_rows=len(g), water_rows=int(g.water_related.sum()),
                hydro_mw_out_avg_all_causes=avg_mw(g),
                hydro_mw_out_avg_water=avg_mw(g[g.water_related]) if g.water_related.any() else 0.0,
                source_report=g.report.iloc[0]) for b, g in o.groupby('billing_month')]
    o.to_csv(os.path.join(out, 'pemc_hydro_outage_rows.csv'), index=False)
    pd.DataFrame(res).to_csv(os.path.join(out, 'pemc_hydro_outage_by_month.csv'), index=False)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
