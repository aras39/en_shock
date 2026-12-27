"""All El Nino episodes since 1986 for the past-episodes sheets (January 2027 revision; Alper, 27 Dec 2026).

Rule, on quarterly RONI (mean of the three months):
    an episode is a run of consecutive quarters with RONI >= 0.5, kept if it lasts two quarters or more or
    peaks at 0.9 or more; its path is that run (the quarters of RONI >= 0.5).
It reproduces the three replayed paths of the delivery file (1997Q2-1998Q1, 2015Q2-2016Q1, 2023Q3-2024Q1)
and adds the weaker episodes, so that DEFINE-PH can be calibrated over its whole data period.

Trend years of the observed losses (observed_episodes.py), for an episode starting in year Y0 and whose path
ends in year Y1: W = Y0-7 ... Y0+8, within the data (1987-2025), without the episode's years Y0 ... Y1+1.
For 1997-98 this is 1990-2005 without 1997-1999, as for the 1998 stress factors.
"""
import pandas as pd

from common import S

THRESHOLD, MIN_QUARTERS, MIN_PEAK = 0.5, 2, 0.9
FIRST, DATA_YEARS = "1986Q1", (1987, 2025)


def label(a, b):
    return f"{a.year}" if a.year == b.year else f"{a.year}-{str(b.year)[2:]}"


def episodes():
    """label -> (first quarter, last quarter) of the path, as strings."""
    r = S.quarterly("roni")
    r.index = pd.PeriodIndex(r.index, freq="Q")
    r = r.loc[pd.Period(FIRST, "Q"):]
    out, run = {}, []
    for p, v in list(r.items()) + [(None, -9)]:
        if v >= THRESHOLD:
            run.append((p, v))
            continue
        if run and (len(run) >= MIN_QUARTERS or max(x for _, x in run) >= MIN_PEAK):
            a, b = run[0][0], run[-1][0]
            out[label(a, b)] = (str(a), str(b))
        run = []
    return out


def path(a, b):
    idx = pd.DataFrame({"roni": S.quarterly("roni"), "dmi": S.quarterly("dmi")})
    idx.index = pd.PeriodIndex(idx.index, freq="Q")
    return idx.loc[pd.Period(a, "Q"):pd.Period(b, "Q")]


def trend_window(a, b):
    y0, y1 = int(a[:4]), int(b[:4])
    lo, hi = DATA_YEARS
    years = range(max(lo, y0 - 7), min(hi, y0 + 8) + 1)
    return years, tuple(range(y0, y1 + 2))


if __name__ == "__main__":
    r = S.quarterly("roni")
    r.index = pd.PeriodIndex(r.index, freq="Q")
    for k, (a, b) in episodes().items():
        w, e = trend_window(a, b)
        seg = r.loc[pd.Period(a, "Q"):pd.Period(b, "Q")]
        print(f"{k:8s} {a}-{b}  n={len(seg)} peak={seg.max():.2f}  trend {w[0]}-{w[-1]} without {e[0]}-{e[-1]}")
