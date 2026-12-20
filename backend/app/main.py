"""FastAPI application entry point."""
import sys, os

# Add project root and ml/ to Python path so routes can import ml as module or package
ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
ML_PATH = os.path.join(ROOT_PATH, "ml")
if ROOT_PATH not in sys.path:
    sys.path.insert(0, ROOT_PATH)
if ML_PATH not in sys.path:
    sys.path.insert(0, ML_PATH)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.firebase import _init_firebase
from app.routes import auth, msme, kyc, digital_twin, stress_test, ml_admin
from app.schemas import HealthResponse

# Initialize Firebase on startup
_init_firebase()

app = FastAPI(
    title="CreditDNA API",
    description="Explainable Alternative Credit Intelligence Framework for MSMEs",
    version="3.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers. stress_test and ml_admin are kept working but are not
# linked from the primary frontend nav (Part 10/11) -- internal/dev use only.
app.include_router(auth.router)
app.include_router(msme.router)
app.include_router(kyc.router)
app.include_router(digital_twin.router)
app.include_router(stress_test.router)
app.include_router(ml_admin.router)


@app.get("/api/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", version="3.0.0")
