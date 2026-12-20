"""Shared helpers used across msme/kyc/digital-twin routes."""
from typing import Any, Dict, List

from fastapi import HTTPException, status

from app import models
from app.services.assessment import run_assessment
from app.services.digital_twin import build_digital_twin
from app.services.kyc_service import build_document_checklist


def get_linked_msme_account(current_user: models.User, db) -> models.MSMEAccount:
    """Return the MSMEAccount linked to the user or raise 400."""
    msme_id = current_user.linked_msme_id
    if not msme_id:
        user_doc = db.collection("users").document(current_user.firebase_uid).get()
        if user_doc.exists:
            msme_id = user_doc.to_dict().get("linked_msme_id")

    if not msme_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No MSME profile linked. Please complete onboarding first.",
        )

    msme_doc = db.collection("msme_profiles").document(msme_id).get()
    if not msme_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Linked MSME profile '{msme_id}' not found.",
        )

    return models.MSMEAccount.from_dict(msme_doc.to_dict(), doc_id=msme_id)


def list_msme_documents(db, msme_id: str) -> List[Dict[str, Any]]:
    """All uploaded document records for an MSME, as plain dicts (id included).
    Strips the base64 file content — every caller here only needs
    metadata/extraction/authenticity, never the raw bytes."""
    docs = db.collection("msme_documents").where("msme_id", "==", msme_id).stream()
    results = []
    for d in docs:
        data = d.to_dict()
        data.pop("content_base64", None)
        results.append(data)
    return results


def recompute_and_persist(db, account: models.MSMEAccount) -> models.MSMEAccount:
    """Recompute CreditDNA (with evidence/confidence) + ML assessment +
    Digital Twin from the account's current profile and uploaded documents,
    and persist the result. Called after profile submission, a document
    upload, and phone verification — every event that could change the
    evidence picture."""
    profile_dict = account.msme_profile.to_dict()
    documents = list_msme_documents(db, account.id)
    checklist = build_document_checklist(profile_dict, documents)

    result = run_assessment(profile_dict, checklist)
    account.creditdna = models.CreditDNAScore.from_dict(result["creditdna"])
    account.ml_assessment = models.MLAssessment.from_dict(result["ml_assessment"])
    account.positive_factors = result["positive_factors"]
    account.risk_factors = result["risk_factors"]
    account.digital_twin = build_digital_twin(profile_dict, account.creditdna.overall_score, checklist, documents)

    db.collection("msme_profiles").document(account.id).set(account.to_dict(), merge=True)
    return account
