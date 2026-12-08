"""World rice price shock: price note of the DEFINE-PH methodology (v5, "El Nino and food prices"),
Section 2, Eqs. (1)-(2).

The direct approach of the agricultural note (Eqs. A4-A6), for one quarterly series:

  ln p_q = alpha + B^R sum_{j=1..K} w_j(theta^R) RONI_{q-j} + lambda' Z_q + s_{qtr(q)} + tau t_q + e_q   (1)

  w_j(theta) = C(K-1, j-1) theta^(K-j) (1-theta)^(j-1)      (A5; theta near 1 puts the weight on lag 1)

  S_q = exp( B^R sum_j w_j(theta^R) RONI^S_{q-j} ) - 1                                                 (2)

p is the export price of Thai 5% broken white rice (World Bank Pink Sheet) in US dollars, deflated by a
world price index: the World Bank's MUV index (manufactures unit value), the deflator of its real
commodity prices. Z holds the real prices of fertiliser (urea) and crude oil, deflated the same way, and
a ban indicator, 1 in any quarter in which India, Thailand or Viet Nam had a ban on its main traded
rice in force (data/prices/rice_export_bans.csv). s are quarter-of-year effects and t a linear trend.
The Viet Nam 5% price and the FAO All Rice Price Index are used as checks (note Section 2.2); FAO shows its
index monthly only from 2022 and as annual averages from 1990, so the FAO check is annual.

Fertiliser: the Pink Sheet's DAP price starts only in January 1967, so the main specification uses urea
alone (from 1960) and adds DAP as a check from 1967 (see CONTROLS and CONTROLS_WITH_DAP). Requiring DAP
would silently start the sample in 1967 and drop the 1963 and 1965-66 El Ninos.

The timing parameter is chosen on a grid by profile estimation (A6); the lag coefficients are
B w_j(theta); standard errors are Newey-West with the bandwidth rule of src/estimation/panel.py on the
ginevra-agriculture branch (Driscoll-Kraay with a single unit). RONI only, as agreed for all channels;
the DMI enters only as a variant.

The shock holds the controls at their neutral values, so it excludes export bans. The RONI effect is not
significant (B^R = -0.031, p = 0.25) and its sign depends on the timing, so the central shock sets B^R = 0:
S = 0 (CENTRAL_ZERO; Alper, Dec 2026). Eq. (2) with the estimated B^R is kept as a sensitivity
(S_roni_est). The export ban scenario, (1 + S) exp(lambda_b b^S_q) - 1 = exp(lambda_b b^S_q) - 1 since
S = 0, depends only on the ban coefficient. Bans are no more frequent in El Nino quarters
(scripts/helpers/prices_ban_risk.py), so it is a separate stress scenario that can be combined with the
El Nino scenario, not an effect of El Nino; the ban is assumed to last for the path quarters with
RONI >= 0.5. SOAS applies the shocks to rice imports only (Alper, Nov 2026), with no Eq. (2a) scaling.

The lag profile, the theta grid and the error formula mirror src/estimation/direct.py and
src/estimation/panel.py on ginevra-agriculture, so that the price and the crop shocks are estimated
the same way; they are restated here for a single series rather than imported, until the branches are
merged. Only numpy and pandas are needed (no scipy or statsmodels).
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def configure(config=None) -> None:
    """Points the inputs and outputs at the paths of a config file: config.yaml (or the file in STAGE1_CONFIG, as for
    Stage 1) by default, with relative paths taken from the config file's folder. paths.prices_dir holds the price
    inputs, paths.roni_monthly_file and paths.dmi_file the indices, paths.outputs_dir the outputs (the C3S forecast
    path of step 04 is outputs/shared/path.csv). The scripts call it with their --config before reading anything."""
    global PRICES, RONI_MONTHLY_FILE, DMI_FILE, OUTPUTS, FAO_FILE, FAO_ANNUAL_FILE, BAN_FILE, FORECAST_PATH
    import yaml
    f = Path(config or os.environ.get("STAGE1_CONFIG", ROOT / "config.yaml")).resolve()
    paths = yaml.safe_load(f.read_text(encoding="utf-8"))["paths"]

    def get(key: str) -> Path:
        p = Path(os.path.expanduser(str(paths[key])))
        return p if p.is_absolute() else f.parent / p
    PRICES, RONI_MONTHLY_FILE, DMI_FILE, OUTPUTS = (get("prices_dir"), get("roni_monthly_file"), get("dmi_file"),
                                                    get("outputs_dir"))
    FAO_FILE = PRICES / "fao_all_rice_price_index.csv"
    FAO_ANNUAL_FILE = PRICES / "fao_all_rice_price_index_annual.csv"
    BAN_FILE = PRICES / "rice_export_bans.csv"
    FORECAST_PATH = OUTPUTS / "shared" / "path.csv"
    for name in ("_pink_sheet_monthly", "_muv_annual", "_index_quarterly"):    # files read before are read again
        if name in globals():
            globals()[name].cache_clear()


def rel(p: Path) -> str:
    """A path relative to the repository when it is inside it (for messages)."""
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


configure()
THETA_GRID = np.round(np.arange(0.05, 0.951, 0.05), 2)

# Pink Sheet column -> short name (matched on the start of the header, case-insensitive)
PINK = {"rice, thai 5": "rice_thai5", "rice, viet": "rice_viet5", "urea": "urea", "dap": "dap",
        "crude oil, average": "oil"}

CONTROLS = ("lnurea", "lnoil", "ban")                       # main: urea from 1960
CONTROLS_WITH_DAP = ("lnurea", "lndap", "lnoil", "ban")     # check: DAP from 1967

# Episodes replayed as paths: the quarters with RONI >= 0.5 of the three strong El Ninos, as in
# scripts/shocks_direct.py on ginevra-agriculture
EPISODE_PATHS = {"1997-98": ("1997Q2", "1998Q1"), "2015-16": ("2015Q2", "2016Q1"),
                 "2023-24": ("2023Q3", "2024Q1")}
UNIT_PATH = "unit RONI +1 (4 quarters from Q3)"


# ------------------------------------------------------------------ data
def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def _monthly_index(strings) -> pd.PeriodIndex:
    return pd.DatetimeIndex(pd.to_datetime(pd.Series(strings).astype(str), format="%Y-%m")).to_period("M")


def pink_sheet_monthly(path: Path | None = None) -> pd.DataFrame:
    """Monthly nominal prices (USD) from the 'Monthly Prices' sheet of the Pink Sheet, for the series
    of PINK; missing values ('...') become NaN. Read once per run."""
    return _pink_sheet_monthly(str(path or PRICES / "CMO-Historical-Data-Monthly.xlsx")).copy()


@lru_cache(maxsize=None)
def _pink_sheet_monthly(path: str) -> pd.DataFrame:
    path = Path(path)
    raw = pd.read_excel(path, sheet_name="Monthly Prices", header=None)
    hdr = next(i for i in range(len(raw)) if any(_norm(v).startswith("rice, thai 5") for v in raw.iloc[i]))
    names = [_norm(v) for v in raw.iloc[hdr]]
    dates = raw.iloc[:, 0].astype(str).str.strip()
    rows = dates.str.fullmatch(r"\d{4}M\d{2}").to_numpy()
    out = {}
    for key, short in PINK.items():
        cols = [j for j, n in enumerate(names) if n.startswith(key)]
        if not cols:
            raise ValueError(f"no column starting with '{key}' in {path.name}")
        out[short] = pd.to_numeric(raw.loc[rows, cols[0]], errors="coerce").to_numpy(float)
    idx = _monthly_index([f"{d[:4]}-{d[5:]}" for d in dates[rows]])
    return pd.DataFrame(out, index=idx)


FAO_PRICE = "fao_all_rice"   # price option of build() for the FAO check


def fao_all_rice_monthly(path: Path | None = None) -> pd.Series:
    """The FAO All Rice Price Index (FARPI): a Laspeyres index of 21 export quotations covering all rice
    types (2014-2016 = 100, nominal, US dollars), monthly from January 1990 (FAO Rice Price Update).
    FAO's public dashboard shows it monthly only from January 2022, so the series from 1990 has to be
    requested from FAO (Rice-Network@fao.org) and saved as data/prices/fao_all_rice_price_index.csv,
    with columns month (YYYY-MM) and farpi. Until then the FAO check is annual (fao_all_rice_annual)."""
    path = path or FAO_FILE
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: the monthly FAO All Rice Price Index from 1990, "
                                "requested from FAO, with columns month (YYYY-MM) and farpi")
    df = pd.read_csv(path)
    s = pd.Series(pd.to_numeric(df["farpi"], errors="coerce").to_numpy(float),
                  index=pd.DatetimeIndex(pd.to_datetime(df["month"].astype(str))).to_period("M"),
                  name=FAO_PRICE)
    return s.dropna().sort_index()


def fao_all_rice_annual(path: Path | None = None) -> pd.Series:
    """Annual averages of the FAO All Rice Price Index (2014-2016 = 100, nominal), 1990-2025, as shown in
    the 'FAO ALL RICE PRICE INDEX' chart of the FAO Rice Price Update dashboard (November 2026 issue, read
    on 2 Dec 2026; 2021-2025 agree with the issue's table). FAO shows the index monthly only from January
    2022, so the check that uses this series is annual (fao_annual in scripts/helpers/prices_estimate_rice.py)."""
    df = pd.read_csv(path or FAO_ANNUAL_FILE)
    return pd.Series(df["farpi"].to_numpy(float), index=pd.Index(df["year"].astype(int), name="year"),
                     name="farpi")


def muv_annual(path: Path | None = None) -> pd.Series:
    """The World Bank MUV index, annual, from the first sheet of the annual Pink Sheet file that has
    a column headed 'MUV' (in the September 2026 file: 'Annual Prices (Real)', 1960-2025). Read once
    per run; the usual sheet is tried first, since reading the whole book takes several seconds."""
    return _muv_annual(str(path or PRICES / "CMO-Historical-Data-Annual.xlsx")).copy()


@lru_cache(maxsize=None)
def _muv_annual(path: str) -> pd.Series:
    path = Path(path)
    try:
        s = _muv_from_sheet(pd.read_excel(path, sheet_name="Annual Prices (Real)", header=None),
                            "Annual Prices (Real)")
        if s is not None:
            return s
    except ValueError:  # no sheet of that name in this release
        pass
    for name, raw in pd.read_excel(path, sheet_name=None, header=None).items():
        s = _muv_from_sheet(raw, name)
        if s is not None:
            return s
    raise ValueError(f"no MUV column in {path.name}")


def _muv_from_sheet(raw: pd.DataFrame, name: str) -> pd.Series | None:
    """The column headed 'MUV...' in the first 15 rows of a sheet, by year (first column), or None."""
    for i in range(min(len(raw), 15)):
        cols = [j for j, v in enumerate(raw.iloc[i]) if "muv" in _norm(v)]
        if cols:
            yrs = pd.to_numeric(raw.iloc[i + 1:, 0], errors="coerce").to_numpy(float)
            v = pd.to_numeric(raw.iloc[i + 1:, cols[0]], errors="coerce").to_numpy(float)
            ok = np.isfinite(yrs) & np.isfinite(v)
            s = pd.Series(v[ok], index=yrs[ok].astype(int), name=f"MUV ({name})")
            return s[~s.index.duplicated()].sort_index()
    return None


def quarterly_mean(m):
    """Calendar-quarter mean of a monthly series or frame; a quarter with a missing month is NaN."""
    g = m.groupby(m.index.asfreq("Q"))
    return g.mean().where(g.count() == 3)


def deflator(kind: str, quarters: pd.PeriodIndex) -> pd.Series:
    """'muv': annual MUV, log-linearly interpolated between mid-years and extended past the last year
    at its last annual growth; 'cpi': US CPI (all items, not seasonally adjusted), quarterly mean;
    'none': 1."""
    if kind == "none":
        return pd.Series(1.0, index=quarters)
    if kind == "cpi":
        c = pd.read_csv(PRICES / "fred_CPIAUCNS.csv")
        idx = pd.DatetimeIndex(pd.to_datetime(c.iloc[:, 0])).to_period("M")
        s = pd.Series(pd.to_numeric(c.iloc[:, 1], errors="coerce").to_numpy(float), index=idx)
        return quarterly_mean(s).reindex(quarters)
    if kind == "muv":
        a = np.log(muv_annual())
        x = a.index.to_numpy(float) + 0.5                                   # mid-year
        tq = quarters.year.to_numpy(float) + (quarters.quarter.to_numpy(float) - 0.5) / 4
        v = np.interp(tq, x, a.to_numpy())
        g_end = a.iloc[-1] - a.iloc[-2]
        g_start = a.iloc[1] - a.iloc[0]
        v = np.where(tq > x[-1], a.iloc[-1] + g_end * (tq - x[-1]), v)
        v = np.where(tq < x[0], a.iloc[0] + g_start * (tq - x[0]), v)
        return pd.Series(np.exp(v), index=quarters)
    raise ValueError(kind)


def index_quarterly(name: str) -> pd.Series:
    """RONI (data/indices/roni/roni_nino34_monthly_ersst.csv, monthly relative Nino-3.4) or DMI
    (data/indices/dmi/dmi_had.csv), calendar-quarter means, as climate.indices.quarterly on ginevra-agriculture."""
    return _index_quarterly(name).copy()


@lru_cache(maxsize=None)
def _index_quarterly(name: str) -> pd.Series:
    if name == "roni":
        df = pd.read_csv(RONI_MONTHLY_FILE)
        s = pd.Series(pd.to_numeric(df["rel_ssta"], errors="coerce").to_numpy(float),
                      index=_monthly_index(df["month"]))
    elif name == "dmi":
        df = pd.read_csv(DMI_FILE, skipinitialspace=True)
        df.columns = df.columns.str.strip()
        s = pd.Series(pd.to_numeric(df["DMI"], errors="coerce").to_numpy(float),
                      index=pd.DatetimeIndex(pd.to_datetime(df["Date"])).to_period("M"))
    else:
        raise ValueError(name)
    s = s.mask(s <= -9998)
    return quarterly_mean(s).rename(name)


MAJOR_EXPORTERS = ("india", "thailand", "vietnam")   # large enough to move the world price (Alper, Nov 2026)
MINOR_TYPES = ("broken rice",)                       # not the exporter's main traded rice (India: non-basmati white)
BAN_VARIANTS = ("main", "india_sep2022", "all")

# Measures in the ban file that were reviewed and are not bans, so they enter no variant (Alper, Dec 2026).
# (country, start_date, reason)
REVIEWED_EXCLUDED = (
    ("vietnam", "2001-12-01",
     "a non-binding call to limit exports, not a ban; no visible market effect (world prices near a 15-year low, "
     "Viet Nam's exports rising from about 3.5 Mt in 2001 to a planned 3.8 Mt in 2002); not an El Nino period"),
)


def bans() -> pd.DataFrame:
    """Rice export bans, data/prices/rice_export_bans.csv, one row per ban: IFPRI's Food and Fertilizer
    Export Restrictions Tracker from 2007 and bans compiled from the literature before 2007 (column
    dataset). Merged from vans_rice_export_restrictions.csv and vans_rice_export_bans_pre2007.csv."""
    b = pd.read_csv(BAN_FILE)
    b["country"] = b["country"].str.strip().str.lower()
    b["products"] = b["products"].str.strip().str.lower()
    for c in ("start_date", "end_date"):
        b[c] = pd.to_datetime(b[c], format="%Y-%m-%d")
    drop = np.zeros(len(b), bool)
    for country, start, _ in REVIEWED_EXCLUDED:
        drop |= ((b["country"] == country) & (b["start_date"] == pd.Timestamp(start))).to_numpy()
    return b[~drop].reset_index(drop=True)


def ban_intervals(variant: str = "main") -> pd.DataFrame:
    """The bans that enter the indicator.

    main           bans by India, Thailand and Viet Nam on their main traded rice; India's broken-rice ban
                   of Sep 2022 is left out (with a 20% duty, its international impact was limited)
    india_sep2022  robustness: main, with India's restriction starting at the broken-rice ban (8 Sep 2022)
                   instead of the non-basmati white rice ban (20 Jul 2023)
    all            check: every ban in the file, any country and rice type
    The measures in REVIEWED_EXCLUDED are in no variant."""
    b = bans()
    if variant == "all":
        return b
    major = b[b["country"].isin(MAJOR_EXPORTERS)]
    main = major[~major["products"].isin(MINOR_TYPES)]
    if variant == "main":
        return main
    if variant == "india_sep2022":
        br = major[(major["country"] == "india") & major["products"].isin(MINOR_TYPES)]
        later = main[(main["country"] == "india") & (main["start_date"] > br["start_date"].min())]
        if br.empty or later.empty:
            raise ValueError("india_sep2022: no Indian broken-rice ban followed by a main-type ban in the file")
        bridge = br.assign(end_date=later["start_date"].min() - pd.Timedelta(days=1))
        return pd.concat([main, bridge], ignore_index=True)
    raise ValueError(f"ban variant {variant!r}; one of {BAN_VARIANTS}")


BAN_FORMS = ("any", "share")
BAN_FORM = "any"     # default form of the ban variable in build(); the scripts set it with --ban-form


def ban_indicator(quarters: pd.PeriodIndex, variant: str = "main", form: str | None = None) -> pd.Series:
    """The ban variable of quarter q, from the bans of the variant. A ban without an end date counts on its
    start date only.

    any    B_q = 1 if a ban was in force on any day of the quarter, else 0 (main; Alper, Nov 2026)
    share  B_q = share of the quarter's days with at least one ban in force (union of the bans, so
           overlapping bans are not counted twice)"""
    form = form or BAN_FORM
    if form not in BAN_FORMS:
        raise ValueError(f"ban form {form!r}; one of {BAN_FORMS}")
    iv = ban_intervals(variant)
    if form == "any":
        on = pd.Series(0.0, index=quarters)
        for _, x in iv.iterrows():
            s = x["start_date"]
            e = x["end_date"] if pd.notna(x["end_date"]) else s
            on[(quarters.start_time <= e) & (quarters.end_time >= s)] = 1.0
        return on.rename("ban")
    days = pd.date_range(quarters.min().start_time, quarters.max().end_time.normalize(), freq="D")
    on = np.zeros(len(days), bool)
    for _, x in iv.iterrows():
        s = x["start_date"]
        e = x["end_date"] if pd.notna(x["end_date"]) else s
        on |= (days >= s) & (days <= e)
    share = pd.Series(on.astype(float), index=days).groupby(days.to_period("Q")).mean()
    return share.reindex(quarters).fillna(0.0).rename("ban")


BAN_SPLIT = ("ban_india_alone", "ban_other_alone", "ban_multi")


def ban_by_exporter(quarters: pd.PeriodIndex, variant: str = "main") -> pd.DataFrame:
    """The ban quarters of the variant (form 'any'), split by which of MAJOR_EXPORTERS had a ban in force:
    India alone, Thailand or Viet Nam alone, or two or three of them at once. For the check of which bans
    drive the ban coefficient (Alper, Dec 2026)."""
    iv = ban_intervals(variant)
    on = {}
    for c in MAJOR_EXPORTERS:
        s = pd.Series(0.0, index=quarters)
        for _, x in iv[iv["country"] == c].iterrows():
            st = x["start_date"]
            e = x["end_date"] if pd.notna(x["end_date"]) else st
            s[(quarters.start_time <= e) & (quarters.end_time >= st)] = 1.0
        on[c] = s
    on = pd.DataFrame(on)
    n = on.sum(axis=1)
    return pd.DataFrame({"ban_india_alone": ((on["india"] == 1) & (n == 1)).astype(float),
                         "ban_other_alone": ((on["india"] == 0) & (n == 1)).astype(float),
                         "ban_multi": (n >= 2).astype(float)}, index=quarters)


def lag_matrix(x: pd.Series, quarters: pd.PeriodIndex, K: int, first_lag: int = 1) -> np.ndarray:
    """n x K matrix of x at quarters q - first_lag, ..., q - first_lag - K + 1."""
    return np.column_stack([x.reindex(quarters - j).to_numpy(float) for j in range(first_lag, first_lag + K)])


@dataclass
class Data:
    """One row per quarter: y, controls, q, t, year, and the values one and four quarters earlier
    (y_lag1, y_lag4, <control>_lag4), so that every row carries what the check forms need and rows
    can be resampled freely by the bootstrap."""
    frame: pd.DataFrame
    lagsR: np.ndarray            # n x K lags of RONI
    lagsD: np.ndarray            # n x K lags of DMI
    lagsR4: np.ndarray           # the same, four quarters earlier
    lagsD4: np.ndarray
    price: str
    deflator: str

    def subset(self, mask) -> "Data":
        m = np.asarray(mask, bool)
        return Data(self.frame[m], self.lagsR[m], self.lagsD[m], self.lagsR4[m], self.lagsD4[m],
                    self.price, self.deflator)

    def take(self, idx) -> "Data":
        return Data(self.frame.iloc[idx], self.lagsR[idx], self.lagsD[idx], self.lagsR4[idx],
                    self.lagsD4[idx], self.price, self.deflator)


def build(price: str = "rice_thai5", defl: str = "muv", start: str = "1960Q1", end: str = "2025Q4",
          K: int = 6, first_lag: int = 1, ban_variant: str = "main", ban_form: str | None = None) -> Data:
    """Quarterly estimation data: ln real price; ln real urea, DAP and oil; the export ban indicator
    (ban_indicator); quarter of the year; a linear trend (decades from 2000); the lags of RONI and DMI.
    price: a short name of PINK (US dollars a tonne) or FAO_PRICE (the FAO index, 2014-2016 = 100;
    price_usd then holds the index), deflated by defl.
    Rows need the price, urea, oil and the RONI lags; DAP and DMI may be missing (those rows drop out
    only of the specifications that use them)."""
    m = pink_sheet_monthly()
    if price == FAO_PRICE:
        m = m.join(fao_all_rice_monthly(), how="outer")
    q = quarterly_mean(m)
    quarters = pd.period_range(start, end, freq="Q")
    q = q.reindex(quarters)
    d = deflator(defl, quarters)
    f = pd.DataFrame(index=quarters)
    f["price_usd"] = q[price]
    f["y"] = np.log(q[price] / d)
    f["lnurea"] = np.log(q["urea"] / d)
    f["lndap"] = np.log(q["dap"] / d)
    f["lnoil"] = np.log(q["oil"] / d)
    f["ban"] = ban_indicator(quarters, ban_variant, ban_form)
    for c, v in ban_by_exporter(quarters, ban_variant).items():
        f[c] = v.to_numpy()
    f["q"] = quarters.quarter
    f["year"] = quarters.year
    f["t"] = (quarters.year + (quarters.quarter - 1) / 4 - 2000) / 10
    for c in ("y", "lnurea", "lndap", "lnoil", "ban"):
        f[f"{c}_lag4"] = f[c].shift(4)
    f["y_lag1"] = f["y"].shift(1)
    roni, dmi = index_quarterly("roni"), index_quarterly("dmi")
    LR, LD = lag_matrix(roni, quarters, K, first_lag), lag_matrix(dmi, quarters, K, first_lag)
    LR4, LD4 = lag_matrix(roni, quarters, K, first_lag + 4), lag_matrix(dmi, quarters, K, first_lag + 4)
    ok = f[["y", "lnurea", "lnoil"]].notna().all(axis=1).to_numpy() & np.isfinite(LR).all(axis=1)
    return Data(f[ok], LR[ok], LD[ok], LR4[ok], LD4[ok], price, defl)


# ------------------------------------------------------------------ model
@dataclass(frozen=True)
class Spec:
    name: str = "main"
    K: int = 6
    first_lag: int = 1
    dmi: bool = False
    controls: tuple = CONTROLS
    form: str = "levels"          # 'levels' (Eq. 1), 'yoy' (4-quarter changes), 'ldv' (+ lagged price)
    post_year: int | None = None  # RONI effect allowed to shift from this year (test of the period)


def binomial_weights(theta: float, K: int) -> np.ndarray:
    j = np.arange(1, K + 1)
    return np.array([comb(K - 1, i - 1) for i in j], float) * theta ** (K - j) * (1 - theta) ** (j - 1)


def blended(lags: np.ndarray, theta: float) -> np.ndarray:
    return lags @ binomial_weights(theta, lags.shape[1])


def design(d: Data, tR: float, tD: float, spec: Spec) -> tuple[np.ndarray, pd.DataFrame]:
    """y and the regressors of Eq. (1) (or of its check forms) for given timing parameters."""
    f = d.frame
    X = pd.DataFrame(index=f.index)
    X["BR"] = blended(d.lagsR, tR)
    if spec.dmi:
        X["BD"] = blended(d.lagsD, tD)
    if spec.post_year is not None:
        X["BR_post"] = X["BR"] * (f["year"] >= spec.post_year)
    for c in spec.controls:
        X[c] = f[c]
    if spec.form == "yoy":
        # 4-quarter differences of everything; the seasonal effects and the trend become a constant
        D = pd.DataFrame(index=f.index)
        D["BR"] = X["BR"] - blended(d.lagsR4, tR)
        if spec.dmi:
            D["BD"] = X["BD"] - blended(d.lagsD4, tD)
        if spec.post_year is not None:
            D["BR_post"] = D["BR"] * (f["year"] >= spec.post_year)
        for c in spec.controls:
            D[c] = f[c] - f[f"{c}_lag4"]
        D["const"] = 1.0
        return (f["y"] - f["y_lag4"]).to_numpy(float), D
    for k in range(1, 5):
        X[f"s{k}"] = (f["q"] == k).astype(float)
    X["trend"] = f["t"]
    if spec.form == "ldv":
        X["y_lag1"] = f["y_lag1"]
    return f["y"].to_numpy(float), X


def _ols(y: np.ndarray, X: np.ndarray):
    ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
    b, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None)
    e = y[ok] - X[ok] @ b
    return b, e, ok


def newey_west(X: np.ndarray, e: np.ndarray, bandwidth: int | None = None) -> np.ndarray:
    """Bartlett-weighted Newey-West covariance; bandwidth floor(4 (T/100)^(2/9)) unless given."""
    S = X * e[:, None]
    T = len(e)
    L = bandwidth if bandwidth is not None else int(np.floor(4 * (T / 100) ** (2 / 9)))
    omega = S.T @ S
    for lag in range(1, L + 1):
        g = S[lag:].T @ S[:-lag]
        omega += (1 - lag / (L + 1)) * (g + g.T)
    h = np.linalg.pinv(X.T @ X)
    return h @ omega @ h


def p_value(z: float) -> float:
    """Two-sided p-value of a standard normal statistic."""
    return math.erfc(abs(z) / math.sqrt(2)) if np.isfinite(z) else float("nan")


def profile(d: Data, spec: Spec, grid=THETA_GRID) -> pd.DataFrame:
    rows = []
    for tR in grid:
        for tD in (grid if spec.dmi else grid[:1]):
            y, X = design(d, tR, tD, spec)
            _, e, _ = _ols(y, X.to_numpy(float))
            rows.append((tR, tD, float(e @ e)))
    return pd.DataFrame(rows, columns=["theta_R", "theta_D", "ssr"])


@dataclass
class Fit:
    spec: Spec
    theta_R: float
    theta_D: float
    params: pd.Series
    cov: pd.DataFrame
    resid: np.ndarray
    n: int
    r2: float
    sample: str
    profile: pd.DataFrame = field(repr=False)
    on_grid_edge: bool = False

    @property
    def se(self) -> pd.Series:
        return pd.Series(np.sqrt(np.clip(np.diag(self.cov), 0, None)), index=self.params.index)

    def lincom(self, w: dict) -> tuple[float, float]:
        g = pd.Series(0.0, index=self.params.index)
        for k, v in w.items():
            g[k] = v
        return float(g @ self.params), float(np.sqrt(max(float(g @ self.cov @ g), 0.0)))


def estimate(d: Data, spec: Spec, grid=THETA_GRID, bandwidth: int | None = None, se: bool = True) -> Fit:
    """Profile the timing (A6), then fit Eq. (1) at the best theta, with Newey-West errors."""
    prof = profile(d, spec, grid)
    best = prof.loc[prof["ssr"].idxmin()]
    tR, tD = float(best.theta_R), float(best.theta_D)
    y, X = design(d, tR, tD, spec)
    Xv = X.to_numpy(float)
    b, e, ok = _ols(y, Xv)
    V = newey_west(Xv[ok], e, bandwidth) if se else np.full((len(b), len(b)), np.nan)
    yy = y[ok]
    r2 = 1 - float(e @ e) / float((yy - yy.mean()) @ (yy - yy.mean()))
    used = d.frame.index[ok]
    edge = tR in (grid[0], grid[-1]) or (spec.dmi and tD in (grid[0], grid[-1]))
    return Fit(spec, tR, tD if spec.dmi else float("nan"), pd.Series(b, index=X.columns),
               pd.DataFrame(V, index=X.columns, columns=X.columns), e, int(ok.sum()), r2,
               f"{used.min()}-{used.max()}", prof, bool(edge))


def total_effect(fit: Fit) -> tuple[float, float]:
    """Effect on ln p of a sustained one-unit RONI anomaly: B^R (for the lagged-price form, the
    long-run effect B^R / (1 - rho), s.e. by the delta method)."""
    if fit.spec.form != "ldv":
        return fit.lincom({"BR": 1.0})
    b, V = fit.params, fit.cov
    rho, B = b["y_lag1"], b["BR"]
    g = pd.Series(0.0, index=b.index)
    g["BR"], g["y_lag1"] = 1 / (1 - rho), B / (1 - rho) ** 2
    return float(B / (1 - rho)), float(np.sqrt(max(float(g @ V @ g), 0.0)))


# ------------------------------------------------------------------ shocks
def paths() -> dict[str, pd.DataFrame]:
    """The three episodes replayed (quarterly RONI and DMI over their quarters with RONI >= 0.5) and a
    unit path (RONI +1 for four quarters from Q3, DMI 0)."""
    idx = pd.DataFrame({"roni": index_quarterly("roni"), "dmi": index_quarterly("dmi")})
    out = {name: idx.loc[pd.Period(a, "Q"):pd.Period(b, "Q")] for name, (a, b) in EPISODE_PATHS.items()}
    out[UNIT_PATH] = pd.DataFrame({"roni": 1.0, "dmi": 0.0},
                                  index=pd.period_range("2001Q3", periods=4, freq="Q"))
    return out


EL_NINO_THRESHOLD = 0.5      # quarters of a forecast path that get the ban in the ban scenario
CENTRAL_ZERO = True          # central shock S = 0: B^R not significant, sign set by the timing (Alper, Dec 2026)


def forecast_path(path_csv: Path | None = None, K: int = 6, first_lag: int = 1) -> tuple[str, pd.DataFrame]:
    """The C3S forecast path of Stage 1 (outputs/shared/path.csv, step 04) as a quarterly RONI path.

    Months: the observed monthly RONI of data/indices/roni/roni_nino34_monthly_ersst.csv wherever it
    exists (the scale Eq. 1 is fitted on), then the path's own months: the median of the C3S members
    (centred 3-month means) and the tail that decays to zero and stays there. Quarters are the means of
    their three months. The path starts in the first quarter of path.csv; the first_lag + K quarters before
    it are the observed RONI (lead_in), so the lags see the observed indices, as Stage 1 does. The upper
    estimate's ban goes in the path quarters with RONI >= EL_NINO_THRESHOLD (column ban)."""
    path_csv = path_csv or FORECAST_PATH
    p = pd.read_csv(path_csv, parse_dates=["date"])
    p = p[~p["lead_in"].astype(bool)] if "lead_in" in p else p
    pm = pd.Series(p["roni"].to_numpy(float), index=p["date"].dt.to_period("M"))
    obs = pd.read_csv(RONI_MONTHLY_FILE)
    om = pd.Series(pd.to_numeric(obs["rel_ssta"], errors="coerce").to_numpy(float),
                   index=_monthly_index(obs["month"])).mask(lambda s: s <= -9998).dropna()
    months = pd.period_range(pm.index.min(), pm.index.max(), freq="M")
    m = om.reindex(months).fillna(pm.reindex(months))
    q = m.groupby(m.index.asfreq("Q")).agg(["mean", "count"])
    q = q[q["count"] == 3]["mean"]
    lead_q = pd.period_range(q.index.min() - (first_lag + K), q.index.min() - 1, freq="Q")
    lead = index_quarterly("roni").reindex(lead_q)
    out = pd.DataFrame({"roni": pd.concat([lead, q]), "dmi": 0.0})
    out["lead_in"] = out.index < q.index.min()
    out["ban"] = ~out["lead_in"] & (out["roni"] >= EL_NINO_THRESHOLD)
    n_obs = int(om.reindex(months).notna().sum())
    name = f"C3S forecast ({p['date'].min():%b %Y}-{p['date'].max():%b %Y})"
    print(f"forecast path: {path_csv.name}, {len(q)} quarters {q.index.min()}-{q.index.max()}; "
          f"{n_obs} months observed RONI, {len(months) - n_obs} from the path")
    return name, out


