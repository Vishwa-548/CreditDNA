# CreditDNA — Alternative MSME Credit Intelligence

## Problem

Many viable MSMEs (micro, small, and medium enterprises) are shut out of institutional
credit not because they are bad businesses, but because they lack the formal credit
history, audited financials, or collateral that traditional underwriting expects. A
business with healthy cash flow, loyal customers, and disciplined supplier payments can
still be invisible to a credit bureau.

## Traditional credit limitation

Conventional credit scoring leans heavily on: bureau credit history length, prior formal
loans, collateral value, audited financial statements. An MSME that pays suppliers on time,
retains customers, and runs a stable operation — but has never taken a formal loan — scores
poorly simply for lack of a track record in that specific system, not for being high-risk.

## Alternative data

CreditDNA instead collects **operational and financial indicators the business already
generates day to day**: revenue and its growth trend, cash reserves, debt service burden,
supplier payment discipline, customer retention and concentration, digital transaction
share, inventory turnover, compliance status. None of this requires a prior loan.

## KYC and document evidence

Self-reported numbers alone aren't enough to tell a well-documented business from someone
who simply typed in favorable figures. After the onboarding form, CreditDNA requires:

1. **Document upload** (`docs/DATASET.md` for the SBA training data; this section covers the
   *live* pipeline) — PAN, business registration, address proof, and bank statements are
   always required; GST documents only if the MSME reports a GSTIN, loan documents only if
   it reports existing debt (never forcing inapplicable documents).
2. **OCR/NLP extraction** — since no traditional OCR engine is available in this
   environment, Gemini's multimodal model reads the uploaded document directly and returns
   structured fields, each with its own confidence score and source document
   (`backend/app/services/document_intelligence.py::extract_document_fields`). A field is
   omitted, never guessed, if it isn't legible in the document.
3. **Authenticity-risk assessment** — a *separate* Gemini call, fed only the structured
   extraction (not the raw document again) plus file metadata and other documents already on
   file, following a fixed analysis prompt that explicitly forbids declaring a document
   "fake" or "genuine" — only `LOW_RISK` / `MEDIUM_RISK` / `HIGH_RISK` /
   `REQUIRES_HUMAN_REVIEW`, with the specific signals that drove that call
   (`assess_authenticity`). If Gemini is unavailable for any reason, the result is
   `REQUIRES_HUMAN_REVIEW` — never a fabricated pass.
4. **Phone verification** — real Firebase Phone Auth (`RecaptchaVerifier` +
   `PhoneAuthProvider` + `linkWithCredential`, linking the phone to the already-signed-in
   account). No OTP value is ever stored.

The dashboard is unreachable until profile + required documents + phone verification are
all complete (enforced both client-side by `KYCGate` and server-side by every endpoint that
depends on a linked MSME).

### Confidence vs. verified accuracy

Every confidence number in this system — a document's extraction confidence, an
authenticity assessment's confidence, a dimension's evidence confidence — is a **model's
self-reported confidence in its own output**, not a measured accuracy rate against ground
truth. CreditDNA does not claim an "authenticity model accuracy" figure, because no labeled
validation dataset of genuine-vs-altered documents exists here — that would have to be
measured, not asserted. The only accuracy figures anywhere in this app are the ML default-
risk model's, reported honestly against a real held-out test set (`docs/ML_MODEL.md`).

## MSME CreditDNA — five transparent dimensions

Computed deterministically (same input → same output, always) in
`backend/app/services/creditdna_scoring.py`, the **only** place the dimension weights live:

| Dimension | Weight | What it captures |
|---|---|---|
| Revenue Stability | 22% | Business age, revenue growth trend, customer diversification |
| Cash-Flow Health | 22% | Operating cash-flow margin, months of expenses covered by reserves |
| Debt Pressure | 22% | Debt-service ratio, debt-to-revenue |
| Payment Discipline | 17% | Supplier on-time payment rate, compliance status, prior default |
| Customer Stability | 17% | Customer retention, customer concentration risk |

Each dimension returns a 0–100 score, the raw indicators behind it, and an explanation
string built from the business's *actual* numbers (never a templated line unrelated to the
input). The overall CreditDNA score is the weighted sum.

