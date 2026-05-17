# Religious Group Longevity

A statistical study of what makes religious groups survive or die out, built on
a hand-scored dataset of 188 historical religious groups across 38 features.
The endgame is a survival model that ranks modern Israeli Jewish
sub-denominations by structural risk.

## What's in the box

| File | Purpose |
|---|---|
| [`groups.csv`](groups.csv) | The dataset — 188 religious groups × 38 columns |
| [`features.md`](features.md) | Full feature definitions, scoring anchors, theoretical sources |
| [`build_dataset.py`](build_dataset.py) | Source-of-truth for the data: rebuilds `groups.csv` |
| [`analyze.py`](analyze.py) | Quick descriptive stats and Spearman correlations |
| [`phase1.py`](phase1.py) | Diagnostic pipeline: ridge, layered ablation, interactions, LASSO, Jewish holdout |
| [`cox_ph.py`](cox_ph.py) | Production model: Cox proportional-hazards survival fit |
| [`israeli_predict.py`](israeli_predict.py) | Application: Cox PH applied to 8 modern Israeli Jewish denominations |

## Headline results

**Ridge regression on log(Longevity_Years):** cross-validated R² rises from
0.183 with the 20 original features to **0.397** with the full feature set
plus 6 theory-grounded interaction terms.

**Cox Proportional Hazards on (time, event):** cross-validated **c-index = 0.801**.
The model correctly orders survival times in 4 out of 5 pairs of random groups.

**Top survival features in the Cox model:**

| Feature | Effect on hazard per 1 SD increase |
|---|---|
| `S6` (Autonomy) | × 0.75 — autonomy protects |
| `Disp` (Dispersion) | × 0.80 — single-point-of-failure is real |
| `Lead` (Charisma dependence) | × 1.24 — Weber's routinization-of-charisma |
| `Land` | × 0.83 — territorial attachment protects |
| `PT` (Parent-tradition tension) | × 1.20 — heretics die |
| `AC` (Armed capacity) | × 1.14 — armed engagement is a slight liability on average |

The full coefficient table is in [`cox_ph.py`](cox_ph.py) output. Interaction
terms confirm Iannaccone's inverted-U for strictness (`SC²` negative) and
Weber's inverted-U for charisma (`Lead²` negative).

## Dataset shape

```
188 rows total
  148 Extant
   40 Extinct

38 columns:
  3  identifier columns (Group, Longevity_Years, Status)
  32 features in 6 thematic blocks
  3  derived metrics (Rupture_Score, Persistence_Index, Actual_Growth)
```

Coverage spans Second Temple Judaism, Anabaptist sects, classical Mediterranean
mystery cults, Russian sectarian groups, Reformation Christianity, East and
South Asian Buddhism and Hinduism, Islamic offshoots, African diasporic
traditions, modern NRMs, and historical/modern Jewish movements (Rabbinic,
Karaite, Sephardic, Hasidic, Reform, Conservative, etc.).

See [`features.md`](features.md) for the meaning of every column and the
scoring anchors that were used.

## Theoretical sources

Features and their anchors are grounded in:

- **Rodney Stark** — 10 propositions for religious-movement success
  (cultural continuity, medium tension, legitimate authority, volunteer
  labor, fertility, network structure, maintained strictness, effective
  youth socialization, favorable ecology, non-empirical doctrines).
- **Laurence Iannaccone** — *Why Strict Churches Are Strong* (1994): club
  goods, costly signaling, the free-rider problem, the inverted-U on
  strictness.
- **Richard Sosis & Eric Bressler** — *Cooperation and Commune Longevity*
  (2003): 22 costly requirements across 14 topics; survival analysis on
  19th-century communes.
- **Max Weber** — routinization of charisma.
- **Harvey Whitehouse** — modes of religiosity (the imagistic vs. doctrinal
  axis informs the `RA` Ritual_Arousal feature).

## How to use it

### Requirements

```
Python 3.10+
numpy
```

```bash
pip install -r requirements.txt
```

### Reproduce the dataset

```bash
python3 build_dataset.py
# wrote 188 rows to groups.csv
```

`build_dataset.py` is the source of truth. `groups.csv` is committed for
convenience but can always be regenerated from the script.

### Quick descriptive stats

```bash
python3 analyze.py
```

Spearman correlations between every feature and longevity, status-conditional
means, longevity-bucket aggregates.

### Run the diagnostic pipeline

```bash
python3 phase1.py
```

