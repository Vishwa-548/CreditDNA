# CreditDNA — Setup Guide

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Node.js | 20+ | Frontend development server & build |
| Python | 3.11+ | Backend API, ML models |
| Firebase Account | **Blaze (pay-as-you-go)** | Auth, Firestore, Storage — Phone Auth requires Blaze |
| Gemini API key | — | Document OCR/NLP + authenticity-risk assessment ([aistudio.google.com/apikey](https://aistudio.google.com/apikey)) |
| Ollama (Optional) | 0.1+ | Local Llama 3.1 LLM for stress-test prose (or use free Groq API) |

---

## 1. Firebase Project Setup

1. Go to [Firebase Console](https://console.firebase.google.com/) → **Add project**.
2. **Enable Authentication** → Sign-in method → enable **Email/Password**, **Google**, and
   **Phone**. For Phone Auth in development without incurring SMS charges, add a few
   numbers under "Phone numbers for testing" with a fixed code.
3. **Enable Firestore Database** → Create database.
4. **Enable Storage** → Get started (creates the default bucket — required for KYC document
   upload; without this, document upload returns a clear "Storage unavailable" error rather
   than hanging).
5. **Service Account Key** (backend): Project Settings → Service accounts → Generate new
   private key → save as `backend/firebase-service-account.json` (or set
   `FIREBASE_SERVICE_ACCOUNT_PATH`). This must belong to the **same** project as your web
   app config below — a mismatched service account will authenticate but get permission
   errors on every Firestore/Storage call.
6. **Web App Config** (frontend): Project Settings → Your apps → Web app (`</>`).

---

## 2. Environment Setup

```bash
cp .env.example .env
```

Fill in `.env` at the project root:
```env
# Backend & Firebase Admin
FIREBASE_PROJECT_ID=your-firebase-project-id
FIREBASE_SERVICE_ACCOUNT_PATH=backend/firebase-service-account.json
FIREBASE_STORAGE_BUCKET=your-project-id.firebasestorage.app

# Gemini — document OCR/NLP + authenticity-risk assessment
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-flash-lite-latest

LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

# Frontend (Vite & Firebase Web SDK)
VITE_API_BASE_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=your-api-key
VITE_FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-project-id
VITE_FIREBASE_STORAGE_BUCKET=your-project-id.firebasestorage.app
VITE_FIREBASE_MESSAGING_SENDER_ID=your-messaging-sender-id
VITE_FIREBASE_APP_ID=your-app-id
VITE_FIREBASE_MEASUREMENT_ID=your-measurement-id
```

---

## 3. Backend & ML Setup

```bash
cd backend
python -m venv venv          # if venv/ doesn't already work on your machine
venv\Scripts\activate         # Windows; `source venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
pip install "pandas>=2.2,<3"  # ml/ pipeline needs pandas too (see ml/requirements.txt)
```

### Train the ML default-risk model (once, or whenever SBAnational.csv changes)

```bash
# Place the dataset at ml/data/SBAnational.csv (git-ignored, ~180MB — not committed)
python ml/train.py
```
Trains Logistic Regression, Random Forest, and XGBoost on the real SBA loan dataset and
writes `ml/models/{model}.joblib`, `preprocessor.joblib`, `model_metadata.json`. See
`docs/DATASET.md` and `docs/ML_MODEL.md`. This is separate from — and unrelated to — the
Gemini-based document intelligence pipeline.

### Run the FastAPI backend

```bash
uvicorn app.main:app --reload --port 8000
```

If every Firestore call hangs indefinitely (works fine on other networks): this is a known
gRPC/Windows DNS-resolver issue, already worked around in `app/firebase.py` via
`GRPC_DNS_RESOLVER=native`. If you still see it, check `docs/architecture.md`'s
"Known operational gotcha" section.

---

## 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 5. First run

There's no demo/seed data — every profile is created through the real onboarding flow
(Part 21 explicitly prohibits synthetic data in the normal user flow):

1. Sign up (email/password or Google).
2. **Complete Your MSME Profile** (`/kyc/profile`).
3. **Document Verification** (`/kyc/documents`) — upload the required documents (PAN,
   business registration, address proof, bank statement; GST/loan documents if applicable).
   Each upload runs OCR extraction + an authenticity-risk assessment via Gemini.
4. **Phone Verification** (`/kyc/phone`) — real Firebase Phone Auth.
5. Dashboard unlocks once all three are complete.

---

## 6. Verification & Health Checks

```bash
curl http://localhost:8000/api/health
# → {"status":"ok","version":"3.0.0"}

# ML model info (requires ml/train.py to have been run)
curl http://localhost:8000/api/ml/model-info
```

## 7. Run tests

```bash
cd backend
venv\Scripts\python.exe -m pytest tests/ -q
venv\Scripts\python.exe -m pytest ../ml/test_preprocess.py ../ml/test_feature_engineering.py -q
```
