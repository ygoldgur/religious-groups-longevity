#!/usr/bin/env python3
"""
Cox Proportional-Hazards survival model on groups.csv.

This is the production model. It treats each row as a survival observation:
    time   = Longevity_Years
    event  = 1 if Status == "Extinct" else 0
             (extant groups are right-censored at their current age)

The model fits hazard ratios per feature: positive coefficient -> higher
hazard -> shorter survival; negative -> lower hazard -> longer survival.

Fitted via Newton-Raphson on the L2-penalized partial log-likelihood. Uses
the Breslow approximation for ties (rare in our data).

Pure numpy + stdlib — no scipy, no sklearn, no lifelines.

When run as a script, reports:
  * 5-fold cross-validated c-index across a lambda grid
  * Final fit at the best lambda: in-sample c-index and coefficients (log
    hazard ratios) for every feature, sorted by magnitude
  * Risk-rank of every "Jewish" group within the full 188-row dataset
  * Predicted median survival time for each extant Jewish group, using the
    Breslow estimator of the baseline hazard
"""

from __future__ import annotations

import csv
import math
import random
from pathlib import Path

import numpy as np

SRC = Path(__file__).parent / "groups.csv"

FEATURES_OLD = [
    "Econ", "Land", "Auth", "Lead", "Pop", "R/M", "Ext",
    "S1", "S2", "S3", "RF", "S5", "S6", "S7",
    "D", "P", "H", "Ret", "Elas", "BD",
]
FEATURES_NEW = ["SC", "CC", "SM", "RA", "EN", "PS", "AC", "PT"]
FEATURES_R2 = ["EnD", "Disp", "Lang", "Endow"]
FEATURES = FEATURES_OLD + FEATURES_NEW + FEATURES_R2   # 32 features


# --------------------------------------------------------------------------
# Cox partial likelihood + Newton-Raphson
# --------------------------------------------------------------------------
def cox_neg_log_partial_likelihood(
    beta: np.ndarray, X: np.ndarray, time: np.ndarray, event: np.ndarray, lam: float
) -> float:
    """L2-penalized negative log partial likelihood (Breslow for ties)."""
    eta = X @ beta
    # Sort by descending time so cumulative sum of exp(eta) over rows >= i gives risk set
    order = np.argsort(-time, kind="mergesort")
    eta_s = eta[order]
    event_s = event[order]
    # Risk set at time t_i is all j with t_j >= t_i; sorted desc means prefix
    log_cum = np.logaddexp.accumulate(eta_s)
    # For Breslow with ties at the same time we'd correct, but for our data the
    # times are almost all unique so this is fine.
    nll = -float(((eta_s - log_cum) * event_s).sum())
    return nll + 0.5 * lam * float(beta @ beta)


def cox_gradient_hessian(
    beta: np.ndarray, X: np.ndarray, time: np.ndarray, event: np.ndarray, lam: float
) -> tuple[np.ndarray, np.ndarray]:
    """Gradient and Hessian of the negative L2-penalized partial log-likelihood."""
    n, p = X.shape
    eta = X @ beta
    order = np.argsort(-time, kind="mergesort")
    X_s = X[order]
    eta_s = eta[order]
    event_s = event[order]

    # Stable risk-set computation: at each i, risk set = rows 0..i in sorted-by-desc-time view.
    # We need:  sumE_i      = sum_{j<=i} exp(eta_s[j])
    #           sumXE_i     = sum_{j<=i} X_s[j] * exp(eta_s[j])           (vector)
    #           sumXXE_i    = sum_{j<=i} X_s[j] outer X_s[j] * exp(eta_s[j])  (matrix)
    e_s = np.exp(eta_s - eta_s.max())          # rescale for stability
    log_scale = float(eta_s.max())
    sumE = np.cumsum(e_s)
    XE_s = X_s * e_s[:, None]
    sumXE = np.cumsum(XE_s, axis=0)

    # For Hessian: sum_j x_j x_j^T e_j. Compute outer products cumulatively but
    # do it in a single matrix accumulation to keep it O(n*p^2) once.
    sumXXE = np.zeros((n, p, p))
    cur = np.zeros((p, p))
    for i in range(n):
        cur = cur + np.outer(X_s[i], X_s[i]) * e_s[i]
        sumXXE[i] = cur

    # Score: sum over events of (x_i - mean_x_in_risk_set)
    grad = np.zeros(p)
    H = np.zeros((p, p))
    for i in range(n):
        if event_s[i] == 0:
            continue
        m = sumXE[i] / sumE[i]                     # mean of x in risk set
        grad += -(X_s[i] - m)                      # negative gradient of neg-LL contribution
        V = sumXXE[i] / sumE[i] - np.outer(m, m)   # variance of x in risk set
        H += V

    grad += lam * beta
    H += lam * np.eye(p)
    return grad, H


