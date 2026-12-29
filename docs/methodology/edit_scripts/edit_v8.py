"""Methodology v7 -> v8 (29 Dec 2026, January 2027 revision): WBGT models with the positive RONI accumulated over
12 months; food test of the same accumulation. Writes tracked changes (author Alper Aras) into un/word/document.xml.
Usage: python edit_v8.py NUMBERS.json"""
import json
import re
import sys
from xml.sax.saxutils import escape

N = json.load(open(sys.argv[1]))
AUTH, DATE = "Alper Aras", "2026-12-29T12:00:00Z"
P = "un/word/document.xml"
x = open(P, encoding="utf8").read()
_id = [9000]


def nid():
    _id[0] += 1
    return _id[0]


def run(rpr, t, tag="w:t"):
    return f'<w:r>{rpr}<{tag} xml:space="preserve">{escape(t)}</{tag}></w:r>'


def tracked(rpr, before, old, new, after):
    out = run(rpr, before) if before else ""
    if old:
        out += f'<w:del w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}">{run(rpr, old, "w:delText")}</w:del>'
    if new:
        out += f'<w:ins w:id="{nid()}" w:author="{AUTH}" w:date="{DATE}">{run(rpr, new)}</w:ins>'
    out += run(rpr, after) if after else ""
    return out


def replace(old, new, anchor=None):
    """Replace text `old` (inside one run) by `new`; `old` may be '' with `anchor` to insert after the anchor."""
    global x
    key = old or anchor
    hits = [m for m in re.finditer(r'<w:r>(<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?<w:t(?: [^>]*)?>([^<]*)</w:t></w:r>', x,
                                   flags=re.S) if escape(key) in m.group(2)]
    assert len(hits) == 1, (key[:70], len(hits))
    m = hits[0]
    rpr, t = m.group(1) or "", m.group(2)
    from xml.sax.saxutils import unescape
    t = unescape(t)
    i = t.index(key)
    if old:
        b, a = t[:i], t[i + len(old):]
    else:
        b, a = t[:i + len(anchor)], t[i + len(anchor):]
    x = x[:m.start()] + tracked(rpr, b, old, new, a) + x[m.end():]


# 1. WBGT model predictor (labour note, simulation step 2)
replace("with the same predictors, lag sets, cross-validation and choice of ",
        "with the same cross-validation and choice of ")
replace(" as in Stage 1: the RONI of the same month and of six months earlier.",
        " as in Stage 1, and one predictor: the positive RONI accumulated over the 12 months up to the target month, "
        "the sum of max(RONI, 0) over that month and the eleven before it (January 2027 revision). Until December "
        "2026 the predictors were the RONI of the same month and of six months earlier, as in Stage 1. An El Niño heats "
        "the Philippines more the longer it lasts, which the two lags could not follow, and the accumulated RONI also "
        "carries the heat that stays for some months after the peak of the El Niño (Strong episodes, below).")

# 2. Onset quarters
replace(" In the months of an onset the model cools WBGT while RONI rises, which gives a gain. The recent onsets (1997, "
        "2015 and 2023) and the observed July to September 2026 do not support it, so for the current forecast the first "
        "two quarters of the path (2026Q2 and 2026Q3) are set to zero in the central shock, the range and the stress "
        "path. For the same reason, the onset-quarter gains of the replayed episodes and of the unit path (1997Q2–Q3, "
        "2015Q2–Q3, 2023Q3 and 2001Q3) are also set to zero. A check of every El Niño onset since 1951 (27 December "
        "2026) shows that the gain was real before 1997 (on average −2.3 percent in agriculture in the third quarter of "
        "the onset year) but small and not significant since then (−0.5 percent), while the model, estimated on all "
        "years, gives −2.4 percent for these recent onsets.",
        " Until December 2026 the model gave a gain in the months of an onset, cooling WBGT while RONI rises. The "
        "recent onsets (1997, 2015 and 2023) and the observed July to September 2026 do not support it: a check of "
        "every El Niño onset since 1951 (27 December 2026) shows that the gain was real before 1997 (on average −2.3 "
        "percent in agriculture in the third quarter of the onset year) but small and not significant since then (−0.5 "
        "percent), while that model, estimated on all years, gave −2.4 percent for these recent onsets. The first two "
        "quarters of the forecast path (2026Q2 and 2026Q3) were therefore set to zero in the central shock, the range "
        "and the stress path, and so were the onset quarters of the replayed episodes and of the unit path (1997Q2–Q3, "
        "2015Q2–Q3, 2023Q3 and 2001Q3). With the accumulated RONI the model gives small losses in these quarters "
        f"instead of a gain (agriculture {N['onset_q2']} and {N['onset_q3']} percent in 2026Q2 and 2026Q3). These two "
        "quarters have passed and the observed July to September 2026 gave no loss (a gain of 0.87 percent in "
        "agriculture under the observed weather), so the zero quarters are kept, for all paths alike.")

