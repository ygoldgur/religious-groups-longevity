#!/usr/bin/env python3
"""Descriptive statistics on groups.csv.

Prints:
  - Status distribution (Extant vs Extinct)
  - Longevity-year summary stats + bucketed counts
  - Spearman correlation of every feature with Longevity_Years
    (both linear and log-transformed)
  - Mean feature value for Extinct vs Extant subsets
  - Mean derived metrics per longevity bucket
  - Top/bottom rows by each derived metric (sanity check)

Pure stdlib — no numpy required. For the modelling pipeline (ridge, LASSO,
interactions, Cox PH), see phase1.py and cox_ph.py.
"""

from __future__ import annotations

import csv
import math
import statistics
from collections import Counter
from pathlib import Path

SRC = Path(__file__).parent / "groups.csv"

FEATURES = [
    "Econ", "Land", "Auth", "Lead", "Pop", "R/M", "Ext",
    "S1", "S2", "S3", "RF", "S5", "S6", "S7",
    "D", "P", "H", "Ret", "Elas", "BD",
    "SC", "CC", "SM", "RA", "EN",
    "PS", "AC", "PT",
    "EnD", "Disp", "Lang", "Endow",
]
DERIVED = ["Rupture_Score", "Persistence_Index", "Actual_Growth"]


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx2 = sum((x - mx) ** 2 for x in xs)
    dy2 = sum((y - my) ** 2 for y in ys)
    den = math.sqrt(dx2 * dy2)
    return num / den if den else float("nan")


def spearman(xs: list[float], ys: list[float]) -> float:
    """Spearman = Pearson on ranks. Use average ranks for ties."""
    def ranks(vs: list[float]) -> list[float]:
        order = sorted(range(len(vs)), key=lambda i: vs[i])
        r = [0.0] * len(vs)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and vs[order[j + 1]] == vs[order[i]]:
                j += 1
            avg_rank = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg_rank
            i = j + 1
        return r
    return pearson(ranks(xs), ranks(ys))


def main() -> None:
    with SRC.open() as f:
        rows = list(csv.DictReader(f))

    print(f"== Dataset: {len(rows)} rows ==\n")

    # --- 1. Composition checks ---
    statuses = Counter(r["Status"] for r in rows)
    print("Status distribution:")
    for k, v in statuses.most_common():
        print(f"  {k:8s}: {v:3d} ({v/len(rows)*100:.1f}%)")

    years = [int(r["Longevity_Years"]) for r in rows]
    print(f"\nLongevity_Years: min={min(years)}, median={statistics.median(years):.0f}, "
          f"mean={statistics.mean(years):.0f}, max={max(years)}")

    bins = [(50, 100), (100, 300), (300, 1000), (1000, 2000), (2000, 100000)]
    print("\nLongevity buckets:")
    for lo, hi in bins:
        c = sum(1 for y in years if lo <= y < hi)
        label = f"{lo}-{hi}" if hi < 100000 else f"{lo}+"
        print(f"  {label:12s}: {c:3d}")

    # --- 2. Spearman correlations (robust to non-linear monotone relations) ---
    log_years = [math.log(y) for y in years]

    print("\n\n== Spearman correlation with Longevity_Years ==")
    print("(also shown vs log Longevity_Years for non-linearity)\n")

    def col(name: str) -> list[float]:
        return [float(r[name]) for r in rows]

    print(f"{'Feature':22s}  {'rho(Y)':>8s}  {'rho(log Y)':>11s}")
    print("-" * 46)
    results = []
    for f in FEATURES + DERIVED:
        rho_lin = spearman(col(f), [float(y) for y in years])
        rho_log = spearman(col(f), log_years)
        results.append((f, rho_lin, rho_log))
        print(f"{f:22s}  {rho_lin:+8.3f}  {rho_log:+11.3f}")

    print("\nTop positive correlates (by |rho_log|):")
    sorted_results = sorted(results, key=lambda t: -abs(t[2]))
    for f, _, r in sorted_results[:8]:
        print(f"  {f:22s}  {r:+.3f}")

    # --- 3. Status-conditional means: extinct vs extant ---
    print("\n\n== Mean feature values: Extinct vs Extant ==\n")
    extinct = [r for r in rows if r["Status"] == "Extinct"]
    extant = [r for r in rows if r["Status"] == "Extant"]

    print(f"{'Feature':22s}  {'Extinct':>8s}  {'Extant':>8s}  {'Δ':>6s}")
    print("-" * 50)
    for f in FEATURES + DERIVED:
        me = statistics.mean(float(r[f]) for r in extinct)
        ma = statistics.mean(float(r[f]) for r in extant)
        diff = ma - me
        marker = " *" if abs(diff) > 1 else ""
        print(f"{f:22s}  {me:8.2f}  {ma:8.2f}  {diff:+6.2f}{marker}")

    # --- 4. Mean of derived metrics by longevity bucket ---
    print("\n\n== Derived metrics by Longevity bucket ==\n")
    print(f"{'Bucket':12s}  {'n':>3s}  {'Rupture':>8s}  {'Persistence':>12s}  {'Actual_Growth':>14s}")
    print("-" * 60)
    for lo, hi in bins:
        bucket_rows = [r for r in rows if lo <= int(r["Longevity_Years"]) < hi]
        if not bucket_rows:
            continue
        label = f"{lo}-{hi}" if hi < 100000 else f"{lo}+"
        rupture = statistics.mean(float(r["Rupture_Score"]) for r in bucket_rows)
        persist = statistics.mean(float(r["Persistence_Index"]) for r in bucket_rows)
        growth = statistics.mean(float(r["Actual_Growth"]) for r in bucket_rows)
        print(f"{label:12s}  {len(bucket_rows):>3d}  {rupture:8.2f}  {persist:12.2f}  {growth:14.2f}")

    # --- 5. Top rows by each derived metric (sanity check) ---
    print("\n\n== Sanity check: top/bottom rows by derived metrics ==\n")
    for metric in DERIVED:
        ranked = sorted(rows, key=lambda r: -float(r[metric]))
        print(f"Top 5 {metric}:")
        for r in ranked[:5]:
            print(f"  {r['Group']:42s} {metric}={float(r[metric]):.2f}  "
                  f"(years={r['Longevity_Years']}, status={r['Status']})")
        print(f"Bottom 5 {metric}:")
        for r in ranked[-5:]:
            print(f"  {r['Group']:42s} {metric}={float(r[metric]):.2f}  "
                  f"(years={r['Longevity_Years']}, status={r['Status']})")
        print()


if __name__ == "__main__":
    main()
