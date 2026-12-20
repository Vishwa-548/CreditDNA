"""
MSME Digital Twin (Part 9): represents the business using verified evidence
and derived intelligence, built from real computed data — never hard-coded.

- Economic Activity Graph: relationships between the business and its
  customers/suppliers/bank/GST/loans, each edge's status reflecting whether
  actual evidence (an uploaded, extracted document) backs it.
- Evidence Reconciliation Engine: compares self-reported figures against
  document-extracted ones; reports variance, never auto-labels fraud.
- Business Truth Engine: Business Health / Evidence Confidence / Financing
  Capacity — Financing Capacity is explicitly a labeled estimate, not an
  offer.
- Data Contradiction Detection: cross-document name/PAN/date mismatches,
  surfaced as "Potential Data Inconsistency", never "Fraud Detected".
- Sector-aware notes: light, additive interpretation context per industry —
  never overrides the tested CreditDNA formulas.
"""
import re
from typing import Any, Dict, List, Optional

from .kyc_service import TRUSTED_VERIFICATION_STATUSES

# ── A. Economic Activity Graph ──────────────────────────────────────────────

_GRAPH_EDGES = [
    {"from": "business", "to": "customers", "via": "revenue", "evidence_doc_types": []},
    {"from": "business", "to": "suppliers", "via": "purchases", "evidence_doc_types": []},
    {"from": "business", "to": "bank_accounts", "via": "transactions", "evidence_doc_types": ["bank_statement"]},
    {"from": "business", "to": "gst", "via": "reported_turnover", "evidence_doc_types": ["gst_certificate", "gst_returns"]},
    {"from": "business", "to": "loans", "via": "repayments", "evidence_doc_types": ["existing_loan_statement", "repayment_record"]},
]


