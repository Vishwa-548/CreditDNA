"""KYC routes (Part 4/5/6): document upload + OCR/authenticity pipeline,
KYC status aggregation, email OTP verification (real-time codes sent via
Resend). Uploaded files are stored directly on their Firestore record
(base64) — no Firebase Storage bucket is used anywhere in this flow."""
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, Form

from app.database import get_db
from app.dependencies import get_current_user
from app import models, schemas
from app.routes.utils import get_linked_msme_account, list_msme_documents, recompute_and_persist
from app.services import document_intelligence, otp_service, storage_service
from app.services.kyc_service import build_document_checklist, compute_kyc_status
from app.services.security_utils import mask_email

router = APIRouter(prefix="/api/kyc", tags=["kyc"])

_RISK_TO_STATUS = {
    "LOW_RISK": "low_risk",
    "MEDIUM_RISK": "medium_risk",
    "HIGH_RISK": "high_risk",
    "REQUIRES_HUMAN_REVIEW": "requires_human_review",
}


@router.get("/status", response_model=schemas.KYCStatusOut)
def get_kyc_status(
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    """Never 400s — this is polled before a profile exists, to route the
    user to the right onboarding step."""
    msme_id = current_user.linked_msme_id
    if not msme_id:
        user_doc = db.collection("users").document(current_user.firebase_uid).get()
        if user_doc.exists:
            msme_id = user_doc.to_dict().get("linked_msme_id")

    if not msme_id:
        return schemas.KYCStatusOut(
            profile_completed=False, email_verified=False,
            documents_required_count=0, documents_uploaded_count=0,
            documents_complete=False, overall_complete=False,
            next_step="profile", checklist=[],
        )

    doc = db.collection("msme_profiles").document(msme_id).get()
    if not doc.exists:
        return schemas.KYCStatusOut(
            profile_completed=False, email_verified=False,
            documents_required_count=0, documents_uploaded_count=0,
            documents_complete=False, overall_complete=False,
            next_step="profile", checklist=[],
        )

    account = models.MSMEAccount.from_dict(doc.to_dict(), doc_id=msme_id)
    documents = list_msme_documents(db, msme_id)
    checklist = build_document_checklist(account.msme_profile.to_dict(), documents)
    status_data = compute_kyc_status(
        account.kyc_status.get("profile_completed", False),
        account.kyc_status.get("email_verified", False),
        checklist,
    )
    return schemas.KYCStatusOut(**status_data, checklist=checklist)


@router.get("/documents", response_model=List[schemas.DocumentChecklistItem])
def list_documents(
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    account = get_linked_msme_account(current_user, db)
    documents = list_msme_documents(db, account.id)
    return build_document_checklist(account.msme_profile.to_dict(), documents)


@router.post("/documents/upload", response_model=schemas.DocumentUploadResponse)
async def upload_document(
    document_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    if document_type not in document_intelligence.DOCUMENT_CATALOG:
        raise HTTPException(status_code=400, detail=f"Unknown document type '{document_type}'")

    account = get_linked_msme_account(current_user, db)

    data = await file.read()
    content_type = file.content_type or "application/octet-stream"

    try:
        upload_result = storage_service.store_document(content_type, data)
    except storage_service.FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    extraction = document_intelligence.extract_document_fields(
        document_type, file.filename or document_type, data, content_type
    )

    existing_docs = list_msme_documents(db, account.id)
    cross_context = [
        {"document_type": d["document_type"], "fields": (d.get("extraction") or {}).get("fields", [])}
        for d in existing_docs
    ]

    authenticity = document_intelligence.assess_authenticity(
        document_type,
        file.filename or document_type,
        extraction,
        {"size_bytes": upload_result["size_bytes"], "file_hash": upload_result["file_hash"]},
        cross_context,
    )

    field_confidences = [f["confidence"] for f in extraction.get("fields", [])]
    doc_confidence = (
        sum(field_confidences) / len(field_confidences) if field_confidences
        else authenticity.get("confidence", 0.0)
    )

    doc_id = uuid.uuid4().hex[:16]
    doc = models.MSMEDocument(
        id=doc_id,
        msme_id=account.id,
        document_type=document_type,
        content_base64=upload_result["content_base64"],
        file_hash=upload_result["file_hash"],
        filename=file.filename or document_type,
        size_bytes=upload_result["size_bytes"],
        upload_status="uploaded",
        verification_status=_RISK_TO_STATUS.get(authenticity["risk_level"], "requires_human_review"),
        confidence=round(doc_confidence, 3),
        extraction=extraction,
        authenticity=authenticity,
        issues_detected=authenticity.get("detected_signals", []),
        uploaded_at=datetime.utcnow(),
    )
    db.collection("msme_documents").document(doc_id).set(doc.to_dict())

    recompute_and_persist(db, account)

    label = document_intelligence.DOCUMENT_CATALOG[document_type]["label"]
    return schemas.DocumentUploadResponse(
        doc_id=doc_id,
        document_type=document_type,
        label=label,
        upload_status="uploaded",
        verification_status=doc.verification_status,
        extraction_available=extraction.get("available", False),
        fields=[schemas.ExtractedField(**f) for f in extraction.get("fields", [])],
        extraction_notes=extraction.get("extraction_notes", "") or extraction.get("error", ""),
        authenticity=schemas.AuthenticityAssessment(**authenticity),
    )


@router.delete("/documents/{doc_id}")
def delete_document(
    doc_id: str,
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    account = get_linked_msme_account(current_user, db)
    doc_ref = db.collection("msme_documents").document(doc_id)
    doc = doc_ref.get()
    if not doc.exists or doc.to_dict().get("msme_id") != account.id:
        raise HTTPException(status_code=404, detail="Document not found")
    doc_ref.delete()
    recompute_and_persist(db, account)
    return {"message": "Document removed"}


@router.post("/email-otp/send")
def send_email_otp(
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    """Generates a real 6-digit code and emails it via Resend to the user's
    own registered email (never a client-supplied address). The code itself
    is never returned here — only a confirmation that it was sent."""
    try:
        otp_service.issue_otp(db, current_user.firebase_uid, current_user.email)
    except otp_service.OTPError as exc:
        status_code = 429 if "wait" in str(exc).lower() else 502
        raise HTTPException(status_code=status_code, detail=str(exc))
    return {"message": f"Verification code sent to {mask_email(current_user.email)}"}


@router.post("/email-otp/verify", response_model=schemas.KYCStatusOut)
def verify_email_otp(
    payload: schemas.EmailOTPVerifyRequest,
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    """Verifies the code against its stored hash (never the raw code) and,
    on success, marks the account's email as verified."""
    try:
        otp_service.verify_otp(db, current_user.firebase_uid, payload.code)
    except otp_service.OTPError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    account = get_linked_msme_account(current_user, db)
    account.kyc_status["email_verified"] = True
    account.kyc_status["email_masked"] = mask_email(current_user.email)
    db.collection("msme_profiles").document(account.id).set(
        {"kyc_status": account.kyc_status}, merge=True
    )

    documents = list_msme_documents(db, account.id)
    checklist = build_document_checklist(account.msme_profile.to_dict(), documents)
    status_data = compute_kyc_status(
        account.kyc_status.get("profile_completed", False),
        account.kyc_status.get("email_verified", False),
        checklist,
    )
    return schemas.KYCStatusOut(**status_data, checklist=checklist)
