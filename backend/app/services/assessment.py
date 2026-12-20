"""
Orchestrates the full MSME assessment pipeline: validate -> feature engineer
-> ML predict -> CreditDNA score -> attach evidence/confidence -> explain.
Routes call this single entry point rather than re-implementing the flow.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from . import ml_service
from .creditdna_explain import build_factors
from .creditdna_scoring import compute_creditdna_dimensions, compute_creditdna_score, attach_evidence


def run_assessment(profile: Dict[str, Any], checklist: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    dimensions = compute_creditdna_dimensions(profile)
    overall_score = compute_creditdna_score(dimensions)
    dimensions = attach_evidence(dimensions, checklist)

    ml_result = ml_service.predict_default_risk(profile)
    ml_factors = ml_service.get_ml_factors_from_result(ml_result)

    factors = build_factors(profile)

    return {
        "creditdna": {
            "overall_score": overall_score,
            "dimensions": dimensions,
            "computed_at": datetime.utcnow(),
        },
        "ml_assessment": {
            "risk_probability": ml_result.get("risk_probability"),
            "model": ml_result.get("model"),
            "ml_factors": ml_factors,
            "computed_at": datetime.utcnow(),
        },
        "positive_factors": factors["positive_factors"],
        "risk_factors": factors["risk_factors"],
    }