def shock_path(fit: Fit, path: pd.DataFrame, upper_ban: bool = False, with_roni: bool = True) -> pd.DataFrame:
    """Eq. (2) for the quarters of the path and the K quarters after it (indices zero outside the
    path, controls neutral). upper_ban adds the export ban effect (indicator = 1) in the quarters of
    the path, or in those of its `ban` column when it has one. with_roni=False sets B^R (and B^D) to zero. Rows with `lead_in` True
    are observed quarters before the path: they enter the lags but are not reported.
    For the lagged-price form the deviation is carried forward through rho."""
    spec = fit.spec
    K, fl = spec.K, spec.first_lag
    lead = path["lead_in"].astype(bool) if "lead_in" in path else pd.Series(False, index=path.index)
    body = path[~lead]
    qs = pd.period_range(body.index.min(), body.index.max() + K, freq="Q")
    roni = path["roni"].reindex(pd.period_range(qs.min() - (fl + K), qs.max(), freq="Q")).fillna(0.0)
    dmi = path["dmi"].reindex(roni.index).fillna(0.0)
    LR = np.column_stack([roni.reindex(qs - j).to_numpy(float) for j in range(fl, fl + K)])
    LD = np.column_stack([dmi.reindex(qs - j).to_numpy(float) for j in range(fl, fl + K)])
    b = fit.params
    x = b["BR"] * blended(LR, fit.theta_R) if with_roni else np.zeros(len(qs))
    if spec.dmi and with_roni:
        x = x + b["BD"] * blended(LD, fit.theta_D)
    in_path = np.asarray(qs <= body.index.max())
    ban_q = (body["ban"].astype(float).reindex(qs).fillna(0.0).to_numpy(float) if "ban" in body
             else in_path.astype(float))
    if upper_ban and "ban" in b:
        x = x + b["ban"] * ban_q
    if spec.form == "ldv":
        dev = np.zeros(len(qs))
        for i in range(len(qs)):
            dev[i] = x[i] + (b["y_lag1"] * dev[i - 1] if i else 0.0)
        x = dev
    return pd.DataFrame({"scenario_q": [str(q) for q in qs], "step": np.arange(len(qs)),
                         "in_path": in_path, "roni_path": path["roni"].reindex(qs).fillna(0.0).to_numpy(),
                         "ban_quarter": ban_q > 0, "S": np.exp(x) - 1})


