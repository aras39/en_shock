#!/usr/bin/env python3
"""Check of the sugar cane model with the Fiji Sugar Corporation (FSC) annual reports (27 December 2026).

1. Downloads the FSC annual reports tabled in Parliament (data/fsc/fsc_annual_report_urls.txt; parliament.gov.fj) to
   a temporary folder and reads the '10-Year Statistical Review' of the 2007, 2014, 2022 and 2024 reports
   (production and field statistics by crushing season, 1997-2023) into data/fsc/fsc_national_1997_2023.csv.
   Where reports overlap, the latest is used (they agree within 2% except POCS rounding).
2. Compares FSC cane crushed with FAOSTAT.
3. Estimates the El Nino effect on cane crushed, cane per hectare, active growers, sugar content (POCS) and
   crushing time, 1997-2023, with the window and controls of sugar_cane_direct_model.py (RONI June of the previous
   year to April, positive part; severe cyclones; here a centred natural spline with 4 degrees of freedom, as the
   sample is shorter). Writes results/fsc_check_coefficients.csv.

  python fiji/scripts/fsc_check.py [--no-download]
"""
import pathlib, re, subprocess, sys, tempfile
import numpy as np, pandas as pd, statsmodels.formula.api as smf

D = pathlib.Path(__file__).resolve().parents[1]
REPORTS = {"2007": "FSC-Annual-Report-2007.pdf", "2014": "FSC-Annual-Report-2014.pdf",
           "2022": "108-Fiji-Sugar-Corporation-Annual-Report-2022.pdf",
           "2024": "Fiji-Sugar-Corporation-Annual-Report-2024.pdf"}
LAB = {"Cane Crushed": "cane_kt", "Sugar Produced": "sugar_kt", "Tonnes Cane/Tonnes Sugar": "tcts", "POCS %": "pocs",
       "Cane Purity %": "purity", "Actual Crushing Time as % of Available Time": "crush_time_pct",
       "Number of Active Growers": "active_growers", "Area under Cane (Ha)": "area_ha",
       "Tonnes Cane per Hectare": "cane_t_ha", "Burnt Cane %": "burnt_pct",
       "Average Crushing Rate for all mills (tcph)": "crush_rate"}


def extract(tmp):
    urls = {pathlib.Path(u.strip()).name: u.strip() for u in open(D / "data/fsc/fsc_annual_report_urls.txt") if u.strip()}
    rows = []
    for rep, f in REPORTS.items():
        pdf, txt = tmp / f, tmp / (f + ".txt")
        subprocess.run(["curl", "-sSL", "--max-time", "300", "-o", str(pdf), urls[f]], check=True)
        subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True)
        L = txt.read_text(errors="ignore").split("\n")
        i0 = [i for i, l in enumerate(L) if "Production statistics" in l][0]
        seasons = None
        for l in L[i0:i0 + 60]:
            if l.strip().startswith("Season"):
                seasons = [int(x) for x in re.findall(r"(?<!\d)(19\d\d|20\d\d)(?!\d)", l)]
                continue
            for lab, key in LAB.items():
                if l.strip().startswith(lab) and seasons:
                    rest = re.sub(r"\((?:000t|\$m|\$|tcph|Ha)\)", "", l.split(lab, 1)[1])
                    vals = [float(v.replace(",", "")) for v in re.findall(r"[\d,]+(?:\.\d+)?", rest)]
                    rows += [(rep, key, s, v) for s, v in zip(seasons, vals)]
    d = pd.DataFrame(rows, columns=["report", "var", "season", "value"]).drop_duplicates(["report", "var", "season"])
    w = d.pivot_table(index=["var", "season"], columns="report", values="value")
    best = w[["2024", "2022", "2014", "2007"]].bfill(axis=1).iloc[:, 0].unstack("var")
    best[best.index <= 2023].to_csv(D / "data/fsc/fsc_national_1997_2023.csv")


def main():
    if "--no-download" not in sys.argv:
        with tempfile.TemporaryDirectory() as t:
            extract(pathlib.Path(t))
    fsc = pd.read_csv(D / "data/fsc/fsc_national_1997_2023.csv").set_index("season")
    fa = pd.read_csv(D / "data/faostat/fiji_target_crops_long.csv")
    fa = fa[fa.Item.str.contains("Sugar cane", case=False) & (fa.Element == "Production")].set_index("Year").Value / 1000
    r = pd.read_csv(D / "data/enso/roni_nino34_monthly_ersst.csv", parse_dates=["month"]).set_index("month").rel_ssta
    cyc = pd.read_csv(D / "data/cyclones/cyclones_within_200km_of_fiji_ibtracs.csv")
    sev = set(cyc[cyc.max_wind_kt >= 96].crop_year)
    d = fsc.assign(year=fsc.index, enso=[max(0.0, r[f"{y-1}-06":f"{y}-04"].mean()) for y in fsc.index],
                   cyc=[int(y in sev) for y in fsc.index])
    d["l_cane"], d["l_fao"] = np.log(d.cane_kt), np.log(fa.reindex(d.index))
    d["l_tha"], d["l_gr"] = np.log(d.cane_t_ha), np.log(d.active_growers)
    ratio = (fa.reindex(d.index) / d.cane_kt)
    print(f"FAOSTAT / FSC cane, 1997-2023: median {ratio.median():.3f}, min {ratio.min():.2f} ({ratio.idxmin()}), "
          f"max {ratio.max():.2f} ({ratio.idxmax()})")
    out = []
    for y, lab in [("l_cane", "cane crushed (FSC)"), ("l_fao", "cane (FAOSTAT, same years)"),
                   ("l_tha", "cane per hectare"), ("l_gr", "active growers"), ("pocs", "sugar content, POCS %"),
                   ("crush_time_pct", "crushing time, % of available")]:
        m = smf.ols(f"{y} ~ cr(year, df=4, constraints='center') + enso + cyc", d).fit(
            cov_type="HAC", cov_kwds={"maxlags": 2})
        row = dict(outcome=lab, enso=m.params["enso"], t_enso=m.tvalues["enso"], severe_cyclone=m.params["cyc"],
                   t_cyclone=m.tvalues["cyc"], n=int(m.nobs))
        if y in ("l_cane", "l_fao"):
            row["loss_1998_obs_pct"] = 100 * (np.exp(m.resid[1998] + m.params["enso"] * d.enso[1998]) - 1)
            row["loss_1998_model_pct"] = 100 * (np.exp(m.params["enso"] * d.enso[1998]) - 1)
        out.append(row)
    o = pd.DataFrame(out).round(3)
    o.to_csv(D / "results/fsc_check_coefficients.csv", index=False)
    print(o.to_string(index=False))


if __name__ == "__main__":
    main()
