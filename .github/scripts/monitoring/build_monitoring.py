"""Monitoring workbook of the current El Nino: the delivered shocks against what happened (for UNDRR; not a model
input and not part of the DEFINE-PH workbook). Also keeps a history of every month's results, so that revisions of
PSA data and of the preliminary ERA5T weather can be traced.

Usage: python build_monitoring.py MONTH(YYYY-MM) DEFINE_PH_WORKBOOK FOOD_CSV LABOUR_CSV EPISODES_CSV HISTORY_CSV OUT_XLSX
FOOD_CSV or LABOUR_CSV may be '-' when that part could not be computed this month; the history then keeps the
previous month's rows for it and the workbook says so.
"""
import sys
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

month, wb_in, food_csv, lab_csv, ep_csv, hist_csv, out = sys.argv[1:8]
B, N = Font(bold=True, size=10), Font(size=10)
T = Font(bold=True, size=12)
HEAD = PatternFill("solid", fgColor="F3F3F3")
WRAP = Alignment(wrap_text=True, vertical="top")


def delivered(sheet, col):
    ws = openpyxl.load_workbook(wb_in, data_only=True)[sheet]
    hdr = [c.value for c in ws[2]]
    return {r[1]: r[hdr.index(col)] for r in ws.iter_rows(min_row=3, values_only=True)
            if r[0] and str(r[0]).startswith("C3S forecast")}


def put(ws, r, c, v, font=N, fmt=None, fill=None, wrap=False):
    x = ws.cell(r, c, v)
    x.font = font
    if fmt:
        x.number_format = fmt
    if fill:
        x.fill = fill
    if wrap:
        x.alignment = WRAP


def header(ws, r, heads, height=54):
    for c, h in enumerate(heads, 1):
        put(ws, r, c, h, B, fill=HEAD, wrap=True)
    ws.row_dimensions[r].height = height