def all_shocks(fit: Fit, path_set: dict | None = None, central_zero: bool | None = None) -> pd.DataFrame:
    """For each path and quarter:
      S               central shock: 0 when central_zero (B^R = 0; CENTRAL_ZERO), else Eq. (2)
      S_ban           export ban stress scenario, (1 + S) exp(lambda_b b^S_q) - 1, i.e. exp(lambda_b b^S_q) - 1
                      when S = 0: only the ban coefficient enters
      S_roni_est      Eq. (2) with the estimated B^R (sensitivity)
      S_roni_est_ban  the ban scenario on top of S_roni_est (sensitivity)"""
    central_zero = CENTRAL_ZERO if central_zero is None else central_zero
    rows = []
    for name, p in (path_set or paths()).items():
        s = shock_path(fit, p)
        est, est_ban = s["S"].to_numpy(), shock_path(fit, p, upper_ban=True)["S"].to_numpy()
        if central_zero:
            s["S"] = shock_path(fit, p, with_roni=False)["S"].to_numpy()
            s["S_ban"] = shock_path(fit, p, upper_ban=True, with_roni=False)["S"].to_numpy()
        else:
            s["S_ban"] = est_ban
        s["S_roni_est"], s["S_roni_est_ban"] = est, est_ban
        s.insert(0, "path", name)
        rows.append(s)
    return pd.concat(rows, ignore_index=True)


