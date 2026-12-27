#!/usr/bin/env python3
"""Subsection 'Past episodes in the climate of their own time' of the labour update report
(docs/reports/labour_supplementary_update_2026-12-27.tex), written from the stored results
(data/stored/labour_past_episodes/) so that the text and table match the workbook. Inserts or replaces the subsection
before 'Files'.
  python scripts/helpers/writeup_labour_past_episodes.py
"""
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
TEX = ROOT / "docs/reports/labour_supplementary_update_2026-12-27.tex"
S = ROOT / "data/stored/labour_past_episodes"
T = pd.read_csv(S / "labour_shocks_then_episode_totals.csv")
O = pd.read_csv(S / "labour_observed_weather_episode_totals.csv")
D = lambda e: e.replace("-", "--")
HEAD = r"\subsection{Past episodes in the climate of their own time}\label{sec:labthen}"


def main():
    eps = list(dict.fromkeys(T.path))
    rows = []
    tot = {s: [0.0, 0.0] for s in ("agriculture", "other")}
    above = 0
    for e in eps:
        cells = [D(e), str(int(T[T.path == e].climate_year.iloc[0]))]
        for s in ("agriculture", "other"):
            t = T[(T.path == e) & (T.sector == s)].iloc[0]
            o = O[(O.path == e) & (O.sector == s)]
            ov = float(o.total_loss_pct_of_annual.iloc[0]) if len(o) else np.nan
            cells += [f"{t.total_loss_pct_of_annual:.2f} ({t.p05:.2f} to {t.p95:.2f})", f"{ov:.2f}"]
            tot[s][0] += t.total_loss_pct_of_annual
            tot[s][1] += ov
            if s == "agriculture":
                above += int(ov > t.p95)
        rows.append(" & ".join(cells) + r"\\")
    a = T[T.sector == "agriculture"].set_index("path").total_loss_pct_of_annual
    b = O[O.sector == "agriculture"].set_index("path").total_loss_pct_of_annual.reindex(a.index)
    corr = float(np.corrcoef(a, b)[0, 1])
    neg = [D(e) for e in b.index if b[e] < 0]
    ck = pd.read_csv(S / "check_wbgt_normal.csv")
    ck = ck[ck.variable == "WBGTSUN_P50"]
    am = lambda y: ck[ck.month.isin([f"{y}-04", f"{y}-05"])]
    a24 = am(2024).obs_minus_clim.mean()
    b24 = am(2024).obs_minus_normal.mean()
    c24 = (am(2024).normal - am(2024).normal_trend_to_2022).mean()
    b98 = am(1998).obs_minus_normal.mean()
    sec = rf"""{HEAD}
For calibrating DEFINE-PH against the economic outcomes of past El Niños, the workbook of the January 2027 revision gives, in the sheets ``Past episodes'', the labour shocks of all El Niño episodes since 1986 in the climate of their own time. The episodes are those of the agricultural side (runs of quarterly RONI $\geq 0.5$, two quarters or more or a peak of 0.9 or more; \texttt{{scripts/helpers/make\_episode\_paths.py}}). The variants \texttt{{scen\_<episode>\_then}} of \texttt{{config.yaml}} evaluate the WBGT models in the climate of the episode's first year $t_e$ instead of 2026, with the same draws and Hothaps functions as the replayed episodes:
\begin{{equation}}
S^{{\mathrm{{then}}}}_q = 1 - \frac{{C(x^S;\,t_e)}}{{C(0;\,t_e)}},
\end{{equation}}
with $C$ the capacity of Section 5; the path quarters of the onset year up to July--September are set to zero, as for the replayed episodes and the forecast. These results do not depend on the forecast: they are computed once (workflow \texttt{{labour-past-episodes}}) and stored in \texttt{{data/stored/labour\_past\_episodes/}}.

\paragraph{{Heat-stress loss under the observed weather.}} No national productivity series isolates heat, so the counterpart of the observed food losses is the labour model run on the weather that actually happened. For each month of an episode's quarters, the observed hourly WBGT $V$ is compared with the same hours shifted to the normal weather of that year:
\begin{{equation}}
S^{{\mathrm{{obs}}}}_q = 1 - \frac{{C(V)}}{{C(V + D)}}, \qquad D_p = \hat W_p(0;\,y) - O_p(y), \quad D(r) = D_{{50}} + (D_{{90}} - D_{{50}})\,\frac{{r - 50}}{{40}},
\end{{equation}}
for the median and 90th percentile $p$, with $O_p(y)$ the observed percentile of the month, $\hat W_p(0; y)$ the WBGT model with neutral climate modes in the climate of year $y$, and $r$ the hour's percentile (\texttt{{scripts/helpers/labour\_observed\_weather.py}}). It contains every weather cause (El Niño, other heat, rain and cloud) and none of the economy; it is not an observed productivity loss and it has no range. It checks the simulated El Niño weather: an El Niño shock well above it would mean that the model overstates the heat of the episode.

\begin{{table}}[h]
\centering
\caption{{Past episodes, labour productivity: El Niño shock in the climate of the time (90\% range of the paired draws) and heat-stress loss under the observed weather, total over the quarters of each episode, \% of a year's productivity.}}
\label{{tab:labthen}}
\footnotesize\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{llcccc}}
\toprule
& & \multicolumn{{2}}{{c}}{{Agriculture}} & \multicolumn{{2}}{{c}}{{Other sectors}}\\
Episode & Climate of & El Niño, then & Observed weather & El Niño, then & Observed weather\\
\midrule
{chr(10).join(rows)}
\midrule
Sum & & {tot['agriculture'][0]:.2f} & {tot['agriculture'][1]:.2f} & {tot['other'][0]:.2f} & {tot['other'][1]:.2f}\\
\bottomrule
\end{{tabular}}
\end{{table}}

Summed over the episodes, the heat-stress loss under the observed weather in agriculture ({tot['agriculture'][1]:.1f}\% of a year) is larger than the El Niño shock of the time ({tot['agriculture'][0]:.1f}\%): the observed weather carries other heat besides El Niño, and the model does not overstate the El Niño heat of the episodes as a whole. Episode by episode the two differ widely (correlation {corr:.2f}); the observed weather is above the 90\% range of the El Niño shock in {above} of {len(eps)} episodes and below normal (negative) in {", ".join(neg) if neg else "none"}. As for food, one episode tells little, and the comparison is for calibration, not a test of the model.

\paragraph{{Check of the normal weather (28 December 2026).}} The heat-stress loss of 2023--24 under the observed weather is close to zero, although April--May 2024 was very hot. A check of the national WBGT in the sun (median of the working hours; \texttt{{scripts/helpers/check\_wbgt\_normal.py}}, workflow \texttt{{labour-check}}, stored in \texttt{{check\_wbgt\_normal.csv}}) shows why: in April--May 2024 it was {a24:.2f}~$^\circ$C above its 1991--2020 mean, but that rise is the warming of the climate: the normal of 2024 already includes it, and El Niño added little above it (the observed values were {b24:+.2f}~$^\circ$C from the normal). Fitting the global-temperature trend only on data up to 2022 lowers the normal of 2024 by {c24:.2f}~$^\circ$C, so the end of the trend is not the cause. In April--May 1998 the WBGT was {b98:+.2f}~$^\circ$C from its normal: the 1998 losses came from drought, not heat.

"""
    s = TEX.read_text()
    if HEAD in s:
        i = s.index(HEAD)
        j = s.index(r"\subsection{Files}")
        s = s[:i] + sec + s[j:]
    else:
        j = s.index(r"\subsection{Files}")
        s = s[:j] + sec + s[j:]
    TEX.write_text(s)
    print("wrote", TEX)


if __name__ == "__main__":
    main()
