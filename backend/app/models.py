"""Data models and helper classes for Firestore collections in CreditDNA (MSME)."""
from typing import Optional, Dict, Any, List
from datetime import datetime


class User:
    """Represents a document in the 'users' Firestore collection."""
    def __init__(
        self,
        firebase_uid: str,
        name: str,
        email: str,
        id: Optional[str] = None,
        linked_msme_id: Optional[str] = None,
        created_at: Optional[Any] = None,
        **kwargs
    ):
        self.id = id or firebase_uid
        self.firebase_uid = firebase_uid
        self.name = name
        self.email = email
        self.linked_msme_id = linked_msme_id
        self.created_at = created_at or datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "userId": self.firebase_uid,
            "firebase_uid": self.firebase_uid,
            "name": self.name,
            "email": self.email,
            "linked_msme_id": self.linked_msme_id,
            "created_at": self.created_at.isoformat() if hasattr(self.created_at, "isoformat") else self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], doc_id: Optional[str] = None) -> "User":
        uid = data.get("userId") or data.get("firebase_uid") or doc_id
        return cls(
            id=doc_id or uid,
            firebase_uid=uid,
            name=data.get("name", ""),
            email=data.get("email", ""),
            linked_msme_id=data.get("linked_msme_id"),
            created_at=data.get("created_at"),
        )


class MSMEProfile:
    """Raw MSME KYC + onboarding data — business/identity, financial,
    operational, compliance/credit fields. None of these fields come from
    SBAnational.csv; they are the application-level alternative-indicator
    layer. `business_age_years` is derived server-side from
    `business_start_date` at submission time (never asked of the user
    directly), kept here so the existing, tested scoring formulas
    (creditdna_scoring.py) don't need to change."""
    def __init__(
        self,
        business_name: str = "",
        business_type: str = "",
        industry: str = "",
        business_registration_number: str = "",
        gstin: Optional[str] = None,
        pan: str = "",
        address_line: str = "",
        city: str = "",
        state: str = "",
        pincode: str = "",
        business_start_date: str = "",
        business_age_years: float = 0.0,
        employee_count: int = 0,
        monthly_revenue: float = 0.0,
        monthly_expenses: float = 0.0,
        cash_reserves: float = 0.0,
        revenue_growth_rate: float = 0.0,
        existing_debt: float = 0.0,
        monthly_debt_payment: float = 0.0,
        requested_loan_amount: float = 0.0,
        loan_term_months: int = 60,
        loan_purpose: str = "",
        supplier_payment_rate: float = 1.0,
        customer_retention_rate: float = 1.0,
        customer_concentration: float = 0.0,
        monthly_transactions: int = 0,
        digital_transaction_ratio: float = 0.0,
        inventory_turnover: float = 0.0,
        compliance_status: str = "compliant",
        previous_loan_history: bool = False,
        previous_default_history: bool = False,
        collateral_availability: bool = False,
        **kwargs
    ):
        self.business_name = business_name
        self.business_type = business_type
        self.industry = industry
        self.business_registration_number = business_registration_number
        self.gstin = gstin
        self.pan = pan
        self.address_line = address_line
        self.city = city
        self.state = state
        self.pincode = pincode
        self.business_start_date = business_start_date
        self.business_age_years = business_age_years
        self.employee_count = employee_count
        self.monthly_revenue = monthly_revenue
        self.monthly_expenses = monthly_expenses
        self.cash_reserves = cash_reserves
        self.revenue_growth_rate = revenue_growth_rate
        self.existing_debt = existing_debt
        self.monthly_debt_payment = monthly_debt_payment
        self.requested_loan_amount = requested_loan_amount
        self.loan_term_months = loan_term_months
        self.loan_purpose = loan_purpose
        self.supplier_payment_rate = supplier_payment_rate
        self.customer_retention_rate = customer_retention_rate
        self.customer_concentration = customer_concentration
        self.monthly_transactions = monthly_transactions
        self.digital_transaction_ratio = digital_transaction_ratio
        self.inventory_turnover = inventory_turnover
        self.compliance_status = compliance_status
        self.previous_loan_history = previous_loan_history
        self.previous_default_history = previous_default_history
        self.collateral_availability = collateral_availability

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MSMEProfile":
        return cls(**{k: v for k, v in data.items() if not k.startswith("_")})


class CreditDNAScore:
    """The six CreditDNA dimensions (each a dict: score/label/explanation/
    indicators/evidence/confidence) plus the overall weighted score."""
    def __init__(
        self,
        overall_score: float = 0.0,
        dimensions: Optional[Dict[str, Any]] = None,
        computed_at: Optional[Any] = None,
        **kwargs
    ):
        self.overall_score = overall_score
        self.dimensions = dimensions or {}
        self.computed_at = computed_at or datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": self.overall_score,
            "dimensions": self.dimensions,
            "computed_at": self.computed_at.isoformat() if hasattr(self.computed_at, "isoformat") else self.computed_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreditDNAScore":
        return cls(**data)


class MLAssessment:
    """The ML default-risk model's prediction for this MSME — kept conceptually
    separate from the CreditDNA score."""
    def __init__(
        self,
        risk_probability: Optional[float] = None,
        model: Optional[str] = None,
        ml_factors: Optional[List[Dict[str, Any]]] = None,
        computed_at: Optional[Any] = None,
        **kwargs
    ):
        self.risk_probability = risk_probability
        self.model = model
        self.ml_factors = ml_factors or []
        self.computed_at = computed_at or datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_probability": self.risk_probability,
            "model": self.model,
            "ml_factors": self.ml_factors,
            "computed_at": self.computed_at.isoformat() if hasattr(self.computed_at, "isoformat") else self.computed_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MLAssessment":
        return cls(**data)


