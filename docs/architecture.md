# CreditDNA — Architecture Overview

CreditDNA is a full-stack app that builds a transparent **Alternative MSME Credit
Intelligence** profile: KYC + document intelligence + verified financial data + a Digital
Twin, producing an explainable CreditDNA score, a separate ML default-risk estimate, and a
Business Health / Evidence Confidence / Financing Capacity view — never a loan
approve/reject decision. See `docs/CREDITDNA_MSME.md` for the framework, `docs/ML_MODEL.md`
for the ML model, `docs/DATASET.md` for the training data.

## System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                          Browser (React)                         │
│  Login → MSMEProfilePage → DocumentUploadPage → PhoneVerification │
│    → Dashboard ↘ DigitalTwinPage ↘ AssessmentPage                 │
│  (StressTestPage / ModelInfoPage exist but aren't in primary nav)│
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTPS  (Firebase ID Token in Authorization header)
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend (:8000)                       │
│  /api/auth/sync         /api/msme/profile    /api/msme/dashboard │
│  /api/msme/{id}         /api/creditdna/*                          │
│  /api/kyc/status        /api/kyc/documents(/upload)               │
│  /api/kyc/phone-verified                                          │
│  /api/digital-twin                                                 │
│  /api/stress-test*      /api/ml/*            /api/health          │
│                                                                   │
│  firebase-admin (token verification, Firestore + Storage client) │
└───────────────────────────────────────────────────────────────┬──┘
                                                                │
              ┌─────────────────────────────────────────────────┘
              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Cloud Firestore Database                    │
│  users/            → { firebase_uid, linked_msme_id, ... }      │
│  msme_profiles/     → MSMEAccount: profile + kyc_status +        │
│                        CreditDNA (+evidence/confidence) + ML +   │
│                        digital_twin (cached) + stress_test_history│
│  msme_documents/    → MSMEDocument: storage path + hash +        │
│                        extraction + authenticity + status         │
└─────────────────────────────────────────────────────────────────┘
              ▲                              ▲
              │ writes (firebase-admin)      │ uploads (firebase-admin Storage)
┌─────────────┴──────────────────────────────┴────────────────────┐
│              backend/app/services/  (orchestration)              │
│  feature_engineering.py ─ derived MSME indicators (guarded)     │
│  creditdna_scoring.py ─── 5 dimensions + evidence/confidence    │
│  creditdna_explain.py ─── positive/risk factors from real values│
│  digital_twin.py ───────  activity graph, reconciliation,       │
│                            business truth engine, contradictions │
│  kyc_service.py ────────  required-doc logic, KYC status         │
│  storage_service.py ────  Firebase Storage upload + SHA-256 hash │
│  document_intelligence.py  Gemini OCR/NLP extraction +           │
│                            authenticity-risk assessment          │
│  gemini_client.py ──────  Gemini (google-genai, REST) wrapper,   │
│                            never raises — degrades gracefully    │
│  stress_testing.py ─────  7 MSME scenarios, live recompute (internal)│
│  ml_service.py ────────── loads trained model, predicts, SHAP   │
│  assessment.py ────────── orchestrates CreditDNA + ML + factors │
└──────────────────────────────────────────────┬─────────────────┘
                                               │ uses
                                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                       ML Layer  (ml/)                            │
│  preprocess.py ──────── clean SBAnational.csv, drop leakage      │
│  feature_engineering.py ── dataset features + MSME→SBA mapping   │
│  train.py ────────────── LR / RandomForest / XGBoost + 3-fold CV │
│  models/ ─────────────── best_model.joblib, preprocessor.joblib, │
│                           model_metadata.json                    │
│  llm_client.py ───────── Ollama (local) | Groq | Together AI     │
│                           generate_explanation() — prose only,   │
│                           never computes a number; rule fallback │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                  Firebase Ecosystem                              │
│  - Firebase Authentication (Email/Password, Google, Phone)       │
│  - Cloud Firestore (all application data)                        │
│  - Firebase Storage (uploaded KYC documents)                     │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                  Gemini API (google-genai, REST)                 │
│  Document OCR/NLP extraction + authenticity-risk analysis only — │
│  never used for the CreditDNA score, the ML model, or any number │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow — KYC (Login → Dashboard)

1. **Profile**: `POST /api/msme/profile` validates the onboarding form → computes an
   initial `run_assessment()` (self-reported data, Low evidence confidence) → persists.
2. **Documents**: `POST /api/kyc/documents/upload` (per required/optional document) →
   `storage_service.upload_document()` (Firebase Storage + SHA-256 hash) →
   `document_intelligence.extract_document_fields()` (Gemini multimodal) →
   `document_intelligence.assess_authenticity()` (Gemini, structured data only) → persisted
   to `msme_documents/` → `routes/utils.py::recompute_and_persist()` re-runs the full
   assessment (now with document evidence) and rebuilds the Digital Twin.
3. **Phone**: client-side Firebase Phone Auth (`RecaptchaVerifier` + `PhoneAuthProvider` +
   `linkWithCredential`) → `POST /api/kyc/phone-verified` flips a status flag (no OTP ever
   sent to or stored by the backend).
4. `KYCGate` (frontend) checks `GET /api/kyc/status` on every dashboard-family route and
   redirects to whichever step is incomplete — the dashboard is unreachable until all three
   are done.

## Division of responsibility: CreditDNA vs. ML vs. Digital Twin vs. LLM/Gemini

| Task | Who does it |
|------|-------------|
| CreditDNA dimension scores (0–100) | `creditdna_scoring.py` — deterministic formulae, same input → same output |
| Dimension evidence/confidence | `creditdna_scoring.attach_evidence()` — additive, never changes the score |
| Default-risk probability | `ml_service.py` — real model trained on SBAnational.csv |
| Document OCR/NLP extraction | `document_intelligence.extract_document_fields()` — Gemini multimodal, per-field confidence |
| Document authenticity-risk signals | `document_intelligence.assess_authenticity()` — Gemini, analysis only, never a genuine/fake verdict |
| Economic activity graph / reconciliation / contradictions / financing capacity | `digital_twin.py` — deterministic, computed from real profile + document data |
| Which factors drove the assessment | `creditdna_explain.py` (rule-based, real values) + `ml_service.get_ml_factors()` (SHAP) |
| Stress simulation (internal) | `stress_testing.py` — deterministic perturbation + recompute |
| Plain-English sentence for a stress result | `llm_client.generate_explanation()` via Ollama/Groq/Together — never computes numbers, has a rule-based fallback |

## Auth architecture

- Firebase handles credentials, sessions, and token issuance (Email/Password, Google, and
  Phone — phone is *linked* to the existing account during KYC, not a separate sign-in).
- Every backend API call except `/api/health` and `/api/auth/sync` requires a valid Firebase
  ID token (`app/dependencies.py::get_current_user`).
- `firebase-admin` verifies the token server-side.
- Firestore `users/{firebase_uid}` maps to `linked_msme_id`, the user's MSME profile
  document in `msme_profiles/`.

## Known operational gotcha: gRPC on Windows

`google-cloud-firestore`'s default gRPC transport has a documented hang bug on some Windows
network configurations (its bundled `c-ares` DNS resolver behaves differently from the OS
resolver) — symptom: every Firestore call hangs indefinitely while plain HTTPS
(`requests`/`curl`, even reaching `firestore.googleapis.com` directly) works fine.
`app/firebase.py` sets `GRPC_DNS_RESOLVER=native` before any grpc-using import to avoid this
class of hang. Gemini (`google-genai`) deliberately uses a REST-only client for the same
reason — no gRPC dependency at all.

## LLM swap (stress-test prose only)

Change `LLM_PROVIDER` in `.env` (no code changes required): `ollama` (local, default) |
`groq` | `together`. If the configured provider is unreachable, `llm_client.py` falls back
to a deterministic templated sentence built from the same context. This is unrelated to
Gemini, which is configured separately (`GEMINI_API_KEY`) and used only for document
intelligence.
