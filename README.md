# CreditDNA — Explainable Alternative Credit Intelligence Framework for MSMEs

**KYC + Document Intelligence + Verified Financial Data + Alternative Data + Digital Twin +
Explainable CreditDNA** — for MSMEs with limited formal credit history.

CreditDNA answers, for every real, authenticated MSME:
1. What do this business's own **financial and operational indicators** say about its
   creditworthiness — six transparent, weighted dimensions, each with an evidence trail and
   a confidence level?
2. Separately, what does a **real ML model** (trained on ~900K historical SBA-guaranteed
   loan outcomes) estimate as default-risk probability?
3. Does the business's own reported figures **reconcile** with what its uploaded documents
   actually show — and what does its **Digital Twin** (economic activity graph, Business
   Health, Evidence Confidence, Financing Capacity) look like?

It does **not** auto-approve or auto-reject a loan, does **not** claim to definitively
verify document authenticity, and does **not** claim its training data represents every
MSME — the lender makes the final call. See
[`docs/CREDITDNA_MSME.md`](docs/CREDITDNA_MSME.md).

There is no demo/synthetic shortcut anywhere in the product — every profile goes through
real Firebase authentication, a real onboarding form, real document upload + OCR (Gemini),
and real Firebase Phone Auth before the dashboard unlocks.

## Architecture

```
LOGIN → MSME PROFILE → DOCUMENT UPLOAD (OCR + authenticity risk) → PHONE OTP → DASHBOARD
                                    │
                    Firebase Auth + Firestore + Storage
                                    │
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
      CreditDNA Engine        ML Risk Model         Digital Twin
   (backend/app/services/)  (trained on SBAnational.csv)  (evidence graph,
    6 dimensions + evidence   LR / RF / XGBoost         reconciliation,
    /confidence                                          business health)
```

See [`docs/architecture.md`](docs/architecture.md) for the full diagram and data flow.

## Quick Start

### 1. Environment Setup
```bash
cp .env.example .env
# Fill in Firebase credentials + GEMINI_API_KEY — see docs/setup.md
```

### 2. Train the ML default-risk model
```bash
cd backend && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt && pip install "pandas>=2.2,<3"
# Place SBAnational.csv at ml/data/SBAnational.csv (git-ignored — see docs/DATASET.md)
python ../ml/train.py
```

### 3. Backend Setup
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173), sign up, and go through the real
onboarding → document upload → phone verification flow.

See [`docs/setup.md`](docs/setup.md) for the complete setup guide (including the Firebase
Console steps for Storage and Phone Auth) and [`docs/demo-script.md`](docs/demo-script.md)
for a live walkthrough script.

## Tech Stack

- **Frontend:** React 18 + TypeScript + Tailwind CSS + Recharts + Firebase Web SDK
- **Backend:** Python 3.11 + FastAPI + Firebase Admin SDK (Firestore, Auth, Storage)
- **Database:** Google Cloud Firestore · **File storage:** Firebase Storage
- **Authentication:** Firebase Authentication (Email/Password, Google, Phone/OTP)
- **Document Intelligence:** Gemini (`google-genai`, REST — no gRPC) for OCR/NLP extraction
  and authenticity-risk assessment
- **ML Engine:** scikit-learn · Random Forest · XGBoost · SHAP, trained on real SBA loan
  data (see [`docs/DATASET.md`](docs/DATASET.md), [`docs/ML_MODEL.md`](docs/ML_MODEL.md))
- **LLM Engine:** Llama 3.1 via Ollama (local) or Groq/Together AI (cloud) — used only to
  phrase one prose sentence for stress-test results, never to compute a number

## Docs

- [`docs/DATASET.md`](docs/DATASET.md) — SBAnational.csv columns, target, cleaning, limitations
- [`docs/ML_MODEL.md`](docs/ML_MODEL.md) — features, model metrics, SHAP, the MSME→SBA translation layer
- [`docs/CREDITDNA_MSME.md`](docs/CREDITDNA_MSME.md) — CreditDNA framework, KYC/document intelligence, Digital Twin, confidence vs. accuracy
- [`docs/architecture.md`](docs/architecture.md) · [`docs/api-reference.md`](docs/api-reference.md) · [`docs/setup.md`](docs/setup.md) · [`docs/demo-script.md`](docs/demo-script.md)