def block_bootstrap(d: Data, spec: Spec, reps: int, block_years: int, seed: int = 1,
                    grid=THETA_GRID, path_set: dict | None = None) -> pd.DataFrame:
    """Moving-block bootstrap over calendar years (whole years; blocks of `block_years` consecutive
    years drawn with replacement), re-estimating the timing in each replication. Returns the shocks
    of every draw. block_years = 1 is the whole-year bootstrap of scripts/shocks_direct.py."""
    rng = np.random.default_rng(seed)
    path_set = path_set or paths()
    years = np.sort(d.frame["year"].unique())
    starts = np.arange(len(years) - block_years + 1)
    nb = int(np.ceil(len(years) / block_years))
    yr = d.frame["year"].to_numpy()
    rows_of = {y: np.flatnonzero(yr == y) for y in years}
    out = []
    for r in range(reps):
        pick = (rng.choice(starts, nb)[:, None] + np.arange(block_years)).ravel()[:len(years)]
        idx = np.concatenate([rows_of[years[i]] for i in pick])
        f = estimate(d.take(idx), spec, grid, se=False)
        s = all_shocks(f, path_set)
        s["rep"], s["theta_R"], s["B_R"] = r, f.theta_R, f.params["BR"]
        s["B_ban"] = f.params.get("ban", np.nan)
        out.append(s)
    return pd.concat(out, ignore_index=True)
