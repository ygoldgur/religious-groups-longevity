#!/usr/bin/env python3
"""
Diagnostic validation pass on groups.csv before committing to a model.

Runs the following checks on log(Longevity_Years) as the regression target:

  1. Partial Spearman: does Land still predict Longevity once S6 is controlled?
  2. Ridge regression on the full 32-feature set:
       - In-sample and 5-fold cross-validated R^2 across lambda values
       - Standardized coefficients (which features actually carry weight)
  2b. Layered ablation:
       - 20 original features only
       - + 8 Stark/Iannaccone/Sosis features
       - + 4 Persistence-Mechanics features
       - shows the marginal lift from each batch
  2c. 6 theory-grounded interaction / nonlinear terms (SC^2, Lead^2, AC*Ext,
       Land*S6, S1*Ret, EN*BD)
  2d. LASSO diagnostic — which features carry independent signal, and how many
       can be zeroed without losing predictive power. NON-destructive: features
       remain in the dataset for k-NN / interpretation work.
  3. Jewish-holdout test: train ridge on non-Jewish rows, predict on Jewish
       rows, compare error to a random-holdout baseline.

Pure stdlib + numpy. No sklearn dependency.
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
    "S1", "S2", "S3", "RF", "S5", "S6", "S7",        # S4 renamed RF
    "D", "P", "H", "Ret", "Elas", "BD",
]

FEATURES_NEW = ["SC", "CC", "SM", "RA", "EN", "PS", "AC", "PT"]

FEATURES_R2 = ["EnD", "Disp", "Lang", "Endow"]       # round-2 additions

FEATURES = FEATURES_OLD + FEATURES_NEW + FEATURES_R2  # 32 base features

# Theory-grounded interaction / nonlinear terms. Computed in build_interactions()
# from the standardized base features so the names below match what we display.
INTERACTIONS = [
    ("SC_sq",        ("SC",   "SC")),    # Iannaccone inverted-U
    ("Lead_sq",      ("Lead", "Lead")),  # Weber routinization-of-charisma
    ("AC_x_Ext",     ("AC",   "Ext")),   # armed in hostile context (Druze vs Yazidi)
    ("Land_x_S6",    ("Land", "S6")),    # territory * autonomy
    ("S1_x_Ret",     ("S1",   "Ret")),   # fertility only counts if retained
    ("EN_x_BD",      ("EN",   "BD")),    # open network * sharp boundary
]

# Rows we consider "Jewish" for the holdout test.
# Includes Israelite-origin / Judaizing / clearly Jewish-tradition rows.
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


# --------------------------------------------------------------------------
# Stats helpers
# --------------------------------------------------------------------------
def ranks(vs: np.ndarray) -> np.ndarray:
    """Mean ranks (handles ties)."""
    order = np.argsort(vs, kind="mergesort")
    r = np.empty_like(order, dtype=float)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vs[order[j + 1]] == vs[order[i]]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(x: np.ndarray, y: np.ndarray) -> float:
    x = x - x.mean()
    y = y - y.mean()
    den = math.sqrt((x @ x) * (y @ y))
    return float(x @ y / den) if den else float("nan")


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    return pearson(ranks(x), ranks(y))


def partial_spearman(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> float:
    """Spearman partial correlation of (X, Y) controlling for Z."""
    rxy = spearman(x, y)
    rxz = spearman(x, z)
    ryz = spearman(y, z)
    num = rxy - rxz * ryz
    den = math.sqrt((1 - rxz ** 2) * (1 - ryz ** 2))
    return num / den if den else float("nan")


# --------------------------------------------------------------------------
# Ridge regression (closed form)
# --------------------------------------------------------------------------
def standardize(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mu = X.mean(axis=0)
    sigma = X.std(axis=0, ddof=0)
    sigma = np.where(sigma == 0, 1.0, sigma)
    return (X - mu) / sigma, mu, sigma


def ridge_fit(X: np.ndarray, y: np.ndarray, lam: float) -> tuple[np.ndarray, float]:
    """Returns (coef, intercept). X must already be standardized; y centered handled here."""
    y_mean = float(y.mean())
    yc = y - y_mean
    XtX = X.T @ X
    A = XtX + lam * np.eye(X.shape[1])
    beta = np.linalg.solve(A, X.T @ yc)
    return beta, y_mean


def ridge_predict(X: np.ndarray, beta: np.ndarray, intercept: float) -> np.ndarray:
    return X @ beta + intercept


def r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    ss_res = float(((y_true - y_pred) ** 2).sum())
    ss_tot = float(((y_true - y_true.mean()) ** 2).sum())
    return 1 - ss_res / ss_tot if ss_tot else float("nan")


def kfold_cv(X: np.ndarray, y: np.ndarray, lam: float, k: int = 5, seed: int = 42,
             fit_fn=None) -> float:
    """K-fold CV. fit_fn(X, y, lam) -> (beta, intercept). Default = ridge_fit."""
    if fit_fn is None:
        fit_fn = ridge_fit
    rng = random.Random(seed)
    idx = list(range(len(y)))
    rng.shuffle(idx)
    folds = [idx[i::k] for i in range(k)]
    preds = np.zeros_like(y)
    for fold in folds:
        train = np.array([i for i in idx if i not in set(fold)])
        test = np.array(fold)
        X_tr_std, mu, sig = standardize(X[train])
        X_te_std = (X[test] - mu) / sig
        beta, b0 = fit_fn(X_tr_std, y[train], lam)
        preds[test] = ridge_predict(X_te_std, beta, b0)
    return r2(y, preds)


# --------------------------------------------------------------------------
# LASSO (coordinate descent, closed form per coord on standardized data)
# --------------------------------------------------------------------------
def soft_threshold(x: float, lam: float) -> float:
    if x > lam:
        return x - lam
    if x < -lam:
        return x + lam
    return 0.0


def lasso_fit(X: np.ndarray, y: np.ndarray, lam: float,
              max_iter: int = 2000, tol: float = 1e-6) -> tuple[np.ndarray, float]:
    """Coordinate-descent LASSO on standardized X. Returns (coef, intercept).
    Convention: minimize (1/2n) ||y - Xb||^2 + lam * ||b||_1 (centered y, no intercept term in penalty).
    """
    n, p = X.shape
    y_mean = float(y.mean())
    yc = y - y_mean
    beta = np.zeros(p)
    # Precompute column norms (since standardized, ||X_j||^2 == n approximately)
    col_norm = (X * X).sum(axis=0)
    r = yc.copy()
    for _ in range(max_iter):
        max_delta = 0.0
        for j in range(p):
            if col_norm[j] == 0:
                continue
            # add back contribution of beta_j
            r += X[:, j] * beta[j]
            rho = X[:, j] @ r
            beta_new = soft_threshold(rho / n, lam) * (n / col_norm[j])
            r -= X[:, j] * beta_new
            max_delta = max(max_delta, abs(beta_new - beta[j]))
            beta[j] = beta_new
        if max_delta < tol:
            break
    return beta, y_mean


def lasso_cv(X: np.ndarray, y: np.ndarray, lam: float, k: int = 5, seed: int = 42) -> float:
    return kfold_cv(X, y, lam, k=k, seed=seed, fit_fn=lasso_fit)


# --------------------------------------------------------------------------
# Feature engineering helpers
# --------------------------------------------------------------------------
def build_interaction_matrix(X_std: np.ndarray, features: list[str],
                             interactions: list) -> tuple[np.ndarray, list[str]]:
    """Append interaction columns (product of standardized base features)."""
    extra_cols = []
    extra_names = []
    for name, (a, b) in interactions:
        ia = features.index(a)
        ib = features.index(b)
        extra_cols.append(X_std[:, ia] * X_std[:, ib])
        extra_names.append(name)
    if not extra_cols:
        return X_std, features
    return np.hstack([X_std, np.column_stack(extra_cols)]), features + extra_names


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    with SRC.open() as f:
        rows = list(csv.DictReader(f))

    n = len(rows)
    print(f"Loaded {n} rows.\n")

    # Build feature matrix and target
    X = np.array([[float(r[c]) for c in FEATURES] for r in rows], dtype=float)
    y_years = np.array([float(r["Longevity_Years"]) for r in rows])
    y = np.log(y_years)
    names = [r["Group"] for r in rows]
    status = [r["Status"] for r in rows]
    is_jewish = np.array([name in JEWISH for name in names])

    print(f"Jewish rows identified: {int(is_jewish.sum())}\n")
    print(f"  {', '.join(sorted(n for n in names if n in JEWISH))}\n")

    # =====================================================================
    # Test 1: Partial Spearman — does Land survive once S6 is controlled?
    # =====================================================================
    print("=" * 70)
    print("TEST 1: Does Land still predict longevity once S6 (autonomy) is controlled?")
    print("=" * 70)

    land = X[:, FEATURES.index("Land")]
    s6 = X[:, FEATURES.index("S6")]
    r_land_y = spearman(land, y)
    r_s6_y = spearman(s6, y)
    r_land_y_given_s6 = partial_spearman(land, y, s6)
    r_s6_y_given_land = partial_spearman(s6, y, land)
    print(f"  Spearman(Land, logY)              = {r_land_y:+.3f}")
    print(f"  Spearman(S6, logY)                = {r_s6_y:+.3f}")
    print(f"  Partial(Land, logY | S6)          = {r_land_y_given_s6:+.3f}")
    print(f"  Partial(S6, logY | Land)          = {r_s6_y_given_land:+.3f}")
    if abs(r_land_y_given_s6) < 0.15:
        print("\n  -> Land's signal largely vanishes once S6 is controlled.")
        print("     Conclusion: Land is mostly a proxy for autonomy.")
    elif abs(r_land_y_given_s6) < abs(r_land_y) * 0.7:
        print("\n  -> Land is partly mediated by S6 but retains independent signal.")
    else:
        print("\n  -> Land has an independent effect not explained by S6.")

    # =====================================================================
    # Test 2: Baseline regression on log(years)
    # =====================================================================
    print("\n" + "=" * 70)
    print(f"TEST 2: Ridge regression — can the {len(FEATURES)} features predict log(years)?")
    print("=" * 70)

    X_std, mu_x, sig_x = standardize(X)

    print(f"\n  In-sample R^2 by ridge lambda:")
    for lam in [0.01, 0.1, 1.0, 10.0, 100.0]:
        beta, b0 = ridge_fit(X_std, y, lam)
        r2_in = r2(y, ridge_predict(X_std, beta, b0))
        r2_cv = kfold_cv(X, y, lam, k=5)
        print(f"    lam={lam:6.2f}  in-sample R^2 = {r2_in:.3f}   5-fold CV R^2 = {r2_cv:.3f}")

    # Pick best lambda by CV
    best_lam = max([0.01, 0.1, 1.0, 10.0, 100.0],
                   key=lambda lm: kfold_cv(X, y, lm, k=5))
    print(f"\n  Best lambda by CV: {best_lam}")

    beta, b0 = ridge_fit(X_std, y, best_lam)
    pred = ridge_predict(X_std, beta, b0)
    print(f"  In-sample R^2 at lam={best_lam}: {r2(y, pred):.3f}")
    print(f"  CV R^2       at lam={best_lam}: {kfold_cv(X, y, best_lam, k=5):.3f}")

    # Coefficients (standardized scale)
    print("\n  Top 12 features by |standardized coefficient|:")
    order = np.argsort(-np.abs(beta))
    for i in order[:12]:
        sign = "+" if beta[i] >= 0 else "-"
        print(f"    {FEATURES[i]:8s}  {sign}{abs(beta[i]):.3f}")

    # =====================================================================
    # Test 2b: Feature-set ablation — what does each layer of features add?
    # =====================================================================
    print("\n" + "=" * 70)
    print("TEST 2b: Layered feature-set ablation (ridge regression)")
    print("=" * 70)

    def best_cv_r2(feat_names: list[str]) -> tuple[float, float]:
        idx = [FEATURES.index(n) for n in feat_names]
        Xs = X[:, idx]
        best = -1e9
        best_lam_local = None
        for lam in [0.01, 0.1, 1.0, 10.0, 100.0]:
            cv = kfold_cv(Xs, y, lam, k=5)
            if cv > best:
                best, best_lam_local = cv, lam
        return best, best_lam_local

    r2_old, lam_old = best_cv_r2(FEATURES_OLD)
    r2_v2,  lam_v2  = best_cv_r2(FEATURES_OLD + FEATURES_NEW)
    r2_v3,  lam_v3  = best_cv_r2(FEATURES)
    r2_new_only, _  = best_cv_r2(FEATURES_NEW)
    r2_r2_only, _   = best_cv_r2(FEATURES_R2)

    print(f"\n  Layer                                  CV R^2     best lam")
    print(f"  -----------------------------------    ------     --------")
    print(f"  20 original features only              {r2_old:.3f}        {lam_old}")
    print(f"  8 Stark/Iannaccone/Context only        {r2_new_only:.3f}        --")
    print(f"  4 Persistence-Mechanics only           {r2_r2_only:.3f}        --")
    print(f"  20 + 8 = 28 features                   {r2_v2:.3f}        {lam_v2}")
    print(f"  20 + 8 + 4 = 32 features (full set)    {r2_v3:.3f}        {lam_v3}")
    print(f"\n  Lift from round-1 (8 features): {r2_v2 - r2_old:+.3f}")
    print(f"  Lift from round-2 (4 features): {r2_v3 - r2_v2:+.3f}")
    print(f"  Total lift over base:           {r2_v3 - r2_old:+.3f}")

    # =====================================================================
    # Test 2c: Add 6 interaction / nonlinear terms
    # =====================================================================
    print("\n" + "=" * 70)
    print(f"TEST 2c: Add {len(INTERACTIONS)} theory-grounded interaction terms")
    print("=" * 70)

    X_std_full, _, _ = standardize(X)
    X_with_int, names_with_int = build_interaction_matrix(X_std_full, FEATURES, INTERACTIONS)
    # Already standardized base + raw products; standardize the new cols too so ridge treats them fairly.
    X_with_int = X_with_int.copy()
    for j in range(len(FEATURES), len(names_with_int)):
        col = X_with_int[:, j]
        s = col.std(ddof=0) or 1.0
        X_with_int[:, j] = (col - col.mean()) / s

    # Best ridge CV on this combined matrix
    best_cv_int = -1e9
    best_lam_int = None
    for lam in [0.01, 0.1, 1.0, 10.0, 100.0, 300.0]:
        cv = kfold_cv(X_with_int, y, lam, k=5)
        if cv > best_cv_int:
            best_cv_int, best_lam_int = cv, lam

    # And in-sample R^2 at best lambda
    beta_int, b0_int = ridge_fit(X_with_int, y, best_lam_int)
    r2_in_int = r2(y, ridge_predict(X_with_int, beta_int, b0_int))

    print(f"\n  Full 32 features + {len(INTERACTIONS)} interactions = {len(names_with_int)} columns")
    print(f"  CV R^2 = {best_cv_int:.3f}  (best lam = {best_lam_int})")
    print(f"  In-sample R^2 = {r2_in_int:.3f}")
    print(f"  Lift from interactions: {best_cv_int - r2_v3:+.3f}")

    # Show interaction-term coefficients
    print("\n  Interaction-term standardized coefficients (sign + magnitude):")
    for k, name in enumerate(names_with_int):
        if name in [n for n, _ in INTERACTIONS]:
            j = names_with_int.index(name)
            print(f"    {name:14s}  {beta_int[j]:+.3f}")

    # =====================================================================
    # Test 2d: LASSO diagnostic on the full (32 + 6) feature set
    # =====================================================================
    print("\n" + "=" * 70)
    print("TEST 2d: LASSO diagnostic — which features carry signal?")
    print("(Non-destructive: features stay in the dataset; LASSO just tells us what's signal)")
    print("=" * 70)

    print(f"\n  CV R^2 by LASSO lambda:")
    best_lasso_cv = -1e9
    best_lasso_lam = None
    for lam in [0.001, 0.005, 0.01, 0.03, 0.05, 0.10, 0.20]:
        cv = lasso_cv(X_with_int, y, lam, k=5)
        # Count non-zero coefficients at this lambda on full-data fit
        beta_l, _ = lasso_fit(X_with_int, y, lam)
        n_nz = int(np.sum(np.abs(beta_l) > 1e-8))
        marker = "  <- best" if cv > best_lasso_cv else ""
        print(f"    lam={lam:6.3f}  CV R^2 = {cv:+.3f}  nonzero coefs = {n_nz:2d}{marker}")
        if cv > best_lasso_cv:
            best_lasso_cv, best_lasso_lam = cv, lam

    # Final fit at best lambda, show which features survive
    beta_lasso, _ = lasso_fit(X_with_int, y, best_lasso_lam)
    nonzero = [(names_with_int[j], float(beta_lasso[j]))
               for j in range(len(beta_lasso)) if abs(beta_lasso[j]) > 1e-8]
    nonzero.sort(key=lambda kv: -abs(kv[1]))

    print(f"\n  At best LASSO lambda ({best_lasso_lam}):")
    print(f"  CV R^2 = {best_lasso_cv:.3f}")
    print(f"  {len(nonzero)} of {len(names_with_int)} features have nonzero coefficient.")
    print(f"\n  Features LASSO keeps (in order of magnitude):")
    for name, coef in nonzero:
        sign = "+" if coef >= 0 else "-"
        print(f"    {name:14s}  {sign}{abs(coef):.3f}")

    dropped = [n for n in names_with_int if all(n != nz for nz, _ in nonzero)]
    print(f"\n  Features LASSO zeros out (still kept in dataset for later use):")
    print(f"    {', '.join(dropped) if dropped else '(none)'}")

    # NOTE: X (the raw matrix) stays as the base features for Test 3 (Jewish holdout)
    # so the holdout result is comparable across rounds. The interaction-augmented
    # matrix is what we'd use in production, but for diagnostic comparison we hold
    # the model class fixed across rounds.

    print("\n  Interpretation: each standardized coefficient is the change in log(years)")
    print("  per 1 SD change in that feature, holding others fixed.")

    # Approximate years effect for a 1-SD change in S6
    if "S6" in FEATURES:
        i = FEATURES.index("S6")
        print(f"\n  Example: 1 SD change in S6 -> log(years) shifts by {beta[i]:+.3f}")
        print(f"           i.e., years multiplied by {math.exp(beta[i]):.2f}x")

    # =====================================================================
    # Test 3: Jewish holdout
    # =====================================================================
    print("\n" + "=" * 70)
    print("TEST 3: Jewish holdout — train on non-Jewish, predict Jewish")
    print("=" * 70)

    non_j_idx = np.where(~is_jewish)[0]
    j_idx = np.where(is_jewish)[0]

    X_tr_std, mu_tr, sig_tr = standardize(X[non_j_idx])
    X_j_std = (X[j_idx] - mu_tr) / sig_tr

    beta_nj, b0_nj = ridge_fit(X_tr_std, y[non_j_idx], best_lam)
    pred_j = ridge_predict(X_j_std, beta_nj, b0_nj)
    actual_j = y[j_idx]

    mae = float(np.abs(actual_j - pred_j).mean())
    rmse = float(np.sqrt(((actual_j - pred_j) ** 2).mean()))

    # Baseline: predict mean of training set for every Jewish row
    baseline_pred = np.full_like(actual_j, y[non_j_idx].mean())
    baseline_mae = float(np.abs(actual_j - baseline_pred).mean())

    # Random-holdout (size matched) baseline
    rng = random.Random(0)
    rand_errs = []
    for _ in range(100):
        all_idx = list(range(n))
        rng.shuffle(all_idx)
        rand_test = all_idx[:len(j_idx)]
        rand_train = all_idx[len(j_idx):]
        X_t, mu_t, sig_t = standardize(X[rand_train])
        X_h = (X[rand_test] - mu_t) / sig_t
        b, b0_b = ridge_fit(X_t, y[rand_train], best_lam)
        rand_errs.append(float(np.abs(y[rand_test] - ridge_predict(X_h, b, b0_b)).mean()))
    rand_mae_mean = float(np.mean(rand_errs))
    rand_mae_std = float(np.std(rand_errs))

    print(f"\n  Jewish-holdout MAE on log(years):     {mae:.3f}")
    print(f"  Naive (predict mean) MAE:              {baseline_mae:.3f}")
    print(f"  Random-holdout MAE (mean over 100):    {rand_mae_mean:.3f} ± {rand_mae_std:.3f}")
    print(f"  Jewish-holdout RMSE:                   {rmse:.3f}")

    z = (mae - rand_mae_mean) / rand_mae_std if rand_mae_std > 0 else 0
    print(f"\n  Jewish-holdout MAE z-score vs random:  {z:+.2f}")
    if abs(z) < 1.5:
        print("  -> Jewish rows behave like other rows. Safe to train on the full set.")
    elif z > 1.5:
        print("  -> Jewish rows are HARDER than average to predict.")
        print("     Be cautious extrapolating to your Israeli Jewish targets.")
    else:
        print("  -> Jewish rows are EASIER to predict than average.")

    # Per-row Jewish predictions
    print("\n  Jewish per-row predictions (log scale, then years):")
    print(f"  {'Group':38s}  {'actual_y':>9s}  {'pred_y':>9s}  {'years_a':>8s}  {'years_p':>8s}  {'log_err':>8s}")
    for ix, ji in enumerate(j_idx):
        ay, py = float(actual_j[ix]), float(pred_j[ix])
        print(f"  {names[ji]:38s}  {ay:9.2f}  {py:9.2f}  "
              f"{math.exp(ay):8.0f}  {math.exp(py):8.0f}  {py - ay:+8.2f}")


if __name__ == "__main__":
    main()