# 3. Strong episodes
replace(" The model captures the average El Niño but underpredicts the strong ones. By the RONI, every El Niño with a "
        "monthly peak of 2 or more is strong: since 1970 these are 1972–73, 1982–83, 1991–92, 1997–98 and 2015–16. "
        "Over these five the outdoor WBGT, national, rose 0.22 °C above its neutral year on average, against 0.12 °C "
        "predicted by the model estimated without the episode; four of the five were hotter than predicted (1991–92, "
        "after Pinatubo, was not). 1957–58 and 1965–66 come before satellite data and are not used for this check; "
        "2023–24 (peak 1.55) is moderate. A stronger response after 2000 and a response that grows faster than RONI "
        "were tested and are not supported by the data, so the model is kept. The strong episodes are instead covered "
        "by the 1998-type path.",
        " Until December 2026 the model captured the average El Niño but underpredicted the strong ones. By the RONI, "
        "every El Niño with a monthly peak of 2 or more is strong: since 1970 these are 1972–73, 1982–83, 1991–92, "
        "1997–98 and 2015–16 (1957–58 and 1965–66 come before satellite data and are not used for this check; 2023–24, "
        "peak 1.55, is moderate). Over these five the outdoor WBGT, national, rose 0.22 °C above its neutral year on "
        "average, against 0.12 °C predicted by the model estimated without the episode; four of the five were hotter "
        "than predicted (1991–92, after Pinatubo, was not). A stronger response after 2000, a response that grows "
        "faster than RONI, the temperature and dew point forecasts of the C3S systems and the warming of the Indian "
        "Ocean were tested and did not close the gap through the El Niño alone. What the data do show is that the heat "
        "builds up with the length of the episode: the positive RONI accumulated over 12 months fits the strong "
        "episodes better than the two lags and than sums over 18 or 24 months, and it is used from January 2027 (step 2 "
        f"above). With it the same five episodes rose {N['se_obs']} °C above the model's neutral year against "
        f"{N['se_pred']} °C predicted without the episode (90th percentile {N['se90_obs']} against {N['se90_pred']} °C, "
        "before 0.14 against 0.03 °C). The agricultural labour shocks of the three strong El Niños of the data since 1986 (1991–92, 1997–98 and 2015–16) in the climate of their time "
        f"(sheet 'Past episodes totals' of the workbook) average {N['pe_strong_new']} percent of a year against {N['pe_strong_obs']} "
        f"percent under the observed weather ({N['pe_strong_old']} percent before), and the mean absolute error over "
        f"the El Niños since 1986 falls from {N['pe_mae_old']} to {N['pe_mae_new']} points. 1997–98 stays below its "
        f"observed heat ({N['pe98_new']} against {N['pe98_obs']} percent) and the moderate 2023–24 is overpredicted "
        f"({N['pe23_new']} against {N['pe23_obs'].replace('-', '−')} percent). The 1998-type path is kept for stress runs.")

