"""Write the Food Price Response Supplementary Report (LaTeX) from the outputs of food_price_response.py.

Run:  python scripts/helpers/food_price_report.py [--forecast-label LABEL]   then pdflatex the .tex twice.
"""
from __future__ import annotations

import argparse
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "prices" / "food_price_response"
TEX = ROOT / "docs" / "reports" / "food_price_response_supplementary_2026-12-24.tex"
NAMES = {"food": "Food", "rice": "Rice", "corn": "Corn", "veg": "Vegetables", "fruits": "Fruits", "fish": "Fish",
         "meat": "Meat"}
ORDER = ["fruits", "veg", "food", "rice", "corn", "fish", "meat"]


def f(x, d=1):
    if abs(x) < 0.5 * 10 ** -d:
        x = 0.0
    return f"{x:.{d}f}".replace("-", "$-$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--forecast-label", default="C3S forecast (Dec 2026)")
    a = ap.parse_args()
    E = pd.read_csv(OUT / "estimates.csv")
    R = pd.read_csv(OUT / "robustness_lags.csv")
    L = pd.read_csv(OUT / "leave_one_out.csv")
    LP = pd.read_csv(OUT / "local_projections.csv")
    P = pd.read_csv(OUT / "profiles.csv")

    t1 = []
    for it in ORDER:
        row = [NAMES[it]]
        for d in ("national", "regions"):
            r = E[(E["item"] == it) & (E["data"] == d)].iloc[0]
            row += [f(r["el_nino_year_pct"]), f(r["t_pos"]), f(r["t_neg"])]
        t1.append(" & ".join(row) + r" \\")
    t2 = []
    for it in ["fruits", "veg", "food", "rice"]:
        for d in ("national", "regions"):
            base = E[(E["item"] == it) & (E["data"] == d)].iloc[0]
            cells = []
            for k in (6, 12, 18, 24):
                if k == 12:
                    v, t = base["el_nino_year_pct"], base["t_pos"]
                else:
                    r = R[(R["item"] == it) & (R["data"] == d) & (R["K"] == k)].iloc[0]
                    v, t = 100 * ((1 + r["b_pos"]) ** 12 - 1), r["t_pos"]
                cells.append(f"{f(v)} ({f(t)})")
            t2.append(" & ".join([NAMES[it], "National" if d == "national" else "Regions"] + cells) + r" \\")
    t3 = []
    for it in ["fruits", "veg", "food", "rice"]:
        for _, r in L[L["item"] == it].iterrows():
            t3.append(" & ".join([NAMES[it], r["episode"].replace("-", "--"), f(r["t_pos"]), f(r["predicted_pct"]),
                                  f(r["observed_pct"])]) + r" \\")
    t4 = []
    for it in ["fruits", "veg", "food", "rice"]:
        for d in ("national", "regions"):
            s = LP[(LP["item"] == it) & (LP["data"] == d)].set_index("horizon_months")
            cells = [f"{f(s.loc[h, 'response_pct'])} ({f(s.loc[h, 'response_pct'] / s.loc[h, 'se_pct'])})"
                     for h in (6, 12, 18, 24)]
            t4.append(" & ".join([NAMES[it], "National" if d == "national" else "Regions"] + cells) + r" \\")
    fc = P[(P["path"] == a.forecast_label) & (P["data"] == "national")]
    qs = sorted(fc["scenario_q"].unique())
    while len(qs) > 1 and (fc[fc["scenario_q"] == qs[0]][["E", "E_p05", "E_p95"]].abs().max().max() < 5e-4):
        qs = qs[1:]                          # leading quarters with no response
    t5 = []
    for it in ["Fruits", "Vegetables", "Food", "Rice"]:
        s = fc[fc["item"] == it].set_index("scenario_q")
        t5.append(" & ".join([it] + [f(100 * s.loc[q, "E"]) for q in qs]) + r" \\")
        t5.append(" & ".join([r"\quad 90\%"] + [f"[{f(100 * s.loc[q, 'E_p05'])}, {f(100 * s.loc[q, 'E_p95'])}]"
                                                       for q in qs]) + r" \\")
    nat = E[E["data"] == "national"].set_index("item")
    tex = r"""\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[margin=2.2cm]{geometry}
\usepackage{booktabs}
\usepackage{amsmath}
\usepackage{float}
\usepackage[hidelinks]{hyperref}
\setlength{\parskip}{0.5em}
\setlength{\parindent}{0pt}
\begin{document}
\begin{center}
{\Large\bfseries Total El Ni\~no Food Price Response: Supplementary Report}\\[0.6em]
{\large 24 December 2026}\\[0.6em]
Alper Aras\\
United Nations Office for Disaster Risk Reduction (UNDRR)
\end{center}

\section{Purpose}
In its November 2026 responses, the SOAS University of London (SOAS) team asked for the total response of food prices to El Ni\~no estimated from past data, for food as a whole and for rice, as a quarterly profile, so that the food prices produced by DEFINE-PH can be compared with it and the model recalibrated if the two are far apart. This report gives the estimates and checks behind Section 2.5 of the price note and the ``Food price response'' sheets of the workbook. The response is a benchmark, not a shock.

\section{Data and method}
The prices are the consumer price index (CPI) of the Philippine Statistics Authority (PSA), 2018 = 100, from PSA OpenSTAT (tables 0012M4ACP28 for January 1994 to December 2017, backcast, and 0012M4ACP22 from January 2018), for the Philippines and 17 regions, and for food (01.1), rice, corn, vegetables, fruits, fish and meat. Each price is taken relative to the all-items CPI of the same area, as the retail food prices of DEFINE-PH are relative to its CPI. The sample is March 1994 to December 2025, 372 months nationally and 6,324 region-months.

Equation (5) of the price note relates the monthly change in the relative price of item $i$ to RONI with the binomial lag profile of the agricultural note over $K=12$ months, with separate coefficients for El Ni\~no ($\mathrm{RONI}^{+}=\max(\mathrm{RONI},0)$) and La Ni\~na ($\mathrm{RONI}^{-}=\min(\mathrm{RONI},0)$):
\begin{equation*}
\Delta\ln(P^{i}_{t}/P_{t}) = a^{i} + \sum_{j=1}^{K} w_{j}(\theta^{i})\bigl[B^{+,i}\,\mathrm{RONI}^{+}_{t-j} + B^{-,i}\,\mathrm{RONI}^{-}_{t-j}\bigr] + \lambda^{i\top}Z_{t} + s^{i}_{m(t)} + e^{i}_{t}.
\end{equation*}
The controls $Z_t$ are the change in the log oil price in pesos and in the log exchange rate (lags 0 to 3), the changes in the export ban indicator of the world rice price note for India, Thailand and Viet Nam (lags 0 to 6), the indicator for the period after the Rice Tariffication Law, the change in the share of the month under a rice price ceiling, and typhoon and flood exposure (lags 0 and 1), national or regional. Rice imports and stock releases are left out, since they are part of the response. $\theta$ is chosen on a grid of 0.05 to 0.95 by least squares. Standard errors are Newey--West (12 lags) nationally and Driscoll--Kraay (12 lags) for the regions, which have region fixed effects. The tables report the El Ni\~no effect as the change in the relative price after a year with RONI of 1, $100[(1+B^{+,i})^{12}-1]$ percent, approximately $1{,}200\,B^{+,i}$.

The analysis was first run with a single RONI term, which gives no robust effect for food or rice: its sign changes with the lag length. Separating El Ni\~no from La Ni\~na and looking item by item, as below, is what shows the effects on fruits and vegetables.

\section{Results}
\begin{table}[H]\centering\small
\caption{El Ni\~no effect on relative prices by item: change after a year with RONI of 1 (\%), and t-statistics of the El Ni\~no and La Ni\~na coefficients. 12-month lag profile.}
\begin{tabular}{lrrrrrr}\toprule
 & \multicolumn{3}{c}{National CPI} & \multicolumn{3}{c}{17 regions}\\
Item & El Ni\~no, \% & t & t, La Ni\~na & El Ni\~no, \% & t & t, La Ni\~na\\\midrule
""" + "\n".join(t1) + r"""
\bottomrule\end{tabular}\end{table}

El Ni\~no raises the relative prices of fruits (""" + f(nat.loc["fruits", "el_nino_year_pct"]) + r"""\% after a year with RONI of 1, t = """ + f(nat.loc["fruits", "t_pos"]) + r""") and vegetables (""" + f(nat.loc["veg", "el_nino_year_pct"]) + r"""\%, t = """ + f(nat.loc["veg", "t_pos"]) + r"""). Food as a whole and rice show no significant response. Rice is stored and imported, so stocks and imports absorb the shortfall; fruits and vegetables are perishable and mostly grown at home. Their share of the food CPI is small and other items move slightly the other way, so food as a whole does not respond.

\begin{table}[H]\centering\small
\caption{Lag length: El Ni\~no effect after a year with RONI of 1 (\%), t-statistic in brackets.}
\begin{tabular}{llrrrr}\toprule
Item & Data & $K=6$ & $K=12$ & $K=18$ & $K=24$\\\midrule
""" + "\n".join(t2) + r"""
\bottomrule\end{tabular}\end{table}

\begin{table}[H]\centering\small
\caption{Each strong episode left out in turn (national CPI): t-statistic of the El Ni\~no coefficient without the episode, the El Ni\~no effect it predicts over the episode window, and the observed change in the relative price over the same window (\%). Windows: April 1997--March 1999, April 2015--March 2017, July 2023--March 2025. The observed change also includes all other influences.}
\begin{tabular}{llrrr}\toprule
Item & Episode left out & t & Predicted El Ni\~no effect & Observed change\\\midrule
""" + "\n".join(t3) + r"""
\bottomrule\end{tabular}\end{table}

The fruits result holds for lags of 12 to 24 months (with a 6-month lag it is positive but not significant), in the regions and with each strong episode left out. The vegetables result holds for every lag length and in the regions, but depends on 1997--98: without that episode it is not significant, so it is indicative. Food and rice show no positive response for any lag length; with a 24-month lag the rice coefficient is negative.

\begin{table}[H]\centering\small
\caption{Local projections: response of the relative price (\%) $h$ months after a month with RONI of 1, t-statistic in brackets (Eq. 7 of the price note).}
\begin{tabular}{llrrrr}\toprule
Item & Data & $h=6$ & $h=12$ & $h=18$ & $h=24$\\\midrule
""" + "\n".join(t4) + r"""
\bottomrule\end{tabular}\end{table}

The local projections give the same timing: fruit and vegetable prices rise from about a year after El Ni\~no, while food as a whole and rice do not rise.

\begin{table}[H]\centering\scriptsize\setlength{\tabcolsep}{2pt}
\caption{Response of relative prices to the """ + a.forecast_label.replace("(", "").replace(")", "") + r""" path, national CPI (\%, quarterly mean of the level against the neutral path, with 90\% range in brackets; earlier quarters of the path have no response).}
\begin{tabular}{l""" + "r" * len(qs) + r"""}\toprule
Item & """ + " & ".join(qs) + r"""\\\midrule
""" + "\n".join(t5) + r"""
\bottomrule\end{tabular}\end{table}

\section{Use and limits}
The responses are for the item's price relative to the CPI and are best compared item by item with the model's food prices. The forecast path has RONI above any value observed since 1994, so its responses are extrapolated and the vegetables response in particular should be read as indicative. The estimates use three strong episodes; they will be re-estimated with each monthly update.

\section{Code}
Branch \texttt{alper-labour-fixes} of \texttt{aras39/en\_shock}:
\begin{itemize}
\item \texttt{scripts/helpers/food\_price\_response.py}: estimates, checks and profiles; its option \texttt{--refresh} downloads the CPI again;
\item \texttt{scripts/helpers/food\_price\_report.py}: this report;
\item outputs: \texttt{outputs/prices/food\_price\_response/};
\item delivery files: \texttt{outputs/delivery/food\_price\_response\_*.csv}.
\end{itemize}
The monthly update runs the first script with each new forecast.
\end{document}
"""
    TEX.parent.mkdir(parents=True, exist_ok=True)
    TEX.write_text(tex)
    print(f"wrote {TEX}")


if __name__ == "__main__":
    main()
