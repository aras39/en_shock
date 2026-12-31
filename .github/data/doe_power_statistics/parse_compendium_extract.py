# Extract the electricity tables (section 5) of the DOE Compendium of Philippine Energy Statistics 1990-2021.
# Each table is a two-page spread; numbers are right-aligned, so columns are found by clustering the right edges
# of the numeric words of the 32 year rows (1990-2021) on each page. Blank cells stay empty, "-" becomes 0.
import re, sys, pdfplumber, numpy as np
NUM = re.compile(r'^-?[\d,]+(\.\d+)?$|^-$')
def page_matrix(pdf, pno):
    page = pdf.pages[pno - 1]
    words = [w for w in page.extract_words(keep_blank_chars=False) if NUM.match(w['text'])]
    # group words into lines by top
    lines = {}
    for w in words:
        key = round(w['top'] / 3)
        lines.setdefault(key, []).append(w)
    rows = [sorted(v, key=lambda w: w['x0']) for k, v in sorted(lines.items())]
    # data rows: >=3 numeric words; drop page numbers etc.
    rows = [r for r in rows if len(r) >= 3]
    years = None
    if all(re.fullmatch(r'(19|20)\d\d', r[0]['text']) for r in rows[:5]):
        years = [int(r[0]['text']) for r in rows]; rows = [r[1:] for r in rows]
    edges = sorted(w['x1'] for r in rows for w in r)
    cols = []
    for e in edges:
        if not cols or e - cols[-1][-1] > 12: cols.append([e])
        else: cols[-1].append(e)
    centers = [np.median(c) for c in cols]
    M = []
    for r in rows:
        v = [None] * len(centers)
        for w in r:
            j = int(np.argmin([abs(w['x1'] - c) for c in centers]))
            t = w['text']; v[j] = 0.0 if t == '-' else float(t.replace(',', ''))
        M.append(v)
    return years, M
if __name__ == '__main__':
    with pdfplumber.open(sys.argv[1]) as pdf:
        for p in map(int, sys.argv[2:]):
            y, M = page_matrix(pdf, p)
            print(f'p{p}: rows {len(M)} cols {len(M[0]) if M else 0} years {y[0] if y else None}-{y[-1] if y else None}')
            for r in M[:2] + M[-1:]: print('   ', r)
