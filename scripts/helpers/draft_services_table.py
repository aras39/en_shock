#!/usr/bin/env python3
"""Draft of Table 2a of the labour note: the outdoor share of each services group, from the occupation mix of
each group and stated assumptions on which occupations work outdoors.

    outdoor share of a group = sum over occupations of (share of the occupation in the group)
                               x (assumed share of that occupation working outdoors)

The occupation groups are too broad to identify outdoor jobs directly (the note says so), so the numbers in
OUTDOOR below are ASSUMPTIONS to be reviewed, not data. Edit them here and re-run, or edit the CSV directly.

Occupation mix. The industry x occupation cross-tabulation of the PSA Statistical Yearbook stops at 2021 (PSY 2022
Table 11.8, 2017-2021). For a later year (labour.occupation_year in config.yaml, 2023 by default) the 2021 table is
raked (iterative proportional fitting) to that year's national employment by industry (PSY 2025 Table 11.8, region x
industry) and by occupation (PSY 2025 Table 11.9, region x occupation): the occupation mix of each industry stays as
close to 2021 as the new totals allow. A year of the cross-tabulation (2017-2021) is used as published.

Air conditioning. Information and communication, and finance and insurance, are air-conditioned (the note's central
case). In administrative and support services (PSIC N), where call centres and other business support activities
are classified, the air-conditioned share of indoor workers comes from industry employment in 2021 (ITBPM_2021
below), with the group's indoor employment of the same year:

    air-conditioned share = min(1, industry employment 2021 / (employment of the group 2021 x (1 - outdoor share 2021)))

and the same share is used for later years (the industry is assumed to have kept its weight among the group's
indoor workers). The contact centre and business process management (CC-BPM) workforce gives the central case,
contact centres alone the low case and the whole IT-BPM industry the high case. All three are counted as if wholly
in PSIC N and on site; the high case is an upper bound, since part of IT-BPM (software, animation) is in
information and communication.

  python scripts/helpers/draft_services_table.py                       # occupation_year of config.yaml -> services_table
  python scripts/helpers/draft_services_table.py --year 2021 --out services_assumptions_2021.csv   # the 2021 sensitivity
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from stage1 import config as C  # noqa: E402
from stage1 import labour as L  # noqa: E402

# assumed share working outdoors, by occupation: default, then what differs in a group
DEFAULT = dict(managers=0.0, professionals=0.0, technicians=0.0, clerical=0.0, service_sales=0.10,
               skilled_agricultural=1.0, craft=0.50, operators=0.50, elementary=0.25, armed_forces=0.50)
OUTDOOR = {
    "trade": dict(service_sales=0.25, elementary=0.50),          # street and market vendors; hawkers, porters
    "transport": dict(operators=1.00, elementary=0.75),          # drivers of jeepneys, tricycles, motorcycles; porters
    "accommodation": dict(service_sales=0.10),                   # street food vendors
    "admin_support": dict(service_sales=0.50),                   # security guards
    "public_admin": dict(service_sales=0.50, elementary=0.50),   # police, traffic and barangay staff; street sweepers
    "other_services": dict(craft=0.25),
}
INTENSITY = dict(trade="moderate", transport="moderate", accommodation="moderate", information="light", finance="light",
                 real_estate="light", professional="light", admin_support="moderate", public_admin="light",
                 education="light", health="moderate", arts="moderate", other_services="moderate", households="moderate",
                 extraterritorial="light")
AIRCON = dict(information=1.0, finance=1.0)                      # the note's central case for these two groups
RANGE = dict(trade=(0.5, 1.5), transport=(0.5, 1.5))             # low and high outdoor share, as multiples of central
AIRCON_RANGE = dict(trade=(0.0, 0.5))                            # low and high air-conditioned share (assumed): shops
                                                                 # in malls are air-conditioned, market stalls are not
# Industry employment in 2021, thousand full-time employees (sources in the note, Table 2a); the air-conditioned
# share is computed in 2021 and kept for later years (docstring):
ITBPM_2021 = dict(
    contact_centres=800,    # CCAP: contact centres alone, "the present 800,000 jobs" (Manila Bulletin, 28 Sept 2021)
    cc_bpm=1100,            # CCAP (now CXAP): contact centres and BPM, members' employment in 2021 (BusinessWorld, Oct 2022)
    it_bpm=1440,            # IBPAP: the whole IT-BPM industry at the end of 2021 (IBPAP statement, 8 June 2022)
)
AIRCON_SOURCED = dict(admin_support=("cc_bpm", "contact_centres", "it_bpm"))   # central, low, high
LABEL = dict(trade="Wholesale and retail trade", transport="Transportation and storage",
             accommodation="Accommodation and food service", information="Information and communication",
             finance="Financial and insurance activities", real_estate="Real estate activities",
             professional="Professional, scientific and technical activities",
             admin_support="Administrative and support service activities",
             public_admin="Public administration and defence", education="Education",
             health="Human health and social work", arts="Arts, entertainment and recreation",
             other_services="Other service activities", households="Activities of households as employers",
             extraterritorial="Extraterritorial organizations")


def outdoor_shares(occ: pd.DataFrame) -> tuple[dict, dict]:
    """Outdoor share of each services group, and the share of each occupation in the group."""
    o, share = {}, {}
    for k in L.SERVICE_KEYS:
        p = {**DEFAULT, **OUTDOOR.get(k, {})}
        tot = occ.loc[k, L.OCCUPATIONS].sum()
        share[k] = occ.loc[k, L.OCCUPATIONS] / tot if tot > 0 else occ.loc[k, L.OCCUPATIONS] * 0
        o[k] = float(sum(share[k][c] * p[c] for c in L.OCCUPATIONS))
    return o, share


def main(argv=None):
    cfg = C.load()
    lc = cfg["labour"]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--year", default=lc.get("occupation_year", "latest"),
                    help="year of the occupation mix (default: labour.occupation_year of config.yaml)")
    ap.add_argument("--out", default=lc["services_table"], help="file name in data/labour (default: labour.services_table)")
    a = ap.parse_args(argv)
    ld = C.path(cfg, "labour_dir")
    cross = ld / lc["occupation_table"]
    occ, year, src = L.occupations_for_year(cross, a.year, ld / lc["regional_employment_table"],
                                            ld / lc["occupation_totals_table"] if lc.get("occupation_totals_table") else None)
    o, share = outdoor_shares(occ)
    occ21, _ = L.read_occupations(cross, 2021)                       # the year of ITBPM_2021
    o21, _ = outdoor_shares(occ21)
    rows = []
    for k in L.SERVICE_KEYS:
        p = {**DEFAULT, **OUTDOOR.get(k, {})}
        lo, hi = RANGE.get(k, (1.0, 1.0))
        main_occ = share[k].sort_values(ascending=False).head(3)
        basis = "; ".join(f"{c} {100 * x:.0f}% (outdoors {100 * p[c]:.0f}%)" for c, x in main_occ.items())
        basis = f"ASSUMPTION from {src}: {basis}" if occ.loc[k, "all"] > 0 else "ASSUMPTION; no employment recorded"
        ac = AIRCON.get(k, 0.0)
        a_lo, a_hi = AIRCON_RANGE.get(k, (ac, ac))
        if k in AIRCON_SOURCED:
            indoor = float(occ21.loc[k, "all"]) * (1 - o21[k])            # thousand indoor workers of the group, 2021
            ac, a_lo, a_hi = (min(1.0, ITBPM_2021[x] / indoor) for x in AIRCON_SOURCED[k])
            c, l_, h = AIRCON_SOURCED[k]
            basis += (f"; AIR CONDITIONING from industry employment (2021): {c} {ITBPM_2021[c]:,} thousand / "
                      f"{indoor:,.0f} thousand indoor workers of the group in 2021 (low: {l_} {ITBPM_2021[l_]:,}; "
                      f"high: {h} {ITBPM_2021[h]:,}, capped at 1)" + ("" if year == 2021 else f", the same share in {year}"))
        rows.append(dict(group=k, psic_major_group=LABEL[k], employment_thousand=round(float(occ.loc[k, "all"]), 1),
                         outdoor_share=round(o[k], 3), outdoor_share_low=round(o[k] * lo, 3),
                         outdoor_share_high=round(min(1.0, o[k] * hi), 3),
                         aircon_share=round(ac, 3), aircon_share_low=round(a_lo, 3), aircon_share_high=round(a_hi, 3),
                         intensity=INTENSITY[k], basis=basis))
    out = ld / a.out
    head = (f"# Table 2a of the labour note, occupation mix of {year} ({src}). DRAFT ASSUMPTIONS, to be reviewed:\n"
            "# outdoor_share is the share of the group's workers who work outdoors (in the sun); aircon_share is the share\n"
            "# of its INDOOR workers in air-conditioned workplaces (no heat loss); intensity is the Hothaps curve (heavy,\n"
            "# moderate, light). outdoor_share_low/high and aircon_share_low/high are used in the sensitivity cases. Made by\n"
            "# scripts/helpers/draft_services_table.py; the pipeline reads only this file, so edit it freely.\n")
    out.write_text(head + pd.DataFrame(rows).to_csv(index=False))
    print(pd.DataFrame(rows).drop(columns="basis").to_string(index=False))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
