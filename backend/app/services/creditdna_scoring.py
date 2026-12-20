"""
CreditDNA scoring engine — the ONLY place dimension weights and formulas live
(Part 11). Five MSME dimensions, each 0-100, combined into one reproducible
overall CreditDNA score. Deterministic: same input -> same output. This is
distinct from the ML default-risk model (services/ml_service.py) — see
docs/CREDITDNA_MSME.md for how the two relate.
"""
from typing import Any, Dict

from .feature_engineering import compute_indicators, _clip
from .kyc_service import TRUSTED_VERIFICATION_STATUSES

# Centralized dimension weights. Must sum to 1.0. Operational Stability was
# removed as a dimension (0.10 weight redistributed evenly, +0.02 each,
# across the remaining five) rather than left at a stale, unused 0.10.
DIMENSION_WEIGHTS = {
    "revenue_stability": 0.22,
    "cash_flow_health": 0.22,
    "debt_pressure": 0.22,
    "payment_discipline": 0.17,
    "customer_stability": 0.17,
}

DIMENSION_LABELS = {
    "revenue_stability": "Revenue Stability",
    "cash_flow_health": "Cash-Flow Health",
    "debt_pressure": "Debt Pressure",
    "payment_discipline": "Payment Discipline",
    "customer_stability": "Customer Stability",
}

_COMPLIANCE_POINTS = {"compliant": 1.0, "minor_issues": 0.5, "non_compliant": 0.0}


def _pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def _revenue_stability(ind: Dict[str, Any]) -> Dict[str, Any]:
    age_score = min(ind["business_age_years"] / 10.0, 1.0) * 40
    growth_score = _clip((ind["revenue_growth_rate"] + 0.3) / 0.6) * 40
    diversification_score = (1 - ind["customer_concentration"]) * 20
    score = round(min(age_score + growth_score + diversification_score, 100), 1)

    explanation = (
        f"{ind['business_age_years']:.1f} years of operating history with "
        f"{_pct(ind['revenue_growth_rate'])} revenue growth and "
        f"{_pct(ind['customer_concentration'])} customer concentration."
    )
    return {
        "score": score, "label": DIMENSION_LABELS["revenue_stability"],
        "explanation": explanation,
        "indicators": {
            "business_age_years": ind["business_age_years"],
            "revenue_growth_rate": ind["revenue_growth_rate"],
            "customer_concentration": ind["customer_concentration"],
        },
    }


def _cash_flow_health(ind: Dict[str, Any]) -> Dict[str, Any]:
    margin_score = _clip((ind["cash_flow_margin"] + 1) / 2) * 70
    reserve_score = min(ind["cash_reserve_months"] / 6.0, 1.0) * 30
    score = round(min(margin_score + reserve_score, 100), 1)

    explanation = (
        f"Operating cash-flow margin of {_pct(ind['cash_flow_margin'])} with "
        f"{ind['cash_reserve_months']:.1f} months of expenses covered by cash reserves."
    )
    return {
        "score": score, "label": DIMENSION_LABELS["cash_flow_health"],
        "explanation": explanation,
        "indicators": {
            "operating_cash_flow": ind["operating_cash_flow"],
            "cash_flow_margin": ind["cash_flow_margin"],
            "cash_reserve_months": ind["cash_reserve_months"],
        },
    }


def _debt_pressure(ind: Dict[str, Any]) -> Dict[str, Any]:
    dsr_score = _clip(1 - ind["debt_service_ratio"] * 2) * 70
    dtr_score = _clip(1 - ind["debt_to_revenue"]) * 30
    score = round(min(dsr_score + dtr_score, 100), 1)

    explanation = (
        f"Debt service consumes {_pct(ind['debt_service_ratio'])} of monthly revenue; "
        f"existing debt is {ind['debt_to_revenue']:.2f}x annual revenue."
    )
    return {
        "score": score, "label": DIMENSION_LABELS["debt_pressure"],
        "explanation": explanation,
        "indicators": {
            "debt_service_ratio": ind["debt_service_ratio"],
            "debt_to_revenue": ind["debt_to_revenue"],
        },
    }


