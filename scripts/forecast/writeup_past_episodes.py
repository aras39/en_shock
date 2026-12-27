"""Section 'Past episodes in the conditions of the time' of the agricultural update (outputs/writeup/
agriculture_update_2026-12-27.tex), written from the stored results so that the text and tables match the workbook:
data/processed/forecast/past_episodes_then.csv, past_episodes_observed.csv, outputs/tables/direct_rice_national_effects.csv
and validation_strict_rice.csv. Replaces the section in place.
Run:  python scripts/forecast/writeup_past_episodes.py
"""
import pathlib
import re

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
TEX = ROOT / "outputs/writeup/agriculture_update_2026-12-27.tex"
T = pd.read_csv(ROOT / "data/processed/forecast/past_episodes_then.csv")
O = pd.read_csv(ROOT / "data/processed/forecast/past_episodes_observed.csv")
PSA, FAO = O[O.basis == "PSA quarterly"], O[O.basis == "FAOSTAT annual"]
EPS = list(dict.fromkeys(T.episode))
D = lambda e: e.replace("-", "--")
f1 = lambda x: "--" if x is None or pd.isna(x) else f"{x * 100:.1f}"


def obs(e, o, col="observed_loss"):
    q = PSA[(PSA.episode == e) & (PSA.food_type == o)]
    if not len(q) or q[col].isna().all():
        return None
    return float(q[col].sum() / 4)


def then(e, f):
    return T[(T.episode == e) & (T.food_type == f)].iloc[0]