def cox_fit(
    X: np.ndarray, time: np.ndarray, event: np.ndarray,
    lam: float = 1.0, max_iter: int = 50, tol: float = 1e-6,
) -> np.ndarray:
    """Newton-Raphson fit of L2-penalized Cox model. Assumes X is standardized."""
    p = X.shape[1]
    beta = np.zeros(p)
    prev_nll = cox_neg_log_partial_likelihood(beta, X, time, event, lam)
    for it in range(max_iter):
        grad, H = cox_gradient_hessian(beta, X, time, event, lam)
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(H, grad, rcond=None)[0]

        # Backtracking line search
        alpha = 1.0
        for _ in range(20):
            new_beta = beta - alpha * step
            new_nll = cox_neg_log_partial_likelihood(new_beta, X, time, event, lam)
            if new_nll < prev_nll - 1e-12:
                break
            alpha *= 0.5
        else:
            break

        delta = float(np.max(np.abs(new_beta - beta)))
        beta = new_beta
        prev_nll = new_nll
        if delta < tol:
            break
    return beta


# --------------------------------------------------------------------------
# Concordance (Harrell's c-index)
# --------------------------------------------------------------------------
def concordance_index(
    risk: np.ndarray, time: np.ndarray, event: np.ndarray
) -> float:
    """Harrell's c-index. Risk should rank in same order as hazard
    (higher risk -> shorter survival)."""
    n = len(time)
    num = 0.0
    den = 0.0
    for i in range(n):
        if event[i] == 0:
            continue
        for j in range(n):
            if i == j:
                continue
            if time[j] < time[i]:
                continue
            if time[j] == time[i] and event[j] == 1:
                continue
            # Comparable pair: i died, j survived longer
            if risk[i] > risk[j]:
                num += 1.0
            elif risk[i] == risk[j]:
                num += 0.5
            den += 1.0
    return num / den if den else float("nan")


