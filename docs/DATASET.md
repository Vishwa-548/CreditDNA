# Dataset

## Name & source

**SBAnational.csv** — historical loan-performance records from the U.S. Small Business
Administration's 7(a)/504 guaranteed loan programs. Distributed on Kaggle as
["Should This Loan Be Approved or Denied? A Large Dataset with Class Assignment
Guidelines"](https://www.kaggle.com/datasets/mirbektoktogaraev/should-this-loan-be-approved-or-denied)
(the guideline PDF is included at `archive/Should This Loan be Approved or Denied...pdf`).

The raw file lives at `archive/SBAnational.csv` and is copied to `ml/data/SBAnational.csv`
for the training pipeline. Both paths are git-ignored (180MB) — re-download or copy the
file locally before training.

**License**: no explicit license is attached to the Kaggle dataset page beyond
"U.S. Government Works" (the underlying data is a public SBA disclosure). Used here for
research/educational purposes only.

## Size

- **899,164** rows, **27** columns as downloaded.
- **897,167** rows after dropping the 1,997 rows with an unresolved `MIS_Status`
  (the target — see below).

## Target variable

`MIS_Status`: `P I F` (Paid In Full, 739,609 rows) or `CHGOFF` (Charged Off/defaulted,
157,558 rows). This is the **only** outcome field in the file, so it is the target — it
was not invented. It is mapped to a binary `default` column: `1` = charged off, `0` = paid
in full. Class balance: **17.6% default** in the cleaned data (moderately imbalanced,
handled via `class_weight="balanced"` / `scale_pos_weight` rather than resampling).

## Columns

| Column | Type | Used? | Notes |
|---|---|---|---|
| LoanNr_ChkDgt | int | No | Loan identifier |
| Name, City, Zip, Bank | str/int | No | High-cardinality identifiers / PII |
| State | str | **Yes** (categorical) | Business's state |
| BankState | str | Derived only | Used with `State` to derive `same_state`, then dropped |
| NAICS | int | **Yes** (derived) | Bucketed to 2-digit sector (`NAICS_sector`) |
| ApprovalDate | str | No | Superseded by `ApprovalFY` |
| ApprovalFY | str | **Yes** (numeric) | Approval year — vintage/macro signal |
| Term | int | **Yes** | Loan term in months |
| NoEmp | int | **Yes** | Employee count |
| NewExist | float (136 missing) | **Yes** (derived) | 1=existing, 2=new, 0=undefined→treated as existing; → `is_new_business` |
| CreateJob, RetainedJob | int | **Yes** | Projected jobs created/retained |
| FranchiseCode | int | **Yes** (derived) | 0/1 = no franchise, else franchise id → `is_franchise` |
| UrbanRural | int | **Yes** (categorical) | 0=undefined, 1=urban, 2=rural |
| RevLineCr | str (dirty: `Y/N/0/1/T/R/…`) | **Yes** | Cleaned to `Y`/`N`/`Unknown` |
| LowDoc | str (dirty) | **Yes** | Cleaned to `Y`/`N`/`Unknown` |
| ChgOffDate | str (736,465 missing) | **No — leakage** | Only populated for defaulted loans |
| DisbursementDate, DisbursementGross | str/currency | **No — leakage** | Post-approval timing/amount |
| BalanceGross, ChgOffPrinGr | currency | **No — leakage** | Post-outcome balances |
| MIS_Status | str (1,997 missing) | **Target** | See above |
| GrAppv | currency | **Yes** | Gross amount approved |
| SBA_Appv | currency | **Yes** (+ derived ratio) | SBA-guaranteed portion → `sba_guarantee_ratio = SBA_Appv/GrAppv` |

**Leakage columns** (`ChgOffDate`, `ChgOffPrinGr`, `BalanceGross`, `DisbursementDate`,
`DisbursementGross`) are dropped because they are only known once a loan's outcome (or
disbursement, which happens after approval) is already known — using them would let the
model "see the future." The prediction point is defined as **loan approval time**: only
fields realistically available when a lender is assessing the loan are used.

## Preprocessing (`ml/preprocess.py`)

1. Drop rows with unresolved `MIS_Status`.
2. Map target to binary `default`.
3. Drop identifier/leakage/date columns.
4. Parse `$12,345.00 ` currency strings to floats (`GrAppv`, `SBA_Appv`).
5. Extract a 4-digit year from `ApprovalFY` (18 rows had stray characters); median-fill
   unparseable values.
6. `NewExist` 0/missing → treated as existing (1).
7. `RevLineCr`/`LowDoc` non-`Y`/`N` values → `Unknown`.
8. `State`/`BankState` missing → `Unknown`.
9. `NAICS` missing/0 → its own "unclassified" bucket.

## Derived features (`ml/feature_engineering.py`)

`is_new_business`, `is_franchise`, `same_state`, `NAICS_sector` (2-digit), `sba_guarantee_ratio`
(clipped 0–1), `log_loan_amount`, `term_years`. See `docs/ML_MODEL.md` for the full feature
list and how they're encoded.

## MSME application features are NOT in this dataset

The onboarding form (Part 8 of the brief — business/financial/operational/credit fields
like Monthly Revenue, Supplier Payment Rate, Customer Retention Rate, Digital Transaction
Ratio, etc.) does **not** exist anywhere in SBAnational.csv. Those are the app's own
alternative-indicator layer, collected directly from the MSME and scored by the
deterministic CreditDNA engine (`backend/app/services/creditdna_scoring.py`) — see
`docs/CREDITDNA_MSME.md`. A translation layer (`ml/feature_engineering.py::map_msme_to_sba_features`)
converts an onboarding profile into the SBA schema so the *trained* model can also score
it; see `docs/ML_MODEL.md` for exactly which fields are real vs. assumed defaults in that
translation.

## Limitations

- U.S. SBA-guaranteed loans only — not representative of all MSMEs globally (e.g. Indian
  MSMEs), of unguaranteed/informal lending, or of micro-enterprises below SBA program
  thresholds.
- `CreateJob`/`RetainedJob` are lender-reported *projections* at approval time, not audited
  outcomes.
- Several categorical fields (`RevLineCr`, `LowDoc`) contain data-entry noise, cleaned to an
  `Unknown` bucket rather than guessed.
