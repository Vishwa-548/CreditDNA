"""
Loads the trained SBA loan-risk model + preprocessor and scores MSME
profiles. Kept conceptually separate from CreditDNA (creditdna_scoring.py):
this predicts loan-default risk learned from real historical SBA loans;
CreditDNA is a transparent, deterministic financial/operational profile.
See docs/CREDITDNA_MSME.md.
"""
import json
import os
import sys
from functools import lru_cache
from typing import Any, Dict, Optional

import joblib
import numpy as np

ML_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../ml"))
MODELS_DIR = os.path.join(ML_DIR, "models")
if ML_DIR not in sys.path:
    sys.path.insert(0, ML_DIR)

from feature_engineering import map_msme_to_sba_features, ALL_FEATURES  # noqa: E402


@lru_cache(maxsize=1)
def _load_metadata() -> Dict[str, Any]:
    path = os.path.join(MODELS_DIR, "model_metadata.json")
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_model_and_preprocessor():
    model_path = os.path.join(MODELS_DIR, "best_model.joblib")
    preprocessor_path = os.path.join(MODELS_DIR, "preprocessor.joblib")
    if not os.path.exists(model_path) or not os.path.exists(preprocessor_path):
        return None, None
    return joblib.load(model_path), joblib.load(preprocessor_path)


def get_model_metadata() -> Dict[str, Any]:
    return _load_metadata()


def get_best_model_name() -> Optional[str]:
    meta = _load_metadata()
    return meta.get("best_model")


def predict_default_risk(msme_profile: Dict[str, Any]) -> Dict[str, Any]:
    """Map an MSME onboarding profile to the SBA feature schema and return the
    trained model's predicted probability of default (0-1) plus the raw
    feature row used, so callers/explainers can reuse it."""
    model, preprocessor = _load_model_and_preprocessor()
    sba_features = map_msme_to_sba_features(msme_profile)

    if model is None or preprocessor is None:
        return {
            "risk_probability": None,
            "model": None,
            "sba_features": sba_features,
            "note": "No trained model found — run `python ml/train.py` first.",
        }

    import pandas as pd
    row = pd.DataFrame([[sba_features[f] for f in ALL_FEATURES]], columns=ALL_FEATURES)
    encoded = preprocessor.transform(row)
    proba = float(model.predict_proba(encoded)[0, 1])

    return {
        "risk_probability": round(proba, 4),
        "model": get_best_model_name(),
        "sba_features": sba_features,
        "encoded_features": encoded,
    }


_FRIENDLY_LABELS = {
    "Term": "Loan term", "NoEmp": "Employee count", "CreateJob": "Projected job creation",
    "RetainedJob": "Jobs retained", "GrAppv": "Requested loan amount",
    "SBA_Appv": "Guaranteed loan portion", "ApprovalFY": "Approval year",
    "sba_guarantee_ratio": "Guarantee ratio", "log_loan_amount": "Loan amount (log)",
    "term_years": "Loan term (years)", "NAICS_sector": "Industry sector",
    "State": "Business location", "UrbanRural": "Urban/rural setting",
    "RevLineCr": "Revolving credit line", "LowDoc": "Low-documentation loan",
    "is_new_business": "New business flag", "is_franchise": "Franchise status",
    "same_state": "Lender location match",
}


def _friendly_label(encoded_name: str) -> str:
    # ColumnTransformer output names look like "num__Term" or "cat__NAICS_sector_44"
    base = encoded_name.split("__", 1)[-1]
    for orig in _FRIENDLY_LABELS:
        if base == orig or base.startswith(orig + "_"):
            return _FRIENDLY_LABELS[orig]
    return base


def get_ml_factors_from_result(predict_result: Dict[str, Any], n: int = 3) -> list:
    """Top model-driving factors via SHAP (tree models) or coefficients (linear
    model), reusing an already-computed predict_default_risk() result so the
    model isn't run twice per assessment. Returns [] if unavailable — never
    fabricated."""
    model, preprocessor = _load_model_and_preprocessor()
    if model is None or preprocessor is None:
        return []

    encoded = predict_result.get("encoded_features")
    if encoded is None:
        return []

    try:
        feature_names = preprocessor.get_feature_names_out()
    except Exception:
        feature_names = np.array([f"feature_{i}" for i in range(encoded.shape[1])])

    try:
        import shap
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(encoded)
        vals = shap_values[1][0] if isinstance(shap_values, list) else np.asarray(shap_values)[0]
    except Exception:
        if hasattr(model, "coef_"):
            vals = np.asarray(model.coef_)[0] * np.asarray(encoded.todense() if hasattr(encoded, "todense") else encoded)[0]
        else:
            return []

    idx = np.argsort(np.abs(vals))[::-1][:n]
    return [
        {
            "label": _friendly_label(feature_names[i]),
            "direction": "increases_risk" if vals[i] > 0 else "decreases_risk",
            "magnitude": round(float(abs(vals[i])), 4),
        }
        for i in idx
    ]


def get_ml_factors(msme_profile: Dict[str, Any], n: int = 3) -> list:
    """Standalone convenience wrapper: predict + extract factors in one call.
    Prefer get_ml_factors_from_result() when a predict_default_risk() result
    already exists, to avoid running the model twice."""
    return get_ml_factors_from_result(predict_default_risk(msme_profile), n)