Reports the partial-Spearman test on `Land | S6`, ridge regression at multiple
λ values, layered feature-set ablation, interaction terms, LASSO diagnostic
(non-destructive — flags which features carry independent signal but keeps
them all in the dataset), and the Jewish-holdout test.

### Run the production survival model

```bash
python3 cox_ph.py
```

Cox PH fit with L2 regularization. Reports 5-fold CV c-index across λ values,
coefficients at the best λ, per-group risk ranks for Jewish-tradition rows, and
Breslow-estimated median survival times for extant groups.

### Apply to modern Israeli denominations

```bash
python3 israeli_predict.py
```

Trains Cox on the 188 historical rows; scores 8 modern Israeli Jewish
sub-denominations (Masorati, Religious Zionist streams, Shas, Haredi Litvish
and Hasidic, Chabad, Hardal) on the same 32 features; outputs:

1. Ranking of the 8 by Cox risk score
2. Per-group top hazard-contributing and hazard-reducing features
3. k-Nearest-Neighbors from the historical 188 (Euclidean in standardized space)
4. A comparative side-by-side table

The 8 Israeli groups and their feature vectors are defined inline at the top
of `israeli_predict.py` for easy editing.

Run the counterfactual "State of Israel is eternal" scenario by neutralizing
the `Disp` feature:

```bash
SKIP_DISP=1 python3 israeli_predict.py
```

## Pipeline overview

```
build_dataset.py
        │
        ▼
   groups.csv          features.md  (definitions and anchors)
        │
        ├─────► analyze.py        (descriptive stats)
        │
        ├─────► phase1.py         (diagnostic: ridge / LASSO / ablations)
        │
        ├─────► cox_ph.py         (production: survival model, c-index 0.80)
        │              │
        │              ▼
        └─────► israeli_predict.py  (8 Israeli denominations, risk ranking)
```

## Honest disclosures

1. **All feature scores are first-pass and ordinal (1–10).** They were
   assigned by a single human pass against the rubrics in `features.md`.
   Re-scoring with multiple raters would tighten the model. Most useful
   sanity check: look at which historical neighbors a group ends up next to
   in `israeli_predict.py` k-NN output. If the neighbors feel wrong, the
   feature scores need attention.

2. **The historical 188 has no precedent for the "modern Haredi" structural
   configuration** — a high-fertility religious population that is economically
   dependent on outside taxpayers and refuses state military service. Models
   trained on the historical set will under-weight the unique tipping-point
   dynamics this creates. Treat Haredi predictions with extra caution.

3. **The point of survival prediction is the *ranking*, not the *years*.**
   The Cox c-index of 0.80 says the model orders pairs of groups correctly
   ~80% of the time. The R² of 0.40 says we explain ~40% of the variance in
   raw longevity years. The model is a strong *ranker* and *risk-factor
   diagnoser*, and a fuzzy *fortune-teller*. Reports that hand you a precise
   year are noise.

4. **LASSO is run as a non-destructive diagnostic.** Features it zeros out
   are still kept in the dataset because they may matter for k-NN, future
   refinement, or sub-questions the current target (log-years) doesn't
   capture.

## Provenance

The dataset was built up incrementally from a small markdown table of 130
rows, then expanded and corrected over multiple rounds:

- Round 1: parse, dedupe, balance toward non-Protestant traditions, add
  Russian sects, African and Asian groups, ancient Jewish movements.
- Round 2: rebalance scoring for systematic biases (overinflated `Land`,
  conflated `R/M` for plain groups, missing diasporic Jewish coverage).
- Round 3: add 8 features from Stark / Iannaccone / Sosis literature
  (`SC`, `CC`, `SM`, `RA`, `EN`, `PS`, `AC`, `PT`).
- Round 4: add 4 features after diagnostics showed ancient diasporic-Jewish
  groups were under-predicted (`EnD`, `Disp`, `Lang`, `Endow`).
- Round 5: add 6 interaction terms in the modeling layer (no new scoring).
- Round 6: shift from ridge regression on log-years to Cox PH on (time, event)
  — handles right-censoring of extant groups correctly.

The diagnostic ablation in `phase1.py` confirms each round added meaningful
predictive lift:

| Stage | Ridge CV R² | Δ |
|---|---:|---:|
| 20 original features | 0.183 | — |
| + 8 Stark/Iannaccone/Sosis features | 0.313 | +0.130 |
| + 4 Persistence-Mechanics features | 0.367 | +0.054 |
| + 6 interaction terms | 0.397 | +0.030 |
| Cox PH on (time, event), c-index | 0.801 | (different metric, but the lift over the original ridge baseline is the main story) |
