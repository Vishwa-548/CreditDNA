from app.services.digital_twin import (
    build_economic_activity_graph, reconcile_turnover, detect_contradictions,
    compute_financing_capacity, compute_evidence_confidence, build_digital_twin,
)

PROFILE = {
    "monthly_revenue": 500000, "monthly_expenses": 350000, "monthly_debt_payment": 20000,
    "requested_loan_amount": 1000000, "loan_term_months": 60, "industry": "retail",
}


def test_graph_edges_not_connected_without_evidence():
    checklist = [{"document_type": "pan_card", "upload_status": "not_uploaded", "verification_status": "not_uploaded"}]
    graph = build_economic_activity_graph(checklist)
    bank_edge = next(e for e in graph if e["to"] == "bank_accounts")
    assert bank_edge["status"] == "not_connected"
    customer_edge = next(e for e in graph if e["to"] == "customers")
    assert customer_edge["status"] == "not_connected"  # no data source exists for this in the catalog


def test_graph_edge_connects_when_verified():
    checklist = [{"document_type": "bank_statement", "upload_status": "uploaded", "verification_status": "low_risk"}]
    graph = build_economic_activity_graph(checklist)
    bank_edge = next(e for e in graph if e["to"] == "bank_accounts")
    assert bank_edge["status"] == "connected"


def test_graph_edge_pending_when_uploaded_but_unverified():
    checklist = [{"document_type": "bank_statement", "upload_status": "uploaded", "verification_status": "requires_human_review"}]
    graph = build_economic_activity_graph(checklist)
    bank_edge = next(e for e in graph if e["to"] == "bank_accounts")
    assert bank_edge["status"] == "pending_verification"


def test_reconcile_turnover_needs_two_sources():
    result = reconcile_turnover(PROFILE, [])
    assert result["consistency_pct"] is None


def test_reconcile_turnover_consistent_sources():
    documents = [{"document_type": "bank_statement", "extraction": {"fields": [{"field": "total_credits", "value": "6,000,000"}]}}]
    result = reconcile_turnover(PROFILE, documents)
    assert result["consistency_pct"] is not None
    assert result["consistency_pct"] > 90


def test_reconcile_turnover_never_says_fraud():
    documents = [{"document_type": "bank_statement", "extraction": {"fields": [{"field": "total_credits", "value": "1,000,000"}]}}]
    result = reconcile_turnover(PROFILE, documents)
    assert "fraud" not in result["note"].lower()


def test_no_contradictions_when_names_match():
    documents = [
        {"document_type": "pan_card", "extraction": {"fields": [{"field": "holder_name", "value": "Ravi Kumar"}]}},
        {"document_type": "bank_statement", "extraction": {"fields": [{"field": "account_holder_name", "value": "Ravi Kumar"}]}},
    ]
    assert detect_contradictions(documents) == []


def test_contradiction_on_name_mismatch():
    documents = [
        {"document_type": "pan_card", "extraction": {"fields": [{"field": "holder_name", "value": "Ravi Kumar"}]}},
        {"document_type": "business_registration", "extraction": {"fields": [{"field": "business_name", "value": "Totally Unrelated Co"}]}},
    ]
    contradictions = detect_contradictions(documents)
    assert len(contradictions) == 1
    assert "Potential Data Inconsistency" in contradictions[0]["description"]
    assert "fraud" not in contradictions[0]["description"].lower()


def test_financing_capacity_is_labeled_estimate_not_offer():
    result = compute_financing_capacity(PROFILE)
    assert "estimate" in result["disclaimer"].lower()
    assert "not a loan offer" in result["disclaimer"].lower()
    assert result["sustainable_monthly_capacity"] >= 0


def test_evidence_confidence_zero_without_documents():
    checklist = [
        {"document_type": "pan_card", "required": True, "upload_status": "not_uploaded"},
        {"document_type": "bank_statement", "required": True, "upload_status": "not_uploaded"},
    ]
    result = compute_evidence_confidence(checklist, [])
    assert result["completeness_pct"] == 0.0
    assert result["label"] == "Low"


def test_build_digital_twin_returns_all_components():
    checklist = [{"document_type": "pan_card", "required": True, "upload_status": "not_uploaded", "verification_status": "not_uploaded"}]
    twin = build_digital_twin(PROFILE, 70.0, checklist, [])
    assert set(twin.keys()) == {
        "economic_activity_graph", "evidence_reconciliation", "data_contradictions",
        "business_health", "evidence_confidence", "financing_capacity", "sector_note",
    }
    assert twin["business_health"]["score"] == 70.0
