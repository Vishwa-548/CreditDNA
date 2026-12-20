# CreditDNA — API Reference

Base URL: `http://localhost:8000`

All endpoints except `/api/health` and `/api/auth/sync` require:
```
Authorization: Bearer <firebase_id_token>
```

There are no demo/synthetic MSME endpoints — every profile is a real
authenticated user's own submission (Part 1/21).

---

## Health

### `GET /api/health`
```json
{ "status": "ok", "version": "3.0.0" }
```

---

## Auth

### `POST /api/auth/sync`
Create or upsert the Firestore User document after Firebase signup/login. No token required.

**Request** `{ "firebase_uid": "abc123", "name": "...", "email": "..." }`
**Response 200** `{ "id": "...", "firebase_uid": "...", "name": "...", "email": "...", "has_linked_account": false }`

---

## MSME KYC profile

### `POST /api/msme/profile`
Step 1 of KYC ("Complete Your MSME Profile"): validate → persist → compute an initial
CreditDNA assessment from self-reported data (evidence confidence starts Low; it rises as
documents are uploaded/verified). Re-callable — updates the caller's existing profile in
place rather than creating a duplicate. Request body: `MSMEProfileIn` (see
`frontend/src/lib/types.ts::MSMEProfileForm` for the exact field list — business/identity,
financial, operational, compliance/credit). Response: `AssessmentResponse` (same shape as
`GET /api/msme/dashboard` below).

### `GET /api/msme/dashboard`
The current user's linked MSME, fully assessed.