# 4. Response at very high RONI
replace(" In January to March after a strong El Niño the data show no effect of the same-month RONI, while the model "
        "gives a smaller loss at higher RONI. For a forecast, the members whose January to March RONI is above that of "
        "the median path therefore take the median path’s response in that quarter. This changes the range and the "
        "stress path, not the central shock. A model without the same-month RONI was tested on 27 December 2026: it "
        "removes this effect and the onset gain by construction, but it reproduces the observed heat shock of past El "
        "Niño quarters less well (correlation 0.30 against 0.39), so the model is kept and both adjustments stay.",
        " In January to March after a strong El Niño the data show no effect of the same-month RONI, while the model "
        "of December 2026 gave a smaller loss at higher RONI. For a forecast, the members whose January to March RONI "
        "is above that of the median path therefore take the median path’s response in that quarter. This changes the "
        "range and the stress path, not the central shock. The rule is kept with the accumulated RONI, one-sided as "
        "before, so that a stronger El Niño cannot give a smaller loss than the median path in that quarter.")

# 5. Results for the December 2026 forecast
replace(" Total loss over the path, in percent of a year’s labour productivity: agriculture 3.43 percent (90 percent "
        "range 2.31 to 5.12; stress path 5.15), electricity 0.35 percent (0.17 to 0.60; 0.61) and the other sector 0.82 "
        "percent (0.53 to 1.30; 1.30), with the forecast amplitude correction of Section 3.5 (k = 0.78; without it "
        "3.80, 0.38 and 0.92 percent). The 1998-type path gives 3.59, 0.52 and 0.98 percent, and the worst case 4.87, "
        "0.76 and 1.37 percent.",
        " Total loss over the path, in percent of a year’s labour productivity, with the WBGT models of the January "
        f"2027 revision: agriculture {N['ag']} percent (90 percent range {N['ag_lo']} to {N['ag_hi']}; stress path "
        f"{N['ag_st']}), electricity {N['el']} percent ({N['el_lo']} to {N['el_hi']}; {N['el_st']}) and the other "
        f"sector {N['ot']} percent ({N['ot_lo']} to {N['ot_hi']}; {N['ot_st']}), with the forecast amplitude "
        f"correction of Section 3.5 (k = 0.78). The 1998-type path gives {N['ag98']}, {N['el98']} and {N['ot98']} "
        f"percent, and the worst case {N['agw']}, {N['elw']} and {N['otw']} percent. With the models of December 2026 "
        "the totals were 3.43, 0.35 and 0.82 percent (1998-type 3.59, 0.52 and 0.98; worst case 4.87, 0.76 and 1.37). "
        "The rise comes from the length of the forecast El Niño, whose peak is above any value since 1950 and which "
        "lasts to August 2027: the losses now continue into 2027Q3 to 2028Q1. The 1998-type path is now close to the "
        "central path, since the model reproduces most of the heat of 1997–98.")
replace(" The tests of 27 December 2026 are in Section 7 of that report.",
        " The tests of 27 December 2026 are in Section 7 of that report, and those of the January 2027 revision "
        "(accumulated RONI) in Section 8.")

# 6. Food: same accumulation tested in the direct approach
replace("", " Equal lag weights, that is the positive RONI accumulated over the four quarters, the form adopted for the "
        "labour channel in January 2027, were tested on 29 December 2026 with each strong El Niño left out in turn. "
        "The error for 1997–98 grows (irrigated palay −7.7 against −2.5 points, rainfed palay −19.2 against −15.0) and "
        "the mean absolute error over the three episodes rises for palay (irrigated 3.5 against 1.6 points, rainfed 8.5 "
        "against 7.8) and barely changes for corn (4.7 against 4.9), so the binomial weights are kept: they already "
        "accumulate the El Niño over four quarters.",
        anchor="The free-lag version of Equation (4) is estimated as a benchmark.")

open(P, "w", encoding="utf8").write(x)
print("done")