class MSMEDocument:
    """Represents a document in the 'msme_documents' Firestore collection —
    the evidence vault entry (Part 9D): metadata + hash + extraction +
    authenticity result. The file content itself is stored directly on this
    record as base64 (content_base64) — no Firebase Storage / Cloud Storage
    bucket is used anywhere in this flow."""
    def __init__(
        self,
        id: str,
        msme_id: str,
        document_type: str,
        content_base64: str = "",
        file_hash: str = "",
        filename: str = "",
        size_bytes: int = 0,
        upload_status: str = "uploaded",
        verification_status: str = "pending",
        confidence: Optional[float] = None,
        extraction: Optional[Dict[str, Any]] = None,
        authenticity: Optional[Dict[str, Any]] = None,
        issues_detected: Optional[List[str]] = None,
        uploaded_at: Optional[Any] = None,
        **kwargs
    ):
        self.id = id
        self.msme_id = msme_id
        self.document_type = document_type
        self.content_base64 = content_base64
        self.file_hash = file_hash
        self.filename = filename
        self.size_bytes = size_bytes
        self.upload_status = upload_status
        self.verification_status = verification_status
        self.confidence = confidence
        self.extraction = extraction or {}
        self.authenticity = authenticity or {}
        self.issues_detected = issues_detected or []
        self.uploaded_at = uploaded_at or datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "msme_id": self.msme_id,
            "document_type": self.document_type,
            "content_base64": self.content_base64,
            "file_hash": self.file_hash,
            "filename": self.filename,
            "size_bytes": self.size_bytes,
            "upload_status": self.upload_status,
            "verification_status": self.verification_status,
            "confidence": self.confidence,
            "extraction": self.extraction,
            "authenticity": self.authenticity,
            "issues_detected": self.issues_detected,
            "uploaded_at": self.uploaded_at.isoformat() if hasattr(self.uploaded_at, "isoformat") else self.uploaded_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], doc_id: Optional[str] = None) -> "MSMEDocument":
        return cls(id=data.get("id") or doc_id, **{k: v for k, v in data.items() if k != "id"})


class MSMEAccount:
    """Top-level Firestore document in 'msme_profiles': one MSME's KYC +
    onboarding data, KYC status, computed CreditDNA + ML assessment, and
    cached Digital Twin results."""
    def __init__(
        self,
        id: str,
        msme_profile: Optional[MSMEProfile] = None,
        creditdna: Optional[CreditDNAScore] = None,
        ml_assessment: Optional[MLAssessment] = None,
        positive_factors: Optional[List[Dict[str, Any]]] = None,
        risk_factors: Optional[List[Dict[str, Any]]] = None,
        kyc_status: Optional[Dict[str, Any]] = None,
        digital_twin: Optional[Dict[str, Any]] = None,
        stress_test_history: Optional[List[Dict[str, Any]]] = None,
        created_at: Optional[Any] = None,
        updated_at: Optional[Any] = None,
        **kwargs
    ):
        self.id = id
        self.msme_profile = msme_profile or MSMEProfile()
        self.creditdna = creditdna or CreditDNAScore()
        self.ml_assessment = ml_assessment or MLAssessment()
        self.positive_factors = positive_factors or []
        self.risk_factors = risk_factors or []
        self.kyc_status = kyc_status or {"profile_completed": False, "email_verified": False, "email_masked": None}
        self.digital_twin = digital_twin or {}
        self.stress_test_history = stress_test_history or []
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "msme_profile": self.msme_profile.to_dict() if hasattr(self.msme_profile, "to_dict") else self.msme_profile,
            "creditdna": self.creditdna.to_dict() if hasattr(self.creditdna, "to_dict") else self.creditdna,
            "ml_assessment": self.ml_assessment.to_dict() if hasattr(self.ml_assessment, "to_dict") else self.ml_assessment,
            "positive_factors": self.positive_factors,
            "risk_factors": self.risk_factors,
            "kyc_status": self.kyc_status,
            "digital_twin": self.digital_twin,
            "stress_test_history": self.stress_test_history,
            "created_at": self.created_at.isoformat() if hasattr(self.created_at, "isoformat") else self.created_at,
            "updated_at": self.updated_at.isoformat() if hasattr(self.updated_at, "isoformat") else self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], doc_id: Optional[str] = None) -> "MSMEAccount":
        acc_id = data.get("id") or doc_id
        profile_data = data.get("msme_profile") or {}
        creditdna_data = data.get("creditdna") or {}
        ml_data = data.get("ml_assessment") or {}

        return cls(
            id=acc_id,
            msme_profile=MSMEProfile.from_dict(profile_data) if isinstance(profile_data, dict) else profile_data,
            creditdna=CreditDNAScore.from_dict(creditdna_data) if isinstance(creditdna_data, dict) else creditdna_data,
            ml_assessment=MLAssessment.from_dict(ml_data) if isinstance(ml_data, dict) else ml_data,
            positive_factors=data.get("positive_factors", []),
            risk_factors=data.get("risk_factors", []),
            kyc_status=data.get("kyc_status"),
            digital_twin=data.get("digital_twin"),
            stress_test_history=data.get("stress_test_history", []),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )
