from app.services.creditdna_scoring import compute_creditdna_dimensions, attach_evidence

PROFILE = {
    "business_age_years": 5, "monthly_revenue": 500_000, "monthly_expenses": 350_000,
    "cash_reserves": 900_000, "revenue_growth_rate": 0.08, "existing_debt": 400_000,
    "monthly_debt_payment": 20_000, "supplier_payment_rate": 0.9,
    "customer_retention_rate": 0.75, "customer_concentration": 0.3,
    "monthly_transactions": 800, "digital_transaction_ratio": 0.6,
    "inventory_turnover": 6.0, "compliance_status": "compliant",
    "previous_default_history": False, "employee_count": 10,
}


def test_low_confidence_without_any_documents():
    dims = attach_evidence(compute_creditdna_dimensions(PROFILE), [])
    assert dims["revenue_stability"]["confidence"] == "Low"
    assert dims["customer_stability"]["confidence"] == "Low"  # no doc type backs this dimension at all


def test_medium_confidence_when_uploaded_not_yet_verified():
    checklist = [{"document_type": "bank_statement", "upload_status": "uploaded", "verification_status": "requires_human_review"}]
    dims = attach_evidence(compute_creditdna_dimensions(PROFILE), checklist)
    assert dims["cash_flow_health"]["confidence"] == "Medium"


def test_high_confidence_when_verified():
    checklist = [{"document_type": "bank_statement", "upload_status": "uploaded", "verification_status": "low_risk"}]
    dims = attach_evidence(compute_creditdna_dimensions(PROFILE), checklist)
    assert dims["cash_flow_health"]["confidence"] == "High"
    evidence = dims["cash_flow_health"]["evidence"]
    bank_entry = next(e for e in evidence if e["document_type"] == "bank_statement")
    assert bank_entry["status"] == "verified"


def test_score_unaffected_by_evidence_attachment():
    dims_raw = compute_creditdna_dimensions(PROFILE)
    dims_with_evidence = attach_evidence(dims_raw, [{"document_type": "bank_statement", "upload_status": "uploaded", "verification_status": "low_risk"}])
    for dim in dims_raw:
        assert dims_raw[dim]["score"] == dims_with_evidence[dim]["score"]
