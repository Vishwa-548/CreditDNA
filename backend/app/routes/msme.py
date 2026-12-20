"""MSME KYC profile + assessment routes. No demo/synthetic MSMEs — every
profile here belongs to a real authenticated user (Part 1/21).

KYC flow: Business Info -> Financial Info -> Review -> Submit, entirely in
Firestore (no Firebase Storage / file upload in this flow). Two Firestore
writes happen on submit:
  1. `msme_profiles/{msme_id}` — the internal scoring-pipeline shape, feeding
     the unchanged CreditDNA/ML pipeline (creditdna_scoring.py, ml_service.py
     etc. are untouched by this flow).
  2. `users/{uid}/kyc/profile` — the raw KYC submission in the exact shape
     requested (businessInformation/financialInformation/kycStatus/updatedAt),
     for direct inspection/audit independent of the scoring pipeline.
"""
import uuid
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from firebase_admin import firestore as fb_firestore

from app.database import get_db
from app.dependencies import get_current_user
from app import models, schemas
from app.routes.utils import get_linked_msme_account, recompute_and_persist
from app.services.security_utils import mask_pan

router = APIRouter(prefix="/api", tags=["msme"])


def _build_scoring_profile(payload: schemas.MSMEProfileIn) -> Dict[str, Any]:
    """Maps the simplified KYC field set to the internal scoring-pipeline
    shape that creditdna_scoring.py / ml_service.py / digital_twin.py expect
    (unchanged since the KYC form redesign). Fields those modules need but
    this simplified form no longer collects (revenue growth, supplier/
    customer/compliance indicators) get documented neutral defaults — never
    presented to the user as real data, only used internally so the scoring
    pipeline keeps producing a result."""
    business_age_years = max(datetime.utcnow().year - payload.year_established, 0)
    return {
        "business_name": payload.business_name,
        "business_type": payload.business_type,
        "industry": payload.industry,
        "business_registration_number": payload.business_registration_number,
        "gstin": payload.gstin,
        "pan": payload.pan,
        "address_line": payload.address_line,
        "city": payload.city,
        "state": payload.state,
        "pincode": payload.pincode,
        "business_start_date": f"{payload.year_established}-01-01",
        "business_age_years": business_age_years,
        "employee_count": payload.employee_count,
        "monthly_revenue": payload.monthly_revenue,
        "monthly_expenses": payload.monthly_expenses,
        "cash_reserves": payload.avg_bank_balance,
        "existing_debt": payload.outstanding_debt,
        "monthly_debt_payment": payload.monthly_emi,
        "requested_loan_amount": payload.requested_loan_amount,
        "loan_term_months": payload.loan_term_months,
        # Neutral defaults — not collected by the simplified KYC form.
        "revenue_growth_rate": 0.0,
        "loan_purpose": "",
        "supplier_payment_rate": 1.0,
        "customer_retention_rate": 0.8,
        "customer_concentration": 0.3,
        "monthly_transactions": 0,
        "digital_transaction_ratio": 0.5,
        "inventory_turnover": 0.0,
        "compliance_status": "compliant",
        "previous_loan_history": payload.existing_loan_amount > 0,
        "previous_default_history": False,
        "collateral_availability": False,
    }


def _build_kyc_document(payload: schemas.MSMEProfileIn) -> Dict[str, Any]:
    """Exact shape persisted at users/{uid}/kyc/profile."""
    return {
        "businessInformation": {
            "businessName": payload.business_name,
            "businessType": payload.business_type,
            "registrationNo": payload.business_registration_number,
            "pan": payload.pan,
            "gstin": payload.gstin,
            "address": payload.address_line,
            "state": payload.state,
            "city": payload.city,
            "pincode": payload.pincode,
            "industry": payload.industry,
            "yearEstablished": payload.year_established,
            "employees": payload.employee_count,
            "ownerName": payload.owner_name,
            "contact": payload.contact_number,
            "email": payload.email,
        },
        "financialInformation": {
            "annualRevenue": payload.annual_revenue,
            "monthlyRevenue": payload.monthly_revenue,
            "monthlyExpenses": payload.monthly_expenses,
            "monthlyProfit": payload.monthly_profit,
            "existingLoan": payload.existing_loan_amount,
            "monthlyEMI": payload.monthly_emi,
            "outstandingDebt": payload.outstanding_debt,
            "avgBankBalance": payload.avg_bank_balance,
            "requestedLoan": payload.requested_loan_amount,
            "tenure": payload.loan_term_months,
        },
        "kycStatus": "completed",
        "updatedAt": fb_firestore.SERVER_TIMESTAMP,
    }


def _to_profile_out(profile: models.MSMEProfile) -> schemas.MSMEProfileOut:
    d = profile.to_dict()
    d["pan_masked"] = mask_pan(d.pop("pan", "") or "")
    return schemas.MSMEProfileOut(**d)


