"""Numbers for the v8 methodology from a December workbook (path in argv[1]) and the stored past-episode summary."""
import json, sys, openpyxl
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
f2 = lambda v: f"{100*v:.2f}"
lt = {(r[0], r[1]): r for r in wb['Labour totals'].iter_rows(min_row=3, values_only=True) if r[0]}
FC = [k for k in lt if k[0].startswith('C3S forecast')][0][0]
N = {}
for key, sec in (('ag', 'Agriculture'), ('el', 'Electricity'), ('ot', 'Other sectors')):
    r = lt[(FC, sec)]
    N[key], N[key+'_lo'], N[key+'_hi'], N[key+'_st'] = f2(r[2]), f2(r[3]), f2(r[4]), f2(r[5])
wc = {r[0]: r for r in wb['Worst case totals'].iter_rows(min_row=3, values_only=True) if r[0]}
for key, ch in (('ag', 'Labour: agriculture'), ('el', 'Labour: electricity'), ('ot', 'Labour: other sectors')):
    N[key+'98'], N[key+'w'] = f2(wc[ch][2]), f2(wc[ch][3])
lq = {(r[0], r[1]): r for r in wb['Labour quarterly shocks'].iter_rows(min_row=3, values_only=True) if r[0]}
pe = {(r[0], r[1]): r for r in wb['Past episodes totals'].iter_rows(min_row=3, values_only=True) if r[0]}
ag = 'Labour productivity, agriculture'
S = ['1991–92', '1997–98', '2015–16']
import statistics as st
N['pe_strong_new'] = f"{100*st.mean(pe[(e, ag)][2] for e in S):.1f}"
N['pe_strong_obs'] = f"{100*st.mean(pe[(e, ag)][6] for e in S):.1f}"
eps = sorted({k[0] for k in pe})
N['pe_mae_new'] = f"{100*st.mean(abs(pe[(e, ag)][2]-pe[(e, ag)][6]) for e in eps if pe[(e, ag)][6] is not None):.1f}"
N['pe98_new'], N['pe98_obs'] = f"{100*pe[('1997–98', ag)][2]:.1f}", f"{100*pe[('1997–98', ag)][6]:.1f}"
N['pe23_new'], N['pe23_obs'] = f"{100*pe[('2023–24', ag)][2]:.1f}", f"{100*pe[('2023–24', ag)][6]:.1f}"
N.update(json.load(open(sys.argv[2])))   # values not in the workbook
print(json.dumps(N, ensure_ascii=False, indent=0))