Each dimension also carries an **evidence** list (which uploaded/verified KYC documents
back it — e.g. Cash-Flow Health looks for a verified bank statement) and a **confidence**
level (High/Medium/Low), computed in `creditdna_scoring.py::attach_evidence`. This is purely
additive: it never changes the score formulas above, only how much verified evidence stands
behind a given score. A dimension resting only on self-reported input (no matching document
verified yet) is always Low confidence — the score itself doesn't change, but the app is
honest that it isn't yet backed by evidence.

## ML

A separate model (`docs/ML_MODEL.md`), trained on ~900K real U.S. SBA-guaranteed loan
outcomes, estimates a statistical default-risk probability. It is shown alongside — never
merged into — the CreditDNA score, because the two answer different questions (see
"ML risk score vs. CreditDNA score" in `docs/ML_MODEL.md`).

## Explainability

The dashboard's "Why This Assessment?" section lists **positive factors** and **risk
factors**, each generated from a real threshold check against this specific MSME's computed
indicators (`backend/app/services/creditdna_explain.py`) — e.g. "High debt-service ratio —
42% of monthly revenue" only appears if the computed ratio actually exceeds 40%. The ML
model's own top contributing features (via SHAP) are shown separately. Nothing here is a
canned string unrelated to the submitted data.

## Digital Twin

A separate module (`backend/app/services/digital_twin.py`, `GET /api/digital-twin`) builds
an evidence-based representation of the business, recomputed after every profile change,
document upload, or phone verification:

- **Economic Activity Graph** — edges from the business to customers/suppliers/bank
  accounts/GST/loans, each showing `connected` / `pending_verification` / `not_connected`
  depending on whether an actual verified document backs that relationship. Customers and
  suppliers have no document type in the current KYC catalog (no Account
  Aggregator/CRM integration), so those edges are honestly `not_connected` rather than
  invented.
- **Evidence Reconciliation Engine** — compares self-reported annual turnover against
  document-extracted figures (GST returns, ITR, bank statement credits) and reports percent
  consistency/variance. Differences are explained as normal accounting-period/timing
  variation, never auto-labeled fraud.
- **Business Truth Engine** — three numbers: **Business Health** (reuses the CreditDNA
  composite score), **Evidence Confidence** (a weighted function of document completeness +
  verification confidence), and **Financing Capacity**, an explicitly labeled *estimate*
  derived from cash-flow headroom — never presented as a loan offer or approval.
- **Data Contradiction Detection** — cross-document name and PAN-number mismatches are
  surfaced as "Potential Data Inconsistency," never "Fraud Detected," unless a verified
  external fraud signal exists (none is integrated here).
- **Sector-aware notes** — a short, additive interpretation note per industry (e.g.
  wholesale/B2B businesses typically have more customer concentration than retail) shown
  alongside the dimensions it's most relevant to — it never changes the underlying formulas.

## Stress testing (internal)

Seven MSME-specific scenarios (revenue −20%/−30%, major customer lost, opex +20%, supplier
costs +15%, debt payment increase, cash reserves decrease) perturb the profile and
**recompute** CreditDNA live — baseline vs. scenario vs. per-dimension delta. No scenario
outcome is hard-coded. The backend logic and routes are kept working but are not linked from
the primary MSME-facing UI (Part 10) — the user-facing dashboard focuses on CreditDNA,
Digital Twin, and document verification.

## Why the system does not simply approve or reject loans

CreditDNA is an assessment framework, not a decision engine. It surfaces a transparent,
explainable profile — strengths, risks, a statistical risk estimate — so a lender can make a
faster, better-informed *human* decision, especially for MSMEs that traditional scoring
would otherwise reject outright for lack of history. The system explicitly does **not**:

- Claim to guarantee loan approval or predict it will be approved.
- Claim the ML model "determines" whether an MSME deserves a loan.
- Claim the training dataset (U.S. SBA loans) represents all MSMEs everywhere.

It describes itself, accurately, as: *an explainable alternative credit-intelligence
framework that supplements traditional credit information using financial and operational
indicators.* The final lending decision remains with the lender.
