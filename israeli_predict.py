#!/usr/bin/env python3
"""
Apply the trained Cox PH model to 8 modern Israeli Jewish sub-denominations.

For each target group, reports:
  1. Risk score (eta = X . beta) and rank against the 188 historical groups
  2. Top hazard-contributing features (per-feature eta_j = beta_j * x_std_j),
     interpreted as the group's specific weaknesses and strengths
  3. k-Nearest Neighbors from the historical dataset (Euclidean in standardized
     feature space) — analogues, useful when raw ranking is too compressed
  4. A side-by-side comparative table at the end

The model is trained on the 188 historical rows in groups.csv and applied to
the 8 Israeli targets defined in ISRAELI_GROUPS below.

Scenarios
---------
The default run uses all 32 features.

Set the environment variable SKIP_DISP=1 to run the counterfactual
"State of Israel is eternal": the Disp (geographic dispersion) feature is
neutralized so dispersion gives no survival bonus. Useful for separating
"survives if Israel collapses" from "dominates a stable Israel long-term".

    python3 israeli_predict.py            # baseline
    SKIP_DISP=1 python3 israeli_predict.py  # eternal-Israel scenario

NOTE on longevity values: each Israeli group is given a "modern Israeli form"
age in years; deeper religious lineages are noted in each row's comment.
Changing these numbers does NOT change the risk score (Cox is invariant to it
because all 8 are extant / right-censored); it only affects which historical
neighbors get listed.
"""

from __future__ import annotations

import csv
import math
import os
from pathlib import Path

import numpy as np

from cox_ph import (
    FEATURES, cox_fit, standardize, concordance_index,
)

SRC = Path(__file__).parent / "groups.csv"


# Tuple layout matches FEATURES order: 32 numbers.
#   Econ, Land, Auth, Lead, Pop, R/M, Ext,
#   S1, S2, S3, RF, S5, S6, S7,
#   D, P, H, Ret, Elas, BD,
#   SC, CC, SM, RA, EN, PS, AC, PT,
#   EnD, Disp, Lang, Endow
ISRAELI_GROUPS: list[tuple[str, int, tuple[int, ...], str]] = [
    # (name, years_existed_as_modern_form, features, short note)
    ("Masorati (Traditionalist)", 75, (
        5, 6, 4, 3, 8, 5, 3,              # Econ Land Auth Lead Pop R/M Ext
        6, 4, 3, 5, 6, 4, 2,              # S1 S2 S3 RF S5 S6 S7
        3, 8, 2, 6, 9, 3,                 # D P H Ret Elas BD
        3,10, 2, 4,10, 8, 6, 2,           # SC CC SM RA EN PS AC PT
        6, 4, 4, 5,                       # EnD Disp Lang Endow
    ), "de-facto hegemony; non-ideological; selective observance; Mizrahi flavor"),

    ("Classic Religious Zionist", 120, (
        6,10, 7, 6, 6, 4, 5,
        8, 7, 6, 8, 9, 7, 7,
        4, 9, 3, 7, 5, 7,
        7,10, 5, 6, 7, 4,10, 4,
        9, 4, 7, 7,
    ), "Rav Kook mysticism + state as religious project; high IDF officer share"),

    ("Rationalist Religious Zionist", 85, (
        7, 8, 6, 4, 4, 8, 3,
        6, 6, 4, 7, 5, 5, 5,
        4, 6, 2, 5, 6, 5,
        5,10, 3, 4, 9, 1, 7, 4,
        7, 4, 6, 6,
    ), "Soloveitchik-style; academic; less mystical; lower retention than Classic RZ"),

    ("Shas (Sephardic Haredi)", 42, (
        3, 5, 9, 8, 4, 4, 5,              # Ext 4 -> 5
        9, 8, 7, 9,10, 8, 8,
        4, 8, 5, 8, 4, 7,                 # H 3 -> 5 (draft + budget pressure)
        8, 9, 7, 7, 4, 3, 3, 4,
        9, 3, 7, 5,                       # Endow 7 -> 5 (party machine real, state-dep partial)
    ), "Rav Ovadia legacy; Mizrahi populist; state-funded education network"),

    ("Haredi Lithuanian (Litvish)", 220, (
        3, 4,10, 7, 4, 9, 8,              # Ext 6 -> 8 (post-Oct 7 conscription crisis)
       10, 9, 9,10, 8,10, 9,
        3, 9, 7, 9, 2, 9,                 # H 4 -> 7 (existential draft + budget pressure)
       10,10, 8, 4, 2, 3, 1, 5,
       10, 4,10, 3,                       # Endow 6 -> 3 (transfer-dependent, not autonomous)
    ), "Volozhin/Brisker continuity; full-time learning; refuses IDF"),

    ("Haredi Hasidic", 286, (
        3, 4,10,10, 4, 3, 8,              # Ext 6 -> 8
       10, 8, 8,10, 7,10,10,
        3, 9, 7, 9, 1,10,                 # H 5 -> 7
       10, 8,10, 8, 1, 3, 1, 4,
       10, 5,10, 3,                       # Endow 6 -> 3
    ), "Rebbe-court model; Yiddish daily; maximum hermetic + visible"),

    ("Chabad", 250, (
        5, 5, 9,10, 2, 4, 3,
        9, 7, 7,10, 6, 8, 8,
        4,10, 4, 9, 8, 7,
        8, 8, 8, 8, 4, 2, 2, 5,
       10, 9, 8, 8,
    ), "Hasidic but global outreach; ~3000 centers; messianic strain"),

    ("Hardal (RZ Extremist)", 45, (
        5,10,10, 8, 2, 3, 7,
        9, 7, 9,10, 7, 8, 8,
        3, 9, 5, 8, 3, 9,
        9,10, 6, 8, 3, 1,10, 6,
       10, 2, 6, 5,
    ), "Tau-style synthesis: Haredi closure + RZ messianism; settler-armed"),
]


