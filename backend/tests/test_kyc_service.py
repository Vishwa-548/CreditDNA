from app.services.kyc_service import (
    required_document_types, build_document_checklist, compute_kyc_status,
)

BASE_PROFILE = {"gstin": None, "existing_debt": 0}


def test_required_documents_base_case():
    required = required_document_types(BASE_PROFILE)
    assert "pan_card" in required
    assert "business_registration" in required
    assert "address_proof" in required
    assert "bank_statement" in required
    assert "gst_certificate" not in required
    assert "existing_loan_statement" not in required


def test_required_documents_with_gstin():
    required = required_document_types({"gstin": "27ABCDE1234F1Z5", "existing_debt": 0})
    assert "gst_certificate" in required


def test_existing_loan_statement_always_optional():
    """Never dynamically required, even when the MSME reports existing debt —
    the mandatory KYC flow doesn't gate on document upload at all anymore."""
    required = required_document_types({"gstin": None, "existing_debt": 500000})
    assert "existing_loan_statement" not in required


def test_checklist_reflects_uploaded_docs():
    documents = [
        {"document_type": "pan_card", "upload_status": "uploaded", "verification_status": "low_risk",
         "confidence": 0.9, "issues_detected": [], "id": "d1", "uploaded_at": "2026-01-01"},
    ]
    checklist = build_document_checklist(BASE_PROFILE, documents)
    pan_item = next(c for c in checklist if c["document_type"] == "pan_card")
    assert pan_item["upload_status"] == "uploaded"
    assert pan_item["verification_status"] == "low_risk"
    assert pan_item["required"] is True

    bank_item = next(c for c in checklist if c["document_type"] == "bank_statement")
    assert bank_item["upload_status"] == "not_uploaded"


def test_kyc_status_complete_from_profile_alone():
    """The mandatory gate is Business Info -> Financial Info -> Review ->
    Submit only — no documents, no phone verification required to reach the
    dashboard."""
    checklist = build_document_checklist(BASE_PROFILE, [])
    status = compute_kyc_status(True, False, checklist)
    assert status["documents_complete"] is False  # still computed/reported...
    assert status["overall_complete"] is True      # ...but doesn't gate access
    assert status["next_step"] == "dashboard"


def test_kyc_status_incomplete_without_profile():
    checklist = build_document_checklist(BASE_PROFILE, [])
    status = compute_kyc_status(False, True, checklist)
    assert status["overall_complete"] is False
    assert status["next_step"] == "profile"


def test_kyc_status_next_step_ordering():
    checklist = build_document_checklist(BASE_PROFILE, [])
    assert compute_kyc_status(False, False, checklist)["next_step"] == "profile"
    assert compute_kyc_status(True, False, checklist)["next_step"] == "dashboard"
