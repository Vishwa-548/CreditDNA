"""GET /api/ml/* — ML model transparency/admin endpoints (Part 23). Values are
read straight from ml/models/model_metadata.json, written by ml/train.py —
never hard-coded."""
from typing import Dict

from fastapi import APIRouter, HTTPException

from app import schemas
from app.services import ml_service

router = APIRouter(prefix="/api/ml", tags=["ml-admin"])


@router.get("/model-info", response_model=schemas.ModelInfoOut)
def model_info():
    meta = ml_service.get_model_metadata()
    if not meta:
        raise HTTPException(status_code=503, detail="No trained model found — run `python ml/train.py`.")
    return meta


@router.get("/metrics", response_model=Dict[str, schemas.ModelMetricsOut])
def model_metrics():
    meta = ml_service.get_model_metadata()
    if not meta:
        raise HTTPException(status_code=503, detail="No trained model found — run `python ml/train.py`.")
    return meta.get("results", {})