def main() -> None:
    skip_disp = os.environ.get("SKIP_DISP", "0") == "1"

    # ---- Load historical data ----
    with SRC.open() as f:
        rows = list(csv.DictReader(f))
    X_hist = np.array([[float(r[c]) for c in FEATURES] for r in rows], dtype=float)
    time_hist = np.array([float(r["Longevity_Years"]) for r in rows])
    event_hist = np.array([1.0 if r["Status"] == "Extinct" else 0.0 for r in rows])
    names_hist = [r["Group"] for r in rows]
    n_hist = len(rows)

    # ---- Prepare Israeli rows ----
    iz_names = [g[0] for g in ISRAELI_GROUPS]
    X_iz = np.array([g[2] for g in ISRAELI_GROUPS], dtype=float)
    assert X_iz.shape[1] == len(FEATURES), \
        f"feature count mismatch: {X_iz.shape[1]} vs {len(FEATURES)}"

    # ---- Scenario: Israel is eternal -> neutralize Disp -----------------------
    # Setting Disp to a constant across all rows (both historical and Israeli)
    # forces Cox to learn beta_Disp = 0, since the feature has zero variance.
    # The rest of the reporting code below works unchanged.
    scenario_tag = ""
    if skip_disp:
        disp_idx = FEATURES.index("Disp")
        X_hist[:, disp_idx] = 5.0   # constant; arbitrary mid-scale value
        X_iz[:, disp_idx] = 5.0
        scenario_tag = " [SCENARIO: Israel is eternal -- Disp neutralized]"

    # Standardize on historical data; reuse mu/sig to standardize Israeli rows
    X_std_hist, mu, sig = standardize(X_hist)
    X_iz_std = (X_iz - mu) / sig

    # ---- Train Cox PH on historical only ----
    beta = cox_fit(X_std_hist, time_hist, event_hist, lam=30.0)
    risk_hist = X_std_hist @ beta
    risk_iz = X_iz_std @ beta
    c_in = concordance_index(risk_hist, time_hist, event_hist)
    print(f"Model: Cox PH @ lam=30, in-sample c-index = {c_in:.3f}{scenario_tag}\n")

    # ---- Headline: risk ranking of the 8 Israeli groups ----
    print("=" * 78)
    print("HEADLINE: risk ranking of the 8 Israeli groups (1 = safest, 8 = riskiest)")
    print("=" * 78)
    iz_order = np.argsort(risk_iz)
    print(f"\n  {'#':>2}  {'Group':38s}  {'risk':>7s}  {'pct-in-history':>15s}")
    for k, ix in enumerate(iz_order):
        r = risk_iz[ix]
        pct = float((risk_hist < r).sum()) / n_hist * 100
        print(f"  {k+1:>2}  {iz_names[ix]:38s}  {r:+.3f}  "
              f"better than {pct:5.1f}% of history")

    # ---- Per-group detailed report ----
    for ix in iz_order:
        name = iz_names[ix]
        years = ISRAELI_GROUPS[ix][1]
        note = ISRAELI_GROUPS[ix][3]
        r = float(risk_iz[ix])
        pct_history = float((risk_hist < r).sum()) / n_hist * 100

        print("\n" + "=" * 78)
        print(f"  {name}  (currently age {years}y)")
        print(f"  {note}")
        print("=" * 78)

        # Per-feature contributions to risk (eta_j = beta_j * x_std_j)
        contrib = X_iz_std[ix] * beta
        pairs = list(zip(FEATURES, contrib))
        pairs.sort(key=lambda p: -p[1])  # descending: biggest hazard increase first

        print(f"\n  Risk score: {r:+.3f}")
        print(f"  Better than {pct_history:.1f}% of the 188 historical groups.")

        print("\n  Top features INCREASING hazard (this group's specific weaknesses):")
        for f, v in pairs[:5]:
            if v <= 0:
                break
            print(f"    {f:8s}  contributes  {v:+.3f}")

        print("\n  Top features DECREASING hazard (this group's specific strengths):")
        for f, v in sorted(pairs, key=lambda p: p[1])[:5]:
            if v >= 0:
                break
            print(f"    {f:8s}  contributes  {v:+.3f}")

        # k-NN in standardized historical space
        diffs = X_std_hist - X_iz_std[ix]
        d2 = (diffs * diffs).sum(axis=1)
        nn = np.argsort(d2)[:6]
        print("\n  Nearest historical analogues (Euclidean in feature space):")
        print(f"    {'dist':>5s}  {'group':40s}  {'status':>8s}  {'years':>6s}  {'risk':>7s}")
        for j in nn:
            st = "Extinct" if event_hist[j] == 1 else "Extant"
            print(f"    {math.sqrt(d2[j]):5.2f}  {names_hist[j]:40s}  "
                  f"{st:>8s}  {int(time_hist[j]):>6d}  {risk_hist[j]:+.3f}")

    # ---- Comparative table (most useful single output) ----
    print("\n" + "=" * 78)
    print("COMPARATIVE TABLE — all 8 groups side by side")
    print("=" * 78)
    print(f"\n  {'Group':38s}  {'risk':>7s}  {'rank/8':>7s}  {'percentile of history':>22s}")
    for k, ix in enumerate(iz_order):
        r = risk_iz[ix]
        pct = float((risk_hist < r).sum()) / n_hist * 100
        print(f"  {iz_names[ix]:38s}  {r:+.3f}  {k+1}/8     {pct:5.1f}%")

    print(f"\n  Interpretation:")
    print(f"    risk < -0.5  : very low hazard (safer than ~80% of history)")
    print(f"    risk -0.5..0 : low hazard")
    print(f"    risk  0..0.5 : moderate hazard")
    print(f"    risk > +0.5  : elevated hazard (riskier than ~70% of history)")


if __name__ == "__main__":
    main()