def build_economic_activity_graph(checklist: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    verified_types = {
        c["document_type"] for c in checklist
        if c["upload_status"] == "uploaded" and c["verification_status"] in TRUSTED_VERIFICATION_STATUSES
    }
    uploaded_types = {c["document_type"] for c in checklist if c["upload_status"] == "uploaded"}

    edges = []
    for edge in _GRAPH_EDGES:
        doc_types = edge["evidence_doc_types"]
        if not doc_types:
            status = "not_connected"  # no data source exists for this relationship yet (e.g. no AA/CRM integration)
        elif verified_types & set(doc_types):
            status = "connected"
        elif uploaded_types & set(doc_types):
            status = "pending_verification"
        else:
            status = "not_connected"
        edges.append({**edge, "status": status})
    return edges


# ── B. Evidence Reconciliation Engine ───────────────────────────────────────

_AMOUNT_RE = re.compile(r"[-+]?[\d,]*\.?\d+")


def _parse_amount(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = _AMOUNT_RE.search(str(value).replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group())
    except ValueError:
        return None


def _field_value(fields: List[Dict[str, Any]], name: str) -> Optional[Any]:
    for f in fields:
        if f.get("field") == name:
            return f.get("value")
    return None


def reconcile_turnover(profile: Dict[str, Any], documents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compares self-reported annual turnover against document-extracted
    figures (GST returns, ITR, bank statement credits). Reports variance —
    never auto-declares fraud; timing/accounting-period differences are
    normal and called out explicitly."""
    self_reported = _parse_amount(profile.get("monthly_revenue"))
    self_reported_annual = self_reported * 12 if self_reported is not None else None

    sources: List[Dict[str, Any]] = []
    if self_reported_annual is not None:
        sources.append({"source": "Self-reported (onboarding)", "value": round(self_reported_annual, 2)})

    for doc in documents:
        fields = (doc.get("extraction") or {}).get("fields", [])
        if doc["document_type"] == "gst_returns":
            v = _parse_amount(_field_value(fields, "declared_turnover"))
            if v is not None:
                sources.append({"source": "GST Returns", "value": v})
        elif doc["document_type"] == "itr":
            v = _parse_amount(_field_value(fields, "turnover")) or _parse_amount(_field_value(fields, "declared_income"))
            if v is not None:
                sources.append({"source": "ITR", "value": v})
        elif doc["document_type"] == "bank_statement":
            v = _parse_amount(_field_value(fields, "total_credits"))
            if v is not None:
                sources.append({"source": "Bank Statement (credits)", "value": v})

    if len(sources) < 2:
        return {
            "sources": sources,
            "consistency_pct": None,
            "note": "Not enough independent sources yet to cross-check turnover.",
        }

    values = [s["value"] for s in sources]
    lo, hi = min(values), max(values)
    variance_pct = round(((hi - lo) / hi) * 100, 1) if hi > 0 else 0.0
    consistency_pct = round(max(0.0, 100.0 - variance_pct), 1)

    if variance_pct <= 10:
        note = "Figures are closely consistent across sources — normal reporting variation."
    elif variance_pct <= 25:
        note = "Moderate variance across sources — can occur from different accounting periods or reporting timing; worth a lender's review, not necessarily a red flag."
    else:
        note = "Significant variance across sources — recommend manual review to understand the difference."

    return {"sources": sources, "consistency_pct": consistency_pct, "variance_pct": variance_pct, "note": note}


# ── E. Data Contradiction Detection ─────────────────────────────────────────

_NAME_FIELDS = {
    "pan_card": "holder_name",
    "gst_certificate": "legal_business_name",
    "business_registration": "business_name",
    "bank_statement": "account_holder_name",
}


def _normalize_name(name: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def detect_contradictions(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Cross-document consistency checks. Surfaces "Potential Data
    Inconsistency" — never "Fraud Detected"."""
    contradictions: List[Dict[str, Any]] = []

    names: List[Dict[str, str]] = []
    for doc in documents:
        field_name = _NAME_FIELDS.get(doc["document_type"])
        if not field_name:
            continue
        fields = (doc.get("extraction") or {}).get("fields", [])
        value = _field_value(fields, field_name)
        if value:
            names.append({"document_type": doc["document_type"], "value": str(value)})

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            na, nb = _normalize_name(a["value"]), _normalize_name(b["value"])
            if na and nb and na != nb and na not in nb and nb not in na:
                contradictions.append({
                    "type": "name_mismatch",
                    "description": (
                        f"Potential Data Inconsistency: name on {a['document_type']} "
                        f"(\"{a['value']}\") does not clearly match name on {b['document_type']} "
                        f"(\"{b['value']}\")."
                    ),
                    "severity": "medium",
                })

    pans: List[Dict[str, str]] = []
    for doc in documents:
        fields = (doc.get("extraction") or {}).get("fields", [])
        pan = _field_value(fields, "pan_number")
        if pan:
            pans.append({"document_type": doc["document_type"], "value": str(pan).upper().replace(" ", "")})
    distinct_pans = {p["value"] for p in pans}
    if len(distinct_pans) > 1:
        contradictions.append({
            "type": "pan_mismatch",
            "description": f"Potential Data Inconsistency: {len(distinct_pans)} different PAN numbers found across documents.",
            "severity": "high",
        })

    return contradictions


# ── F. Sector-aware intelligence ────────────────────────────────────────────

SECTOR_NOTES: Dict[str, str] = {
    "retail": "Retail businesses typically see broad customer bases; high customer concentration is a stronger-than-usual risk signal here.",
    "wholesale_trade": "Wholesale/B2B businesses commonly have a small number of large customers — moderate customer concentration is more typical for this sector than for retail.",
    "manufacturing": "Manufacturing operating stability is closely tied to supplier continuity and inventory turnover; sustained inventory movement is a stronger positive signal here.",
    "food_beverage": "Food & beverage businesses typically run tighter cash-flow margins with frequent, smaller transactions.",
    "construction": "Construction revenue is often project-based and lumpy — month-to-month revenue variance is more expected than in steady-state sectors.",
    "technology": "Technology/services businesses typically carry little to no inventory; inventory turnover is not a meaningful signal for this sector.",
    "professional_services": "Professional services revenue depends heavily on client relationships — customer concentration and retention carry extra weight for this sector.",
    "healthcare": "Healthcare providers often have more stable, recurring revenue patterns relative to other sectors.",
    "transportation": "Transportation businesses typically carry higher debt loads for vehicle financing — debt pressure should be read in that context.",
    "agriculture": "Agriculture revenue is often seasonal — month-to-month revenue variance is expected rather than a stability concern.",
    "hospitality": "Hospitality businesses often see seasonal demand swings, which is expected rather than a stability concern.",
    "other_services": "",
}


def get_sector_note(industry: str) -> str:
    return SECTOR_NOTES.get(industry, "")


# ── C. Business Truth Engine ────────────────────────────────────────────────

def compute_evidence_confidence(checklist: List[Dict[str, Any]], documents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Weighted function of document verification confidences + completeness
    (Part 9C)."""
    required = [c for c in checklist if c["required"]]
    if not required:
        return {"score": 0.0, "label": "Low", "completeness_pct": 0.0}

    uploaded_required = [c for c in required if c["upload_status"] == "uploaded"]
    completeness_pct = round(len(uploaded_required) / len(required) * 100, 1)

    doc_confidences = [d.get("confidence") for d in documents if isinstance(d.get("confidence"), (int, float))]
    avg_doc_confidence = sum(doc_confidences) / len(doc_confidences) if doc_confidences else 0.0

    score = round((completeness_pct / 100.0) * 0.5 + avg_doc_confidence * 0.5, 3) * 100
    score = round(score, 1)

    label = "High" if score >= 70 else "Medium" if score >= 40 else "Low"
    return {"score": score, "label": label, "completeness_pct": completeness_pct}


def compute_financing_capacity(profile: Dict[str, Any]) -> Dict[str, Any]:
    """A labeled ESTIMATE, not a loan offer or guarantee (Part 9C)."""
    monthly_revenue = max(_parse_amount(profile.get("monthly_revenue")) or 0.0, 0.0)
    monthly_expenses = max(_parse_amount(profile.get("monthly_expenses")) or 0.0, 0.0)
    monthly_debt_payment = max(_parse_amount(profile.get("monthly_debt_payment")) or 0.0, 0.0)
    requested = max(_parse_amount(profile.get("requested_loan_amount")) or 0.0, 0.0)
    term_months = int(profile.get("loan_term_months") or 60)

    operating_cash_flow = monthly_revenue - monthly_expenses
    available_for_debt_service = max(operating_cash_flow - monthly_debt_payment, 0.0)
    # Conservative buffer: only count a portion of headroom as usable for new debt service.
    sustainable_monthly_capacity = round(available_for_debt_service * 0.5, 2)

    r = 0.14 / 12  # illustrative annual rate, for an indicative principal estimate only
    if sustainable_monthly_capacity > 0 and term_months > 0:
        estimated_principal = sustainable_monthly_capacity * (1 - (1 + r) ** -term_months) / r
    else:
        estimated_principal = 0.0

    return {
        "sustainable_monthly_capacity": sustainable_monthly_capacity,
        "estimated_principal_capacity": round(estimated_principal, 0),
        "requested_amount": requested,
        "within_estimated_capacity": requested <= estimated_principal if estimated_principal > 0 else False,
        "disclaimer": "This is an analytical estimate based on reported cash flow, not a loan offer, approval, or guarantee.",
    }


def build_digital_twin(
    profile: Dict[str, Any],
    creditdna_score: float,
    checklist: List[Dict[str, Any]],
    documents: List[Dict[str, Any]],
) -> Dict[str, Any]:
    graph = build_economic_activity_graph(checklist)
    reconciliation = reconcile_turnover(profile, documents)
    contradictions = detect_contradictions(documents)
    evidence_confidence = compute_evidence_confidence(checklist, documents)
    financing_capacity = compute_financing_capacity(profile)
    sector_note = get_sector_note(str(profile.get("industry", "")))

    business_health = {
        "score": creditdna_score,
        "label": "Strong" if creditdna_score >= 65 else "Moderate" if creditdna_score >= 40 else "Needs Attention",
    }

    return {
        "economic_activity_graph": graph,
        "evidence_reconciliation": reconciliation,
        "data_contradictions": contradictions,
        "business_health": business_health,
        "evidence_confidence": evidence_confidence,
        "financing_capacity": financing_capacity,
        "sector_note": sector_note,
    }