def _payment_discipline(ind: Dict[str, Any]) -> Dict[str, Any]:
    compliance_points = _COMPLIANCE_POINTS.get(str(ind["compliance_status"]), 0.5)
    score = ind["supplier_payment_rate"] * 70 + compliance_points * 30
    if ind["previous_default_history"]:
        score *= 0.5
    score = round(_clip(score, 0, 100), 1)

    explanation = (
        f"Suppliers paid on time {_pct(ind['supplier_payment_rate'])} of the time; "
        f"compliance status: {ind['compliance_status']}"
        + ("; prior default on record." if ind["previous_default_history"] else ".")
    )
    return {
        "score": score, "label": DIMENSION_LABELS["payment_discipline"],
        "explanation": explanation,
        "indicators": {
            "supplier_payment_rate": ind["supplier_payment_rate"],
            "compliance_status": ind["compliance_status"],
            "previous_default_history": ind["previous_default_history"],
        },
    }


def _customer_stability(ind: Dict[str, Any]) -> Dict[str, Any]:
    retention_score = ind["customer_retention_rate"] * 70
    concentration_score = (1 - ind["customer_concentration"]) * 30
    score = round(min(retention_score + concentration_score, 100), 1)

    explanation = (
        f"Customer retention of {_pct(ind['customer_retention_rate'])} with "
        f"{_pct(ind['customer_concentration'])} of revenue concentrated in top customers."
    )
    return {
        "score": score, "label": DIMENSION_LABELS["customer_stability"],
        "explanation": explanation,
        "indicators": {
            "customer_retention_rate": ind["customer_retention_rate"],
            "customer_concentration": ind["customer_concentration"],
        },
    }


_DIMENSION_FNS = {
    "revenue_stability": _revenue_stability,
    "cash_flow_health": _cash_flow_health,
    "debt_pressure": _debt_pressure,
    "payment_discipline": _payment_discipline,
    "customer_stability": _customer_stability,
}


def compute_creditdna_dimensions(profile: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Compute all six CreditDNA dimensions from a raw MSME profile dict."""
    indicators = compute_indicators(profile)
    return {name: fn(indicators) for name, fn in _DIMENSION_FNS.items()}


def compute_creditdna_score(dimensions: Dict[str, Dict[str, Any]]) -> float:
    """Weighted sum of dimension scores -> overall CreditDNA score (0-100)."""
    total = sum(dimensions[dim]["score"] * weight for dim, weight in DIMENSION_WEIGHTS.items())
    return round(total, 1)


# ── Evidence layer (Part 12/13) ─────────────────────────────────────────────
# Which uploaded/verified KYC documents back each dimension. Purely additive —
# does not change the score formulas above, which stay self-reported-input-
# based and already tested. `customer_stability` has no document type in the
# current KYC catalog (no Account Aggregator/CRM integration), so it can only
# ever be "Low" confidence here — consistent with Part 8's "show as Not
# Connected" rather than inventing a data source.
DIMENSION_EVIDENCE_DOC_TYPES: Dict[str, list] = {
    "revenue_stability": ["bank_statement", "gst_returns", "itr"],
    "cash_flow_health": ["bank_statement", "profit_loss_statement"],
    "debt_pressure": ["existing_loan_statement", "repayment_record", "bank_statement"],
    "payment_discipline": ["repayment_record", "bank_statement"],
    "customer_stability": [],
}


def attach_evidence(dimensions: Dict[str, Dict[str, Any]], checklist: list = None) -> Dict[str, Dict[str, Any]]:
    """Attach `evidence` (which KYC documents back this dimension, and their
    status) and `confidence` (High/Medium/Low) to each dimension. High only
    when at least one relevant document has been verified; Medium when
    uploaded but not yet verified; Low when the dimension rests on
    self-reported data only."""
    checklist = checklist or []
    by_type = {c["document_type"]: c for c in checklist}

    result: Dict[str, Dict[str, Any]] = {}
    for dim, data in dimensions.items():
        doc_types = DIMENSION_EVIDENCE_DOC_TYPES.get(dim, [])
        evidence = []
        verified_count = 0
        uploaded_count = 0
        for dt in doc_types:
            c = by_type.get(dt)
            status = "not_available"
            if c and c["upload_status"] == "uploaded":
                uploaded_count += 1
                is_verified = c["verification_status"] in TRUSTED_VERIFICATION_STATUSES
                status = "verified" if is_verified else "pending_verification"
                if is_verified:
                    verified_count += 1
            evidence.append({"document_type": dt, "status": status})

        if not doc_types:
            confidence = "Low"
        elif verified_count > 0:
            confidence = "High"
        elif uploaded_count > 0:
            confidence = "Medium"
        else:
            confidence = "Low"

        result[dim] = {**data, "evidence": evidence, "confidence": confidence}
    return result