def _to_assessment_response(account: models.MSMEAccount) -> schemas.AssessmentResponse:
    creditdna = account.creditdna
    ml = account.ml_assessment

    computed_at = creditdna.computed_at
    if isinstance(computed_at, str):
        try:
            computed_at = datetime.fromisoformat(computed_at)
        except Exception:
            computed_at = datetime.utcnow()

    return schemas.AssessmentResponse(
        msme_id=account.id,
        business_name=account.msme_profile.business_name,
        creditdna_score=float(creditdna.overall_score),
        risk_probability=ml.risk_probability,
        model=ml.model,
        dimensions=creditdna.dimensions,
        positive_factors=account.positive_factors,
        risk_factors=account.risk_factors,
        ml_factors=ml.ml_factors,
        msme_profile=_to_profile_out(account.msme_profile),
        computed_at=computed_at or datetime.utcnow(),
    )


@router.post("/msme/profile", response_model=schemas.AssessmentResponse)
def submit_msme_profile(
    payload: schemas.MSMEProfileIn,
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    """KYC flow: Business Info -> Financial Info -> Review -> Submit.
    Validates, persists to Firestore (both users/{uid}/kyc/profile and the
    scoring-pipeline's msme_profiles/{id}), computes the CreditDNA
    assessment, marks KYC completed, and returns the assessment for an
    immediate redirect to the dashboard. Re-callable: if the user already has
    a profile, this updates it in place rather than creating a second one."""
    scoring_profile = _build_scoring_profile(payload)

    existing_msme_id = current_user.linked_msme_id
    msme_id = existing_msme_id or f"user_{uuid.uuid4().hex[:12]}"

    kyc_status = {"profile_completed": True, "email_verified": False, "email_masked": None}
    if existing_msme_id:
        existing_doc = db.collection("msme_profiles").document(existing_msme_id).get()
        if existing_doc.exists:
            existing = models.MSMEAccount.from_dict(existing_doc.to_dict(), doc_id=existing_msme_id)
            kyc_status["email_verified"] = existing.kyc_status.get("email_verified", False)
            kyc_status["email_masked"] = existing.kyc_status.get("email_masked")

    account = models.MSMEAccount(
        id=msme_id,
        msme_profile=models.MSMEProfile.from_dict(scoring_profile),
        kyc_status=kyc_status,
    )
    account = recompute_and_persist(db, account)

    db.collection("users").document(current_user.firebase_uid).set({
        "userId": current_user.firebase_uid,
        "firebase_uid": current_user.firebase_uid,
        "name": current_user.name,
        "email": current_user.email,
        "linked_msme_id": msme_id,
        "linked_at": datetime.utcnow().isoformat(),
    }, merge=True)

    # Raw KYC submission, in the exact requested shape — independent of the
    # scoring pipeline's own storage.
    (
        db.collection("users").document(current_user.firebase_uid)
        .collection("kyc").document("profile")
        .set(_build_kyc_document(payload))
    )

    return _to_assessment_response(account)


@router.get("/msme/dashboard", response_model=schemas.AssessmentResponse)
def get_dashboard(
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    account = get_linked_msme_account(current_user, db)
    return _to_assessment_response(account)


@router.get("/msme/{msme_id}", response_model=schemas.AssessmentResponse)
def get_msme(
    msme_id: str,
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    doc = db.collection("msme_profiles").document(msme_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="MSME profile not found")
    account = models.MSMEAccount.from_dict(doc.to_dict(), doc_id=msme_id)
    return _to_assessment_response(account)


@router.get("/creditdna/explanation/{msme_id}")
def get_explanation(
    msme_id: str,
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    doc = db.collection("msme_profiles").document(msme_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="MSME profile not found")
    account = models.MSMEAccount.from_dict(doc.to_dict(), doc_id=msme_id)
    return {
        "msme_id": msme_id,
        "creditdna_score": account.creditdna.overall_score,
        "risk_probability": account.ml_assessment.risk_probability,
        "model": account.ml_assessment.model,
        "ml_factors": account.ml_assessment.ml_factors,
        "positive_factors": account.positive_factors,
        "risk_factors": account.risk_factors,
        "dimensions": account.creditdna.dimensions,
    }


@router.post("/creditdna/predict")
def predict_only(payload: schemas.MSMEProfileIn):
    """Standalone ML risk prediction (internal debugging/testing hook)."""
    from app.services import ml_service
    result = ml_service.predict_default_risk(_build_scoring_profile(payload))
    return {
        "risk_probability": result.get("risk_probability"),
        "model": result.get("model"),
        "sba_features": result.get("sba_features"),
    }


@router.post("/creditdna/score")
def score_only(payload: schemas.MSMEProfileIn):
    """Standalone CreditDNA scoring (internal debugging/testing hook)."""
    from app.services.creditdna_scoring import compute_creditdna_dimensions, compute_creditdna_score
    dimensions = compute_creditdna_dimensions(_build_scoring_profile(payload))
    overall = compute_creditdna_score(dimensions)
    return {"overall_score": overall, "dimensions": dimensions}
