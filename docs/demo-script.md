# CreditDNA — Demo Script

There is no demo/seed data anymore — Part 1 explicitly requires every profile to go through
real authentication and KYC, never a synthetic shortcut. This script walks through the real
flow live, with one prepared test business.

## Setup before the demo

1. Train the ML model once (if not already): `python ml/train.py` (from `backend/venv`)
2. Start backend: `uvicorn app.main:app --port 8000` (in `backend/`)
3. Start frontend: `npm run dev` (in `frontend/`, opens at http://localhost:5173)
4. Have 2–3 real (or Firebase "test phone number") document images ready — a PAN card, a
   business registration certificate, a bank statement — plus a test phone number configured
   under Firebase Console → Authentication → Phone → "Phone numbers for testing" so the OTP
   step doesn't need a live SMS.
5. Keep http://localhost:8000/docs open in a second tab (optional, for technical judges)

---

## Act 1: The Problem (30 seconds, verbal)

> "Traditional credit scoring asks: 'Does this business have a credit history?' Most MSMEs
> don't — not because they're risky, but because they've never taken a formal loan. CreditDNA
> asks a different question: 'What do this business's own verified financial and operational
> indicators say about its creditworthiness?' And crucially — it verifies, rather than just
> trusts, what the business reports."

---

## Act 2: Sign up & MSME profile (~1 minute)

1. Sign up with email/password or Google.
2. Fill **Complete Your MSME Profile** — business identity (PAN, GSTIN if applicable,
   registration number), financials, operational indicators.
3. Submit → CreditDNA computes an *initial* score immediately from self-reported data.

> "Notice the score exists already — but if you check any dimension, its confidence is Low.
> That's honest: nothing here is verified yet."

---

## Act 3: Document upload & live OCR (~2 minutes — the centerpiece)

1. Land on **Document Verification** — point out the checklist is *dynamic*: GST documents
   only appear as required if a GSTIN was entered; loan documents only if existing debt was
   reported.
2. Upload the PAN card image.

> "This isn't a canned demo response — it's a live call to Gemini's multimodal model, reading
> the actual image you just uploaded."

3. Show the extracted fields appearing with per-field confidence, and the authenticity-risk
   result (`LOW_RISK` / confidence % / signals) appearing right after.

> "It never says 'genuine' or 'fake' — only a risk assessment with the specific signals
> behind it. And if two documents' names didn't match, it would say 'Potential Data
> Inconsistency', not 'Fraud Detected' — small differences have innocent explanations."

4. Upload the business registration + bank statement to complete the required set.
5. Point out dimension confidence upgrading (e.g. Cash-Flow Health → High) now that a real
   bank statement backs it.

---

## Act 4: Phone verification (~30 seconds)

1. Enter the test phone number → real Firebase OTP flow (reCAPTCHA, SMS/test code).
2. Verify → dashboard unlocks.

> "This is real Firebase Phone Auth — no fake OTP logic anywhere in this codebase."

---

## Act 5: Dashboard, Digital Twin, explainability (~2 minutes)

1. **Dashboard** — CreditDNA score, five dimensions each with score + confidence, ML credit
   risk shown *separately* (not merged into CreditDNA).
2. **Digital Twin** — the economic activity graph (bank accounts now "Connected" since a
   verified statement backs it; GST "Not Connected" if no GST documents were uploaded —
   *"the graph only claims a connection it can actually back"*), evidence reconciliation
   (self-reported vs. document-extracted turnover), Business Health / Evidence Confidence /
   Financing Capacity — labeled explicitly as an estimate, not an offer.
3. **Why This Assessment?** — positive/risk factors cite this business's real numbers, plus
   the ML model's own SHAP-driven top features.

---

## Closing line

> "CreditDNA doesn't replace a credit bureau, doesn't verify legal document authenticity
> with certainty, and doesn't approve or reject loans — the lender still decides. What it
> does is turn a business's own operational reality — verified where possible, clearly
> labeled where it isn't — into a transparent, explainable profile."