def main():
    ep_list = "; ".join(f"{D(e)} ({T[T.episode == e].path.iloc[0].replace('-', '--')})" for e in EPS)
    rows = []
    for e in EPS:
        for f, o, lab in (("Rice", "Rice", "Rice"), ("Corn (net)", "Corn", "Corn (net)")):
            r = then(e, f)
            ob, ob2 = obs(e, o), obs(e, o, "observed_loss_excl_moderate")
            rows.append(f"{D(e)} & {lab} & {f1(r.total)} ({f1(r.total_p05)} to {f1(r.total_p95)}) & {f1(r.total_today)} & "
                        f"{f1(ob)} & {f1(ob2)}\\\\")
        if e != EPS[-1]:
            rows[-1] += "[2pt]"
    vf = []
    for e in EPS:
        v, f = then(e, "Vegetables"), then(e, "Fruits")
        vf.append(f"{D(e)} & {f1(v.total)} & {f1(f.total)} & {int(v.conditions_year)}\\\\")

    def group(sel):
        pr = ob = td = 0.0
        n_in = n = 0
        for e in sel:
            r = then(e, "Rice")
            o_ = obs(e, "Rice")
            if o_ is None:
                continue
            pr, ob, td, n = pr + r.total, ob + o_, td + r.total_today, n + 1
            n_in += int(r.total_p05 <= o_ <= r.total_p95)
        return pr, ob, td, n_in, n
    pre_o = [e for e in EPS if int(e[:4]) < 2000 and e != "1997-98"]
    post = [e for e in EPS if int(e[:4]) >= 2000]
    gp, gq, ga = group(pre_o), group(post), group(EPS)
    r97 = then("1997-98", "Rice")
    t97 = T[(T.episode == "1997-98") & (T.food_type == "Rice") & T.quarter.isin(["1998Q1", "1998Q2", "1998Q3"])].shock.sum() / 4
    o97 = PSA[(PSA.episode == "1997-98") & (PSA.food_type == "Rice") & PSA.period.isin(["1998Q1", "1998Q2", "1998Q3"])].observed_loss.sum() / 4
    sd = FAO.groupby("food_type").trend_resid_sd_pct.agg(["min", "max"])
    dv = FAO.groupby("food_type").observed_loss.agg(["min", "max"]) * 100
    el = FAO.groupby("food_type").elnino_then_year.max() * 100
    # 1997-98 and 2015-16 observed main vs sensitivity, for the sensitivity paragraph
    diffs = [abs(obs(e, o, "observed_loss_excl_moderate") - obs(e, o)) * 100 for e in EPS for o in ("Rice", "Corn")
             if obs(e, o) is not None and obs(e, o, "observed_loss_excl_moderate") is not None]

    ef = pd.read_csv(ROOT / "outputs/tables/direct_rice_national_effects.csv")
    ef = ef[(ef.model == "ppml") & ef["index"].str.startswith("El Nino")]
    arows = []
    for (eco, sea), g in ef.groupby(["ecosystem", "harvest_season"], sort=False):
        b0, b1 = g[g.period == "before 2000"].iloc[0], g[g.period == "from 2000"].iloc[0]
        arows.append(f"{eco.capitalize()} & {sea.replace('-', '--')} & ${b0['pct_effect_of_+1']:+.1f}$ (${b0.t:.1f}$) & "
                     f"${b1['pct_effect_of_+1']:+.1f}$ (${b1.t:.1f}$)\\\\")
    vv = pd.read_csv(ROOT / "outputs/tables/validation_strict_rice.csv")
    brows = []
    for eco in ("irrigated", "rainfed"):
        a1 = vv[(vv.series == eco) & (vv.episode == "1997-98") & (vv.variant == "recommended, no DMI (nested break)")].iloc[0]
        a0 = vv[(vv.series == eco) & (vv.episode == "1997-98") & (vv.variant == "v5 as written, no DMI")].iloc[0]
        brows.append(f"{eco.capitalize()} & {a1.observed_loss_pct:.1f} & {a1.predicted_loss_pct:.1f} ({a1.chosen_break}) & "
                     f"{a0.predicted_loss_pct:.1f}\\\\")
    crows = []
    for e in EPS:
        r = then(e, "Rice")
        o_ = obs(e, "Rice")
        ins = "" if o_ is None else ("yes" if r.total_p05 <= o_ <= r.total_p95 else "no")
        crows.append(f"{D(e)} & {f1(r.total)} & {f1(o_)} & {ins} & {f1(r.total_today)}\\\\")

    sec = rf"""\section{{Past episodes in the conditions of the time}}\label{{sec:then}}
The replayed episodes of the workbook apply each past El Niño to today's conditions: the El Niño effect of today (for rice, the effect since 2000) and neutral production of 2025. For calibrating DEFINE-PH against the economic outcomes of the episodes, the workbook of the January 2027 revision also gives, in the sheets ``Past episodes'', the shocks in the conditions of each episode's own time for all El Niño episodes since 1986, and beside them the observed change of production from all causes. These are for calibration only, not scenarios. They do not depend on the forecast: they are computed once and stored, and each monthly workbook copies them.

\paragraph{{Episodes.}} One rule on quarterly RONI (the mean of the three months): an episode is a run of consecutive quarters with RONI $\geq 0.5$, kept if it lasts two quarters or more or peaks at 0.9 or more; its path is those quarters, and the shocks run to four quarters after it. This gives {len(EPS)} episodes (path): {ep_list}. The rule reproduces the three replayed paths of the delivery (code \texttt{{scripts/forecast/episodes.py}}).

\paragraph{{El Niño shocks in the conditions of the time.}} With the same estimates (central and the 200 block-bootstrap draws), the scenario rows are set in the episode's first year $Y_e$ instead of 2025:
\begin{{equation}}
S^{{\mathrm{{then}}}}_{{q}} = 1 - \exp\Big(\sum_k \beta_k(Y_e)\, x_{{q,k}}\Big), \qquad y_0 = \hat y\,(x=0;\,Y_e),
\end{{equation}}
seasonally scaled as $S^D$. For rice up to 1999 this is the effect before 2000; for 1986--87 neutral production is that of 1987, the first data year. Vegetables and fruits have data only from 2010, so before 2010 their neutral production is that of 2010 and their effect the one estimated on 2010 onward: for them the conditions of the time differ little from today's (Table~\ref{{tab:thenvf}}). The same episodes under today's conditions are computed with the delivery's replay method (code \texttt{{scripts/forecast/past\_episodes.py}}).

\paragraph{{Observed losses from all causes.}} These are not El Niño shocks. For quarter $q$ of year $y$,
\begin{{equation}}
L_{{q,y}} = \frac{{T_{{q,y}} - Y_{{q,y}}}}{{\tfrac14 \sum_{{q'=1}}^{{4}} T_{{q',y}}}}, \qquad T_{{q,y}} = \exp(a_q + b_q\, y),
\end{{equation}}
with $Y$ national PSA production of palay and corn and $T$ a log-linear trend of each quarter fitted on the years $Y_e-7$ to $Y_e+8$ within 1987--2025, without the episode's years ($Y_e$ to the year after its last path quarter). For 1997--98 this is 1990--2005 without 1997--1999, as for the 1998 stress factors. PSA quarterly data start in 1987, so 1986--87 lacks its two 1986 quarters. Vegetables and fruits are compared by calendar year only, with the FAOSTAT calorie index of their crops (1990--2024; the items and FNRI calorie factors of \texttt{{scripts/check\_faostat\_vrpf.py}}; bananas include plantains and cooking bananas, which FAOSTAT reports apart from 2015), the same trend rule and $L_y = (T_y - Y_y)/T_y$; their quarterly PSA data (from 2010) are too short for a reliable trend (code \texttt{{scripts/forecast/observed\_episodes.py}}).

\begin{{table}}[p]
\centering
\caption{{Past episodes, rice and corn: total over the quarters of each episode, \% of a year's production. ``Then'': the El Niño shock in the conditions of the time; ``today'': the same episode replayed under today's conditions; ``observed'': the loss from all causes (positive = below trend); ``sensitivity'': the observed loss with the other moderate and strong El Niño years also left out of the trend (empty where fewer than five trend years remain).}}
\label{{tab:then}}
\footnotesize
\begin{{tabular}}{{llcccc}}
\toprule
Episode & Food & El Niño, then (90\% range) & El Niño, today & Observed & Sensitivity\\
\midrule
{chr(10).join(rows)}
\bottomrule
\end{{tabular}}
\end{{table}}

\begin{{table}}[h]
\centering
\caption{{Past episodes, vegetables and fruits: El Niño shock in the conditions of the time, total over the quarters of each episode, \% of a year's production, and the year whose conditions are used.}}
\label{{tab:thenvf}}
\small
\begin{{tabular}}{{lccc}}
\toprule
Episode & Vegetables & Fruits & Conditions of year\\
\midrule
{chr(10).join(vf)}
\bottomrule
\end{{tabular}}
\end{{table}}

\paragraph{{Vegetables and fruits, observed.}} By calendar year, the observed deviations from trend range from {dv.loc['Vegetables','min']:.1f}\% to {dv.loc['Vegetables','max']:.1f}\% for vegetables and from {dv.loc['Fruits','min']:.1f}\% to {dv.loc['Fruits','max']:.1f}\% for fruits (negative = above trend), with a noise (standard deviation of the yearly deviations on the trend years) of {sd.loc['Vegetables','min']:.1f} to {sd.loc['Vegetables','max']:.1f}\% and {sd.loc['Fruits','min']:.1f} to {sd.loc['Fruits','max']:.1f}\%. The El Niño shocks of a calendar year are at most {el['Vegetables']:.1f}\% and {el['Fruits']:.1f}\%. The annual data therefore cannot confirm or reject shocks of this size; the workbook gives them year by year with their noise (sheet ``Past episodes annual'').

\paragraph{{Reading the difference.}} The gap between the observed loss and the El Niño shock is partly other causes and partly El Niño losses that the model misses; the data cannot separate the two. In the weak episodes the observed losses are dominated by other causes and are often of the other sign. For rice in 1997--98 the El Niño shock of the time ({f1(r97.total)}\%) is close to the observed loss ({f1(obs('1997-98', 'Rice'))}\%), and in 1998Q1--Q3, without the typhoon quarter, {t97 * 100:.1f}\% against {o97 * 100:.1f}\%. For irrigated rice in 1997--98, most of the gap between the replay under today's conditions ({f1(r97.total_today)}\%) and the observed loss comes from its higher sensitivity to El Niño before 2000; for rainfed rice a large part of the gap is not explained (Table~\ref{{tab:evidence}}, panels A and B). Across all episodes, however (panel C), the same sensitivity overstates the other El Niños before 2000: for {", ".join(D(e) for e in pre_o)} the rice El Niño shocks of the time add to {gp[0] * 100:.1f}\% against {gp[1] * 100:.1f}\% observed, while the same episodes under today's conditions add to {gp[2] * 100:.1f}\%. From 2000 the shocks add to {gq[0] * 100:.1f}\% against {gq[1] * 100:.1f}\% observed. The observed loss is inside the 90\% range in {ga[3]} of {ga[4]} episodes. The high sensitivity of rice before 2000 should therefore be read as largely specific to 1997--98 (the severity of that drought, irrigation at the time, or an estimate resting mainly on that episode), not as a general feature of the years before 2000, and DEFINE-PH should be calibrated on all episodes together, not on 1997--98 alone. The 1998-type path of Section~\ref{{sec:worst}} applies the 1998 sensitivity to today's rice: it is an upper bound, and this comparison supports that reading. Typhoon and flood losses enter DEFINE-PH through the catastrophe (CAT) shocks, so feeding the observed losses as well would count them twice.

\begin{{table}}[h]
\centering
\caption{{Rice evidence. A: El Niño effect per unit of RONI on national rice production (Poisson; \texttt{{outputs/tables/direct\_rice\_national\_effects.csv}}). B: 1997--98 predicted by the model estimated without 1997--98 (leave-one-episode-out, RONI only, break year chosen on the training data; \texttt{{scripts/validate\_strict.py}}), loss over the episode window. C: every episode, El Niño shock in the conditions of the time against the observed loss from all causes, \% of a year's production.}}
\label{{tab:evidence}}
\small
\begin{{tabular}}{{lcccc}}
\toprule
\multicolumn{{5}}{{l}}{{A. Effect per unit of RONI, \% (t-statistic)}}\\
Rice & Harvest & Before 2000 & From 2000 & \\
\midrule
{chr(10).join(a.replace(chr(92)*2, ' & '+chr(92)*2) for a in arows)}
\midrule
\multicolumn{{5}}{{l}}{{B. 1997--98 out of sample, \% of production}}\\
Rice & Observed & With the change (break) & Without (v5 as written) & \\
\midrule
{chr(10).join(b.replace(chr(92)*2, ' & '+chr(92)*2) for b in brows)}
\midrule
\multicolumn{{5}}{{l}}{{C. All episodes}}\\
Episode & El Niño, then & Observed & Inside 90\% range & El Niño, today\\
\midrule
{chr(10).join(crows)}
\bottomrule
\end{{tabular}}
\end{{table}}

The model without the change (v5 as written) also differs in other respects (one El Niño effect, linear trends), so the comparison in panel B is not only about the change of effect.

\paragraph{{Relation to the validation.}} These shocks come from the models estimated on all the data, the episode included (in sample). The validation of the forecast model is a different test: each episode is predicted by the model estimated without it (leave-one-episode-out on the eight El Niño episodes of 1991--92 to 2023--24; workbook sheet ``Food model check'', supplementary report Table 32). Both show the same picture: single episodes differ from the model by 10 points or more, in both directions (1991--92 over-predicted; 1997--98 matched here in sample but under-predicted out of sample, as is 2009--10), while the errors average close to zero. That is why the episodes are to be used together. The observed losses of the two are not the same measure: here the loss against the trend of production, in \% of a year's production; in the validation the loss against the model's path without El Niño, over a longer window, so they cannot be compared one to one.

\paragraph{{Use in DEFINE-PH.}} The shocks as they happened were offered to SOAS in December 2026 for calibrating DEFINE-PH against past outcomes; these are they. The shocks delivered for DEFINE-PH are the El Niño shocks only; the observed losses are context, not shocks. The two answer different questions. The observed loss from all causes is the relevant input where the economy's response to the whole fall in production matters, since the economy of the time responded to the whole fall, whatever its cause. The El Niño shocks of the conditions of the time are the relevant input for checking the chain from El Niño to the economy, run as separate scenarios against the outcomes observed, part of the gap being other causes. Single episodes differ widely, so the episodes are more informative together than one by one: 1991--92 had a rice shock of the time as large as 1997--98, but a much smaller observed loss.

\paragraph{{Sensitivity of the observed losses to the trend years.}} With the other moderate and strong El Niño years of each window (a quarter of RONI of 1.0 or more, and the year after) also left out of the trend, the observed rice and corn losses change by {min(diffs):.1f} to {max(diffs):.1f} points (Table~\ref{{tab:then}}, last column); for rice in 1997--98, {f1(obs('1997-98', 'Rice', 'observed_loss_excl_moderate'))}\% instead of {f1(obs('1997-98', 'Rice'))}\%. These rest on fewer trend years. The main measure keeps more trend years and is the one behind the 1998 stress factors; the workbook gives both.

"""
    s = TEX.read_text()
    i = s.index(r"\section{Past episodes in the conditions of the time}")
    j = s.index(r"\end{document}")
    TEX.write_text(s[:i] + sec + s[j:])
    print("wrote", TEX)


if __name__ == "__main__":
    main()
