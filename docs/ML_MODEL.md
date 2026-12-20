# ML Model

## Pipeline

```
ml/data/SBAnational.csv
  → ml/preprocess.py       clean, drop leakage, map target
  → ml/feature_engineering.py   derive features / encode schema
  → ml/train.py            ColumnTransformer + LR/RF/XGBoost, 3-fold CV, evaluate, save
  → ml/models/*.joblib, preprocessor.joblib, model_metadata.json
```

Run: `python ml/train.py` (from repo root, with `backend/venv` activated — see
`docs/setup.md`). Takes several minutes on ~900K rows.

## Features

**Numeric** (`StandardScaler`): `Term`, `NoEmp`, `CreateJob`, `RetainedJob`, `GrAppv`,
`SBA_Appv`, `ApprovalFY`, `sba_guarantee_ratio`, `log_loan_amount`, `term_years`.

**Categorical** (`OneHotEncoder(handle_unknown="ignore")`): `NAICS_sector`, `State`,
`UrbanRural`, `RevLineCr`, `LowDoc`, `is_new_business`, `is_franchise`, `same_state`.

18 raw feature columns → 101 encoded columns after one-hot expansion (mostly `State` and
`NAICS_sector` cardinality). See `docs/DATASET.md` for what each one means and why it was
kept/dropped.

## Models trained & results

Split: 80/20 stratified (717,733 train / 179,434 test). 3-fold stratified CV on the training
set. Class imbalance (17.6% default) handled via `class_weight="balanced"` (LR, RF) and
`scale_pos_weight` (XGBoost) — not oversampling.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | CV ROC-AUC |
|---|---|---|---|---|---|---|
| Logistic Regression | 72.8% | 37.5% | 82.1% | 0.515 | 0.843 | 0.845 ± 0.001 |
| Random Forest | 89.0% | 63.5% | 88.0% | 0.738 | 0.955 | 0.955 ± 0.0003 |
| **XGBoost (selected)** | **93.0%** | **73.8%** | **93.0%** | **0.823** | **0.978** | **0.978 ± 0.0002** |

Full confusion matrices are in `ml/models/model_metadata.json` and rendered live at
`/model-info` in the app (`GET /api/ml/model-info`, `GET /api/ml/metrics`).

**Model selection**: by test ROC-AUC (ranking quality), not accuracy — accuracy alone is
misleading on an imbalanced dataset (a model that always predicts "no default" would score
82% accuracy while catching zero actual defaults). ROC-AUC measures how well the model
*ranks* risky vs. safe loans across all thresholds, which is what matters when a lender —
not the model — sets the final approve/decline threshold.

**Precision/recall trade-off**: at XGBoost's default 0.5 threshold, of the ~31,500 loans
that actually defaulted in the test set, it flags ~93% (recall) but ~26% of its "risky"
flags are false alarms (1 − precision). A lender using this as one input, not an
auto-decision, can move the threshold to trade fewer missed defaults (false negatives —
costly to the lender) against more good MSMEs flagged for extra review (false positives —
costly to the applicant, and exactly the access-to-credit problem this project addresses).
CreditDNA's transparent per-dimension breakdown is meant to give the lender the context to
make that call rather than trusting a single cutoff.

## SHAP explainability

`backend/app/services/ml_service.py::get_ml_factors` runs `shap.TreeExplainer` against the
selected model (Random Forest/XGBoost — both tree-based, so SHAP's exact tree explainer
applies directly) and returns the top contributing encoded features, mapped back to
human-readable labels (e.g. `cat__NAICS_sector_44` → "Industry sector"). If the selected
model is Logistic Regression instead, it falls back to `coef_ × feature value`. If neither
is available, it returns an empty list — never fabricated factors.

## Translation layer — MSME onboarding → SBA feature schema

SBAnational.csv has no MSME "onboarding" fields (revenue, supplier payment rate, etc.) — it
only has loan-application-level fields. To let the *trained* model also score a live MSME
profile, `ml/feature_engineering.py::map_msme_to_sba_features` builds an SBA-schema row from
the onboarding data. Some fields map directly; others are **not collected by the onboarding
form and are filled with a documented default**, never presented as reported data:

| SBA feature | Source | Real or assumed? |
|---|---|---|
| `Term` | loan term | Real (reported) |
| `GrAppv` | requested loan amount, converted INR → USD (`× 1/83`, an approximate documented rate, not a live FX feed) | Real (reported), currency-normalized so it's on the same order of magnitude as the training data |
| `NoEmp`, `RetainedJob` | employee count (RetainedJob is a proxy: current headcount) | Real / proxy |
| `NAICS_sector` | industry dropdown → lookup table | Real (mapped) |
| `is_new_business` | business age < 2 years | Real (derived) |
| `State` | last comma-separated segment of the location field | Real (reported), but only matches the model's training distribution for actual U.S. state abbreviations — a non-U.S. location becomes an unseen category, contributing no state-specific signal (handled gracefully, not fabricated) |
| `SBA_Appv` | `requested_loan_amount × 0.75` | **Assumed** — typical SBA 7(a) guarantee rate; not reported by MSMEs |
| `CreateJob` | — | **Assumed 0** — not collected by the onboarding form |
| `FranchiseCode`/`is_franchise` | — | **Assumed False** — not collected |
| `BankState`/`same_state` | — | **Assumed True (same state)** — lender's location isn't collected |
| `UrbanRural` | keyword check on location text | **Coarse heuristic**, not a real classification |
| `LowDoc` | — | **Assumed "N"** |

This is called out here, inline in `ml/feature_engineering.py`, and in the app's
explanation UI, per the "do not overclaim" requirement — the ML risk score for a live MSME
submission is a best-effort estimate under this translation, not a literal SBA-loan-grade
prediction.

## ML risk score vs. CreditDNA score

These are **two different systems** answering two different questions, shown separately in
the UI (never merged into one number):

- **ML Credit Risk** (`risk_probability`, this document): "based on patterns in ~900K
  historical U.S. SBA loans, what's the statistical probability this loan profile resembles
  one that defaulted?"
- **CreditDNA Score** (`docs/CREDITDNA_MSME.md`): "based on this specific MSME's own
  reported financial and operational indicators, how creditworthy does its profile look,
  transparently broken into six explainable dimensions?"

Neither one approves or declines a loan. The lender makes that decision.