# --------------------------------------------------------------------------
# Baseline hazard (Breslow)
# --------------------------------------------------------------------------
def breslow_baseline_hazard(
    beta: np.ndarray, X: np.ndarray, time: np.ndarray, event: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return (event_times, cumulative_baseline_hazard). Standard Breslow estimator."""
    eta = X @ beta
    order = np.argsort(time)
    t_s = time[order]
    e_s = event[order]
    eta_s = eta[order]
    exp_eta = np.exp(eta_s)
    n = len(t_s)
    # At each event time, baseline hazard increment = 1 / sum(exp_eta over risk set)
    event_times = []
    h0 = []
    cum = 0.0
    for i in range(n):
        if e_s[i] == 1:
            risk_sum = float(exp_eta[i:].sum())
            if risk_sum > 0:
                cum += 1.0 / risk_sum
            event_times.append(t_s[i])
            h0.append(cum)
    return np.array(event_times), np.array(h0)


def standardize(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mu = X.mean(axis=0)
    sigma = X.std(axis=0, ddof=0)
    sigma = np.where(sigma == 0, 1.0, sigma)
    return (X - mu) / sigma, mu, sigma


def kfold_cindex(X: np.ndarray, time: np.ndarray, event: np.ndarray,
                 lam: float = 1.0, k: int = 5, seed: int = 42) -> float:
    rng = random.Random(seed)
    idx = list(range(len(time)))
    rng.shuffle(idx)
    folds = [idx[i::k] for i in range(k)]
    all_risk = np.zeros_like(time, dtype=float)
    for fold in folds:
        train = np.array([i for i in idx if i not in set(fold)])
        test = np.array(fold)
        X_tr, mu, sig = standardize(X[train])
        X_te = (X[test] - mu) / sig
        beta = cox_fit(X_tr, time[train], event[train], lam=lam)
        all_risk[test] = X_te @ beta
    return concordance_index(all_risk, time, event)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    with SRC.open() as f:
        rows = list(csv.DictReader(f))

    time = np.array([float(r["Longevity_Years"]) for r in rows])
    event = np.array([1.0 if r["Status"] == "Extinct" else 0.0 for r in rows])
    X = np.array([[float(r[c]) for c in FEATURES] for r in rows], dtype=float)
    names = [r["Group"] for r in rows]
    n = len(rows)
    p = X.shape[1]
    n_events = int(event.sum())
    n_cens = n - n_events

    print(f"Loaded {n} rows. {n_events} extinct (events), {n_cens} extant (censored).")
    print(f"Features: {p}")

    # Standardize features
    X_std, mu, sig = standardize(X)

    # Sweep over lambda by CV
    print("\n" + "=" * 70)
    print("Cox PH — L2 regularization sweep (5-fold cross-validated c-index)")
    print("=" * 70)
    best_lam = None
    best_c = -1.0
    for lam in [0.1, 1.0, 10.0, 30.0, 100.0]:
        c = kfold_cindex(X, time, event, lam=lam, k=5)
        marker = "  <- best" if c > best_c else ""
        print(f"  lam={lam:6.2f}   CV c-index = {c:.3f}{marker}")
        if c > best_c:
            best_c, best_lam = c, lam

    # In-sample fit at best lambda
    print("\n" + "=" * 70)
    print(f"Cox PH — final fit at lam = {best_lam}")
    print("=" * 70)
    beta = cox_fit(X_std, time, event, lam=best_lam)
    risk = X_std @ beta
    c_in = concordance_index(risk, time, event)
    print(f"\n  In-sample c-index : {c_in:.3f}")
    print(f"  Cross-validated   : {best_c:.3f}")
    print("  (c-index: 0.5 = random ranking, 1.0 = perfect)")

    # Coefficients (log hazard ratios)
    print("\n  Coefficients sorted by |magnitude|:")
    print("    feature       coef      HR      HR per 1 SD increase")
    print("    -------       ----      --      --------------------")
    order = np.argsort(-np.abs(beta))
    for i in order:
        hr = math.exp(beta[i])
        direction = "shorter" if beta[i] > 0 else "longer"
        sign = "+" if beta[i] >= 0 else "-"
        print(f"    {FEATURES[i]:8s}    {sign}{abs(beta[i]):.3f}   "
              f"{hr:5.2f}    1 SD -> {hr:.2f}x hazard ({direction})")

    # Per-row risk for Jewish groups
    JEWISH = {
        "Pharisees", "Sadducees", "Sons of Prophets", "Zadokite Priests",
        "Elephantine Jews", "Essenes", "Philo-Hellenists", "Jewish Christians",
        "Karaites", "Khazars", "Sp. Kabbalists", "Chassidei Ashk.",
        "Golden Age Phil.", "Sabbateans", "Jacob Frankists",
        "Reform Judaism", "Conservative Judaism", "Reconstructionist Judaism",
        "Hasidic Judaism", "Samaritans", "Beta Israel (Ethiopian Jews)",
        "Rabbinic Judaism", "Sephardic Judaism", "Yemenite Jews (Teimanim)",
        "Lithuanian Judaism (Mitnagdim)", "Modern Orthodox Judaism",
        "Bukharan Jews", "Subbotniki",
    }

    print("\n" + "=" * 70)
    print("Jewish-group risk ranks (lower risk = longer expected survival)")
    print("=" * 70)
    ranks = np.argsort(risk)               # ascending: smallest risk first
    rank_of = {names[idx]: r for r, idx in enumerate(ranks)}
    rows_j = sorted([(rank_of[n], n) for n in JEWISH if n in rank_of])
    print(f"\n  {'Rank':>5}  {'Group':40s}  {'risk':>7s}  {'status':>8s}  {'years':>8s}")
    for r, name in rows_j:
        i = names.index(name)
        st = "Extinct" if event[i] == 1 else "Extant"
        print(f"  {r+1:>4}/{n}  {name:40s}  {risk[i]:+.3f}  {st:>8s}  {int(time[i]):>8d}")

    # Predicted median survival via Breslow baseline
    print("\n" + "=" * 70)
    print("Predicted median survival time for extant Jewish groups")
    print("(years until cumulative survival probability drops to 0.5)")
    print("=" * 70)
    et, H0 = breslow_baseline_hazard(beta, X_std, time, event)
    print("\n  Method: S(t|x) = exp(-H0(t) * exp(eta_x)); find t where S = 0.5.")
    print()
    print(f"  {'Group':40s}  {'current age':>11s}  {'pred median':>12s}  {'+years left':>11s}")
    for i in range(n):
        if event[i] == 1 or names[i] not in JEWISH:
            continue
        eta_i = float(risk[i])
        # S(t) = exp(-H0(t) * exp(eta)); set S = 0.5 -> H0(t) = log(2) / exp(eta)
        target_H0 = math.log(2) / math.exp(eta_i)
        if H0[-1] < target_H0:
            pred_median = float("inf")
            pred_str = ">>data range"
        else:
            j = int(np.searchsorted(H0, target_H0))
            pred_median = float(et[j])
            pred_str = f"{pred_median:.0f}"
        delta = pred_median - time[i] if math.isfinite(pred_median) else float("inf")
        delta_str = f"{delta:+.0f}" if math.isfinite(delta) else ">>data range"
        print(f"  {names[i]:40s}  {int(time[i]):>11d}  {pred_str:>12s}  {delta_str:>11s}")


if __name__ == "__main__":
    main()
