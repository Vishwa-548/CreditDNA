from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class AuthSyncRequest(BaseModel):
    firebase_uid: str
    name: str
    email: str


class AuthSyncResponse(BaseModel):
    id: Union[str, int]
    firebase_uid: str
    name: str
    email: str
    has_linked_account: bool


# ── MSME KYC onboarding: Business Info → Financial Info → Review → Submit ───
# This is the exact field set collected by the simplified KYC flow. Fields the
# CreditDNA scoring engine still needs (operational/compliance indicators)
# but this form no longer collects are supplied as documented neutral
# defaults in routes/msme.py::_build_scoring_profile — the scoring pipeline
# itself (creditdna_scoring.py etc.) is unchanged.

class MSMEProfileIn(BaseModel):
    # Business Information
    business_name: str = Field(..., min_length=1, max_length=200)
    business_type: str
    business_registration_number: str = Field(..., min_length=1, max_length=64)
    pan: str = Field(..., min_length=10, max_length=10, pattern="^[A-Z]{5}[0-9]{4}[A-Z]$")
    gstin: Optional[str] = Field(None, max_length=15)
    address_line: str = Field(..., min_length=1, max_length=200)
    state: str = Field(..., min_length=1, max_length=100)
    city: str = Field(..., min_length=1, max_length=100)
    pincode: str = Field(..., min_length=4, max_length=10)
    industry: str
    year_established: int = Field(..., ge=1900, le=2100)
    employee_count: int = Field(..., ge=0, le=100000)
    owner_name: str = Field(..., min_length=1, max_length=120)
    contact_number: str = Field(..., min_length=6, max_length=20)
    email: EmailStr

    # Financial Information — all editable; the frontend pre-fills these with
    # demo values and shows "Demo values are pre-filled. Please review and
    # update them with your actual information."
    annual_revenue: float = Field(..., ge=0)
    monthly_revenue: float = Field(..., ge=0)
    monthly_expenses: float = Field(..., ge=0)
    monthly_profit: float
    existing_loan_amount: float = Field(0, ge=0)
    monthly_emi: float = Field(0, ge=0)
    outstanding_debt: float = Field(0, ge=0)
    avg_bank_balance: float = Field(0, ge=0)
    requested_loan_amount: float = Field(..., ge=0)
    loan_term_months: int = Field(..., ge=1, le=360)


class MSMEProfileOut(BaseModel):
    business_name: str
    business_type: str
    industry: str
    business_registration_number: str
    gstin: Optional[str] = None
    pan_masked: str
    address_line: str
    city: str
    state: str
    pincode: str
    business_start_date: str
    business_age_years: float
    employee_count: int

    monthly_revenue: float
    monthly_expenses: float
    cash_reserves: float
    revenue_growth_rate: float
    existing_debt: float
    monthly_debt_payment: float
    requested_loan_amount: float
    loan_term_months: int
    loan_purpose: str

    supplier_payment_rate: float
    customer_retention_rate: float
    customer_concentration: float
    monthly_transactions: int
    digital_transaction_ratio: float
    inventory_turnover: float

    compliance_status: str
    previous_loan_history: bool
    previous_default_history: bool
    collateral_availability: bool


# ── CreditDNA (Part 10/11/12/13) ─────────────────────────────────────────────

class EvidenceRef(BaseModel):
    document_type: str
    status: str  # "verified" | "pending_verification" | "not_available"


class CreditDNADimension(BaseModel):
    score: float
    label: str
    explanation: str
    indicators: Dict[str, Any]
    evidence: List[EvidenceRef] = []
    confidence: str = "Low"  # High | Medium | Low


# ── ML risk model ────────────────────────────────────────────────────────────

class MLFactor(BaseModel):
    label: str
    direction: str
    magnitude: float


class Factor(BaseModel):
    text: str
    value: Any = None


# ── Full assessment response ────────────────────────────────────────────────

class AssessmentResponse(BaseModel):
    msme_id: str
    business_name: str
    creditdna_score: float
    risk_probability: Optional[float]
    model: Optional[str]
    dimensions: Dict[str, CreditDNADimension]
    positive_factors: List[Factor]
    risk_factors: List[Factor]
    ml_factors: List[MLFactor] = []
    msme_profile: MSMEProfileOut
    computed_at: datetime