def notes(ws, r, items, last):
    for label, text in items:
        put(ws, r, 1, label, B, wrap=True)
        put(ws, r, 2, text, N, wrap=True)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=last)
        ws.row_dimensions[r].height = max(30, 14 * (len(text) // 110 + 1))
        r += 1
    return r


def pp(x):
    return "n/a" if x is None or pd.isna(x) else f"{100 * x:.1f}%"


# ------------------------------------------------------------------ history: this month's rows replace any earlier run of the same month
new = []
status = {}
for part, f in (("food", food_csv), ("labour", lab_csv)):
    if f != "-" and Path(f).exists():
        d = pd.read_csv(f)
        new.append(d.assign(part=part, run=month))
        status[part] = "updated this month"
hist = pd.read_csv(hist_csv) if Path(hist_csv).exists() else pd.DataFrame()
if len(hist):
    hist = hist[~((hist.run == month) & hist.part.isin([d.part.iloc[0] for d in new]))]
hist = pd.concat([hist] + new, ignore_index=True)
Path(hist_csv).parent.mkdir(parents=True, exist_ok=True)
hist.to_csv(hist_csv, index=False)


def latest(part):
    h = hist[hist.part == part]
    if not len(h):
        return None, None
    run = h.run.max()
    if part not in status:
        status[part] = f"NOT updated this month: the values are those of the {run} run"
    return h[h.run == run].dropna(axis=1, how="all"), run


food, food_run = latest("food")
lab, lab_run = latest("labour")
rice, corn = delivered("Food quarterly shocks", "Rice"), delivered("Food quarterly shocks", "Corn (net)")
dl = {s: delivered("Labour quarterly shocks", s) for s in ("Agriculture", "Electricity", "Other sectors")}
path_q = set(rice)  # quarters of the forecast path (from its first quarter): earlier quarters are not shown
if food is not None:
    food = food[food.period.isin(path_q)]
if lab is not None:
    lab = lab[lab.period.isin(path_q)]

wb = openpyxl.Workbook()
# ------------------------------------------------------------------ Read me
ws = wb.active
ws.title = "Read me"
ws.column_dimensions["A"].width = 30
for c in "BCDEF":
    ws.column_dimensions[c].width = 22
put(ws, 1, 1, f"El Niño monitoring, Philippines: delivered shocks against what happened ({month} run)", T)
notes(ws, 3, [
    ("Purpose", "Internal monitoring for UNDRR. For each quarter of the current El Niño that has already happened, "
     "the shock delivered for DEFINE-PH is set against what was observed. It is not a model input and does not change "
     "the shocks of the DEFINE-PH workbook."),
    ("Status", f"Food: {status.get('food', 'no results yet')}. Labour: {status.get('labour', 'no results yet')}."),
    ("What it can show", "Whether the weather-to-production and heat-to-productivity links hold with the weather that "
     "was observed, and how much of the observed weather departed from what the model expects of El Niño."),
    ("What it cannot show", "How much of an observed loss was caused by El Niño. The El Niño part is computed with the "
     "model's own link from the Relative Oceanic Niño Index (RONI) to the weather, so it largely reflects the model; "
     "if El Niño made the weather hotter or drier than that link expects, the El Niño part is understated, and the "
     "rest of the weather effect is an upper end for it. One quarter can neither confirm nor reject the shocks: the "
     "main test is whether the large losses expected for 2027Q1 and 2027Q2 occur."),
    ("Not for DEFINE-PH", "Observed losses enter DEFINE-PH through the model's historical data (the baseline). "
     "Entering them as El Niño shocks would count them twice and attribute non-El Niño losses to El Niño."),
    ("Updates", "Rebuilt each month after the forecast update: the Philippine Statistics Authority (PSA) data are read "
     "again (PSA revises earlier quarters) and the latest three months of weather are downloaded again (the "
     "preliminary ERA5T is replaced by the final ERA5 within about three months). Every month's results are kept in "
     "the History sheet. A quarter is added once the weather of its whole growing season (food) or of its three "
     "months (labour) has been observed, and for food once PSA has published it."),
    ("Vegetables and fruits", "Not included: the weather does not predict their production out of sample, so there "
     "is no way to separate an El Niño part from the observed losses. The out-of-sample check of past episodes in the "
     "DEFINE-PH workbook ('Food model check') applies."),
], 6)

# ------------------------------------------------------------------ Food
ws = wb.create_sheet("Food")
ws.column_dimensions["A"].width = 30
for c, w in zip("BCDEFGHI", (10, 14, 16, 16, 18, 13, 13, 16)):
    ws.column_dimensions[c].width = w
put(ws, 1, 1, "Rice and corn: delivered shocks against what happened", T)
r = 3
header(ws, r, ["Food type", "Quarter", "Delivered shock (central)", "PSA loss, against the same quarter last year",
               "PSA loss, against the average of the last five years", "Model with the observed weather: all weather",
               "of which El Niño (model)", "of which other weather", "PSA loss not explained by the weather"])
names = {"palay": "Rice", "corn": "Corn (net)"}
if food is not None:
    for _, x in food.sort_values(["crop", "period"], ascending=[False, True]).iterrows():
        r += 1
        dv = (rice if x.crop == "palay" else corn).get(x.period)
        put(ws, r, 1, names[x.crop])
        put(ws, r, 2, x.period)
        for c, v in ((3, dv), (4, x.psa_loss_vs_last_year), (5, x.psa_loss_vs_5yr_avg), (6, x.weather_total),
                     (7, x.elnino_part), (8, x.other_weather),
                     (9, x.psa_loss_vs_last_year - x.weather_total)):
            put(ws, r, c, None if v is None or pd.isna(v) else float(v), fmt="0.0%")
    through = food.weather_through.max()
else:
    through = "n/a"
r += 2
put(ws, r, 1, "Notes", B)
txt = []
if food is not None:
    for _, x in food.dropna(subset=["psa_loss_vs_last_year"]).sort_values("period").groupby("crop").tail(1) \
            .sort_values("crop", ascending=False).iterrows():
        dv = (rice if x.crop == "palay" else corn).get(x.period)
        txt.append(f"{names[x.crop]}, {x.period}: PSA loss {pp(x.psa_loss_vs_last_year)} against last year. The "
                   f"observed weather accounts for {pp(x.weather_total)}: El Niño {pp(x.elnino_part)} by the model's "
                   f"link, other weather {pp(x.other_weather)}. The El Niño part of the loss is therefore estimated "
                   f"between about {pp(max(x.elnino_part, 0))} and {pp(x.weather_total)}; the delivered shock is "
                   f"{pp(dv)}.")
notes(ws, r + 1, [
    ("Latest quarters", " ".join(txt) or "No quarter yet."),
    ("Unit", "All columns are in the unit of the delivered shocks: the share of a quarter-average of a year's production "
     "lost; positive = loss. PSA loss against last year = (last year's production in the quarter minus this year's) "
     "divided by a quarter of last year's annual production; against the five-year average, the same with the "
     "averages of the last five years. Either comparison also holds the weather and conditions of the base years."),
    ("Model with the observed weather", "The two-stage food model (Stage 2: weather to production, compact boosting, "
     "response since 2000) with the weather that was observed (ERA5 reanalysis of the European Centre for Medium-Range "
     f"Weather Forecasts (ECMWF), monthly means and hourly data; regional, cropland weights; months to {through}), "
     "against the model's neutral year (RONI = 0). It covers all weather, not only El Niño. The delivered shocks come "
     "from the direct model; the two models differ, and in the past El Niño episodes the two-stage model predicted "
     "smaller losses than observed (by about 3 to 7 percentage points for corn and up to 12 for rainfed rice, in the "
     "unit of the Supplementary Report's validation tables)."),
    ("El Niño and other weather", "El Niño part: the observed weather against the same weather minus the El Niño effect "
     "that the model expects for each month and region (the forecast's El Niño weather less its neutral weather). "
     "Other weather: the rest. Range of the El Niño part: from the model's El Niño part (lower end) to the whole "
     "weather effect (upper end, if all of the observed weather departure came from El Niño)."),
    ("Not explained by the weather", "PSA loss against last year minus the model with all observed weather: "
     "non-weather causes (planted area, irrigation water, input costs, timing of planting and harvest), last year's "
     "own weather and the model's error."),
    ("Sources", "PSA OpenSTAT table 2E4EVCP0 (palay and corn production by quarter), read on the day of the run; ERA5 "
     "and ERA5T (Copernicus Climate Change Service, C3S); Stage 2 of the two-stage model and the stage-1 neutral runs "
     "of the current forecast."),
], 9)

# ------------------------------------------------------------------ Labour
ws = wb.create_sheet("Labour")
ws.column_dimensions["A"].width = 30
for c in "BCDEF":
    ws.column_dimensions[c].width = 18
put(ws, 1, 1, "Labour productivity (heat): delivered shocks against what happened", T)
r = 3
put(ws, r, 1, "1. Current El Niño", B)
r += 1
header(ws, r, ["Sector", "Quarter", "Delivered shock (central)", "Realised: observed heat against the neutral year "
               "(all weather)", "Model with the observed RONI (El Niño part, model)"])
if lab is not None:
    for _, x in lab.iterrows():
        r += 1
        sec = {"agriculture": "Agriculture", "electricity": "Electricity", "other": "Other sectors"}[x.sector]
        put(ws, r, 1, sec)
        put(ws, r, 2, x.period)
        put(ws, r, 3, dl[sec].get(x.period), fmt="0.00%")
        put(ws, r, 4, float(x.realised), fmt="0.00%")
        put(ws, r, 5, float(x.model_obs_roni), fmt="0.00%")
r += 2
put(ws, r, 1, "2. Past strong El Niño episodes: observed against predicted warming (each episode left out of the "
              "estimation)", B)
r += 1
header(ws, r, ["Episode", "Observed warming, °C", "Predicted warming, °C", "Predicted as a share of observed"], 40)
ep = pd.read_csv(ep_csv)
ep = ep[ep["var"] == "WBGTSUN_P50"]
g = ep.groupby("episode")[["obs_agri_employment", "pred_agri_employment"]].mean()
# strong El Ninos by the RONI (monthly peak >= 2) since 1970; 1957-58 and 1965-66 come before satellite data and
# 2023-24 is moderate (peak 1.55): shown, not in the summary row
STRONG = [e for e in ("1972-73", "1982-83", "1991-92", "1997-98", "2015-16") if e in g.index]
SUMMARY = "Five strong El Niños since 1970" if len(STRONG) == 5 else "All episodes"
g.loc[SUMMARY] = g.loc[STRONG].mean() if STRONG else g.mean()
SHARE = (f"{g.loc[SUMMARY, 'pred_agri_employment'] / g.loc[SUMMARY, 'obs_agri_employment']:.0%}"
         if g.loc[SUMMARY, "obs_agri_employment"] > 0 else "an uncertain share")
for e, x in g.iterrows():
    r += 1
    lab = e.replace("-", "–") + (" (moderate)" if e == "2023-24" else " (before satellite data)" if e in ("1957-58", "1965-66") else "")
    put(ws, r, 1, lab, B if e == SUMMARY else N)
    put(ws, r, 2, float(x.obs_agri_employment), fmt="0.00")
    put(ws, r, 3, float(x.pred_agri_employment), fmt="0.00")
    if (e in STRONG or e == SUMMARY) and x.obs_agri_employment > 0:   # a share means nothing for a cooling
        put(ws, r, 4, float(x.pred_agri_employment / x.obs_agri_employment), fmt="0%")
r += 2
put(ws, r, 1, "Notes", B)
notes(ws, r + 1, [
    ("Unit", "Part 1: share of the quarter's labour productivity lost; positive = loss. Part 2: outdoor wet-bulb "
     "globe temperature (WBGT), median working hour, national with agricultural employment weights (2023), mean of the "
     "episode's quarters."),
    ("Realised", "The observed hours of the quarter against the same hours moved to the model's neutral year: the "
     "departure from the neutral year in shock units (central case). It covers all weather, not only El Niño."),
    ("Model with the observed RONI", "The model's shock with the RONI that was observed. The delivered shocks set the "
     "onset quarters (2026Q2 and 2026Q3) to zero ('Labour notes' of the DEFINE-PH workbook): the WBGT model used until "
     "December 2026 gave a cooling (a gain) there that recent onsets do not support; the model of the January 2027 "
     "revision (RONI accumulated over 12 months) gives small losses, but these quarters have passed with no observed "
     "loss."),
    ("Reading", "Part 2 uses the WBGT model of the January 2027 revision (positive RONI accumulated over 12 months). "
     f"Over the five strong El Niños since 1970 it predicts {SHARE} of the observed warming, against about half with "
     "the model used until December 2026 (RONI of the month and six months before). Single episodes still differ "
     "(1997–98 is underpredicted); the 1998-type and worst-case paths of the DEFINE-PH workbook are the stress cases."),
    ("Sources", "Hourly ERA5 and ERA5T (C3S), hourly WBGT and work capacity as in the labour shocks (stage-1 code); "
     "leave-one-episode-out check of the WBGT model (labour analysis, wbgt_episodes)."),
], 6)

# ------------------------------------------------------------------ History
ws = wb.create_sheet("History")
put(ws, 1, 1, "Every month's results (run = month of the forecast update); later runs may differ from earlier ones "
              "when PSA revises its data or ERA5T is replaced by ERA5", B)
cols = list(hist.columns)
header(ws, 3, cols, 30)
for i, row in enumerate(hist.itertuples(index=False), start=4):
    for c, v in enumerate(row, 1):
        put(ws, i, c, None if (isinstance(v, float) and pd.isna(v)) else v,
            fmt="0.0000" if isinstance(v, float) else None)
for c in range(1, len(cols) + 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(c)].width = 16
wb.save(out)
print("saved", out, status)