### `GET /api/msme/{msme_id}`
Any MSME profile by id (requires auth; not restricted to the caller's own linked profile).

**`AssessmentResponse` shape**
```json
{
  "msme_id": "user_7716a3c986d0",
  "business_name": "Greenleaf Organic Foods",
  "creditdna_score": 82.4,
  "risk_probability": 0.018,
  "model": "xgboost",
  "dimensions": {
    "revenue_stability": {
      "score": 86.0, "label": "Revenue Stability", "explanation": "...",
      "indicators": { "...": "..." },
      "evidence": [{ "document_type": "bank_statement", "status": "verified" }],
      "confidence": "High"
    },
    "cash_flow_health": { "...": "..." },
    "debt_pressure": { "...": "..." },
    "payment_discipline": { "...": "..." },
    "customer_stability": { "...": "..." }
  },
  "positive_factors": [{ "text": "Healthy operating cash-flow margin of 30%", "value": 0.3 }],
  "risk_factors": [],
  "ml_factors": [{ "label": "Loan term", "direction": "decreases_risk", "magnitude": 1.7 }],
  "msme_profile": { "pan_masked": "ABCDE****F", "...": "the rest of the submitted profile" },
  "computed_at": "2026-09-25T10:00:00Z"
}
```

---

## CreditDNA / ML debug hooks

### `POST /api/creditdna/predict`
Standalone ML risk prediction for a given `MSMEProfileIn` body (no persistence).

### `POST /api/creditdna/score`
Standalone CreditDNA dimension scoring for a given `MSMEProfileIn` body (no persistence).

### `GET /api/creditdna/explanation/{msme_id}`
Positive/risk/ML factors + dimensions for a stored MSME, without the full profile echo.

---

## KYC (Part 4/5/6/7/14/15)

### `GET /api/kyc/status`
Never 400s (polled before a profile even exists, to route onboarding). Returns
`KYCStatusOut`: `profile_completed`, `phone_verified`, document counts, `documents_complete`,
`overall_complete`, `next_step` (`profile` | `documents` | `phone_verification` |
`dashboard`), and the full document `checklist`.

### `GET /api/kyc/documents`
Just the document checklist (`DocumentChecklistItem[]`) for the caller's MSME — every
applicable document type (required ones depend on what the MSME reported: GST documents
only if it has a GSTIN, loan documents only if it reports existing debt — Part 5), its
upload/verification status, confidence, and any issues detected.

### `POST /api/kyc/documents/upload`
Multipart: `document_type` (form field) + `file` (PDF/JPG/PNG, max 10MB). Runs the full
pipeline: validate → upload to Firebase Storage → Gemini OCR/NLP extraction → Gemini
authenticity-risk assessment → persist → recompute the MSME's CreditDNA evidence/confidence
and Digital Twin. Can take 10–60s (two sequential Gemini calls) — the frontend uses a
120s timeout for this call specifically.

Response `DocumentUploadResult`:
```json
{
  "doc_id": "a1b2c3d4e5f6a7b8",
  "document_type": "pan_card",
  "label": "PAN Card",
  "upload_status": "uploaded",
  "verification_status": "low_risk",
  "extraction_available": true,
  "fields": [
    { "field": "holder_name", "value": "RAVI KUMAR SHARMA", "confidence": 1.0, "source": "test_pan.png" },
    { "field": "pan_number", "value": "ABCDE1234F", "confidence": 1.0, "source": "test_pan.png" }
  ],
  "extraction_notes": "",
  "authenticity": {
    "risk_level": "LOW_RISK",
    "confidence": 0.9,
    "detected_signals": [],
    "supporting_evidence": ["PAN format valid", "Name consistent with other documents on file"],
    "fields_requiring_review": [],
    "reason": null
  }
}
```
`verification_status` is one of `low_risk` | `medium_risk` | `high_risk` |
`requires_human_review` — a risk *assessment*, never a genuine/fake verdict (Part 14).
If Gemini is unavailable (bad key, quota, network), `extraction_available` is `false` and
`authenticity.risk_level` is `REQUIRES_HUMAN_REVIEW` — never fabricated data.

### `DELETE /api/kyc/documents/{doc_id}`
Removes a document (to allow re-upload) and recomputes the MSME's assessment.

### `POST /api/kyc/phone-verified`
Called by the frontend after Firebase's own client-side phone-OTP flow
(`RecaptchaVerifier` + `PhoneAuthProvider` + `linkWithCredential`) has already succeeded.
This endpoint never sees or stores an OTP — only a status flag + masked phone number.
**Request** `{ "phone_number_masked": "+91******3210" }`

---

## Digital Twin (Part 9)

### `GET /api/digital-twin`
Returns `DigitalTwinOut`, cached on the MSME's document and recomputed after every profile
submission, document upload/delete, and phone verification:

```json
{
  "economic_activity_graph": [
    { "from": "business", "to": "bank_accounts", "via": "transactions", "evidence_doc_types": ["bank_statement"], "status": "connected" },
    { "from": "business", "to": "gst", "via": "reported_turnover", "evidence_doc_types": ["gst_certificate", "gst_returns"], "status": "not_connected" }
  ],
  "evidence_reconciliation": {
    "sources": [{ "source": "Self-reported (onboarding)", "value": 6000000.0 }, { "source": "Bank Statement (credits)", "value": 5800000.0 }],
    "consistency_pct": 96.7, "variance_pct": 3.3,
    "note": "Figures are closely consistent across sources — normal reporting variation."
  },
  "data_contradictions": [{ "type": "name_mismatch", "description": "Potential Data Inconsistency: ...", "severity": "medium" }],
  "business_health": { "score": 82.4, "label": "Strong" },
  "evidence_confidence": { "score": 67.5, "label": "Medium", "completeness_pct": 50.0 },
  "financing_capacity": {
    "sustainable_monthly_capacity": 65000.0, "estimated_principal_capacity": 2793506.0,
    "requested_amount": 1000000.0, "within_estimated_capacity": true,
    "disclaimer": "This is an analytical estimate based on reported cash flow, not a loan offer, approval, or guarantee."
  },
  "sector_note": "Retail businesses typically see broad customer bases; high customer concentration is a stronger-than-usual risk signal here."
}
```
`data_contradictions` surfaces "Potential Data Inconsistency", never "Fraud Detected" — see
`docs/CREDITDNA_MSME.md`.

---

## Stress Test (internal — not linked from the primary UI, Part 10)

### `GET /api/stress-test/scenarios`
### `POST /api/stress-test`
Unchanged from the MSME conversion — see git history / `backend/app/services/stress_testing.py`.

## ML model info (internal — not linked from the primary UI, Part 11)

### `GET /api/ml/model-info` / `GET /api/ml/metrics`
Unchanged — see `docs/ML_MODEL.md`.

---

## Error Responses

| Status | When |
|--------|------|
| 401 | Missing or invalid Firebase token |
| 400 | No MSME profile linked / unknown document or stress-test type |
| 404 | User, MSME profile, or document not found |
| 422 | Request body validation error |
| 503 | Firebase Storage unavailable (e.g. bucket not created yet) / no trained model found |
| 500 | Internal server error |

```json
{ "detail": "Error description" }
```