class LinkMSMERequest(BaseModel):
    msme_id: str


class LinkMSMEResponse(BaseModel):
    message: str
    msme_id: str
    linked_at: datetime


# ── KYC (Part 4/5/6) ─────────────────────────────────────────────────────────

class DocumentChecklistItem(BaseModel):
    document_type: str
    label: str
    category: str
    required: bool
    upload_status: str  # "not_uploaded" | "uploaded"
    verification_status: str  # "not_uploaded" | "pending" | "low_risk" | "medium_risk" | "high_risk" | "requires_human_review"
    confidence: Optional[float] = None
    issues_detected: List[str] = []
    doc_id: Optional[str] = None


class KYCStatusOut(BaseModel):
    profile_completed: bool
    email_verified: bool
    documents_required_count: int
    documents_uploaded_count: int
    documents_complete: bool
    overall_complete: bool
    next_step: str  # "profile" | "documents" | "email_verification" | "dashboard"
    checklist: List[DocumentChecklistItem]


class ExtractedField(BaseModel):
    field: str
    value: Any = None
    confidence: float
    source: str


class AuthenticityAssessment(BaseModel):
    risk_level: str
    confidence: float
    detected_signals: List[str] = []
    supporting_evidence: List[str] = []
    fields_requiring_review: List[str] = []
    reason: Optional[str] = None


class DocumentUploadResponse(BaseModel):
    doc_id: str
    document_type: str
    label: str
    upload_status: str
    verification_status: str
    extraction_available: bool
    fields: List[ExtractedField] = []
    extraction_notes: str = ""
    authenticity: AuthenticityAssessment


class EmailOTPVerifyRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6, pattern="^[0-9]{6}$")


# ── Stress Test (internal — not in primary nav) ─────────────────────────────

class StressTestRequest(BaseModel):
    scenario: str


class StressTestResponse(BaseModel):
    scenario: str
    scenario_label: str
    scenario_description: str
    baseline_score: float
    scenario_score: float
    score_change: float
    baseline_dimensions: Dict[str, CreditDNADimension]
    scenario_dimensions: Dict[str, CreditDNADimension]
    dimension_deltas: Dict[str, float]
    explanation_text: str


# ── Digital Twin (Part 9) ───────────────────────────────────────────────────

class EconomicActivityEdge(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(..., alias="from")
    to: str
    via: str
    evidence_doc_types: List[str]
    status: str  # "connected" | "pending_verification" | "not_connected"


class EvidenceSource(BaseModel):
    source: str
    value: float


class EvidenceReconciliation(BaseModel):
    sources: List[EvidenceSource]
    consistency_pct: Optional[float] = None
    variance_pct: Optional[float] = None
    note: str


class DataContradiction(BaseModel):
    type: str
    description: str
    severity: str


class BusinessHealthOut(BaseModel):
    score: float
    label: str


class EvidenceConfidenceOut(BaseModel):
    score: float
    label: str
    completeness_pct: float


class FinancingCapacityOut(BaseModel):
    sustainable_monthly_capacity: float
    estimated_principal_capacity: float
    requested_amount: float
    within_estimated_capacity: bool
    disclaimer: str


class DigitalTwinOut(BaseModel):
    economic_activity_graph: List[EconomicActivityEdge]
    evidence_reconciliation: EvidenceReconciliation
    data_contradictions: List[DataContradiction]
    business_health: BusinessHealthOut
    evidence_confidence: EvidenceConfidenceOut
    financing_capacity: FinancingCapacityOut
    sector_note: str


# ── ML admin (internal — not in primary nav) ────────────────────────────────

class ModelMetricsOut(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: float
    confusion_matrix: Dict[str, int]
    cv_roc_auc_mean: Optional[float] = None
    cv_roc_auc_std: Optional[float] = None


class ModelInfoOut(BaseModel):
    model_config = {"protected_namespaces": ()}

    dataset: str
    dataset_source: str
    training_date: Optional[str] = None
    n_records: int
    n_train: int
    n_test: int
    target: str
    numeric_features: List[str]
    categorical_features: List[str]
    class_distribution: Dict[str, Any]
    best_model: str
    model_version: str
    results: Dict[str, ModelMetricsOut]


# ── Health ────────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
