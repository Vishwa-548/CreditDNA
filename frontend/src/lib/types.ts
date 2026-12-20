// TypeScript types matching backend Pydantic schemas (MSME CreditDNA)

// ── MSME KYC form input: Business Info -> Financial Info -> Review -> Submit ─
// Matches backend/app/schemas.py::MSMEProfileIn exactly. Stored in Firestore
// only (users/{uid}/kyc/profile) — no Firebase Storage / file upload in this flow.

export interface MSMEProfileForm {
  // Business Information
  business_name: string;
  business_type: string;
  business_registration_number: string;
  pan: string;
  gstin: string; // empty string = not applicable, sent as null
  address_line: string;
  state: string;
  city: string;
  pincode: string;
  industry: string;
  year_established: number;
  employee_count: number;
  owner_name: string;
  contact_number: string;
  email: string;

  // Financial Information — all editable, pre-filled with demo values
  annual_revenue: number;
  monthly_revenue: number;
  monthly_expenses: number;
  monthly_profit: number;
  existing_loan_amount: number;
  monthly_emi: number;
  outstanding_debt: number;
  avg_bank_balance: number;
  requested_loan_amount: number;
  loan_term_months: number;
}

// What the backend returns for a stored profile (PAN masked, age derived)
export interface MSMEProfileOut {
  business_name: string;
  business_type: string;
  industry: string;
  business_registration_number: string;
  gstin: string | null;
  pan_masked: string;
  address_line: string;
  city: string;
  state: string;
  pincode: string;
  business_start_date: string;
  business_age_years: number;
  employee_count: number;

  monthly_revenue: number;
  monthly_expenses: number;
  cash_reserves: number;
  revenue_growth_rate: number;
  existing_debt: number;
  monthly_debt_payment: number;
  requested_loan_amount: number;
  loan_term_months: number;
  loan_purpose: string;

  supplier_payment_rate: number;
  customer_retention_rate: number;
  customer_concentration: number;
  monthly_transactions: number;
  digital_transaction_ratio: number;
  inventory_turnover: number;

  compliance_status: 'compliant' | 'minor_issues' | 'non_compliant';
  previous_loan_history: boolean;
  previous_default_history: boolean;
  collateral_availability: boolean;
}

// ── CreditDNA ────────────────────────────────────────────────────────────────

export const DIMENSION_KEYS = [
  'revenue_stability',
  'cash_flow_health',
  'debt_pressure',
  'payment_discipline',
  'customer_stability',
] as const;
export type DimensionKey = (typeof DIMENSION_KEYS)[number];

export interface EvidenceRef {
  document_type: string;
  status: 'verified' | 'pending_verification' | 'not_available';
}

export interface CreditDNADimension {
  score: number;
  label: string;
  explanation: string;
  indicators: Record<string, unknown>;
  evidence: EvidenceRef[];
  confidence: 'High' | 'Medium' | 'Low';
}

export type CreditDNADimensions = Record<DimensionKey, CreditDNADimension>;

export interface Factor {
  text: string;
  value: unknown;
}

export interface MLFactorEntry {
  label: string;
  direction: 'increases_risk' | 'decreases_risk';
  magnitude: number;
}

export interface AssessmentResponse {
  msme_id: string;
  business_name: string;
  creditdna_score: number;
  risk_probability: number | null;
  model: string | null;
  dimensions: CreditDNADimensions;
  positive_factors: Factor[];
  risk_factors: Factor[];
  ml_factors: MLFactorEntry[];
  msme_profile: MSMEProfileOut;
  computed_at: string;
}

// ── KYC ──────────────────────────────────────────────────────────────────────

export type VerificationStatus =
  | 'not_uploaded' | 'pending' | 'low_risk' | 'medium_risk' | 'high_risk' | 'requires_human_review';

export interface DocumentChecklistItem {
  document_type: string;
  label: string;
  category: string;
  required: boolean;
  upload_status: 'not_uploaded' | 'uploaded';
  verification_status: VerificationStatus;
  confidence: number | null;
  issues_detected: string[];
  doc_id: string | null;
}

export type KYCStep = 'profile' | 'documents' | 'email_verification' | 'dashboard';

export interface KYCStatus {
  profile_completed: boolean;
  email_verified: boolean;
  documents_required_count: number;
  documents_uploaded_count: number;
  documents_complete: boolean;
  overall_complete: boolean;
  next_step: KYCStep;
  checklist: DocumentChecklistItem[];
}

export interface ExtractedField {
  field: string;
  value: unknown;
  confidence: number;
  source: string;
}

export interface AuthenticityAssessment {
  risk_level: 'LOW_RISK' | 'MEDIUM_RISK' | 'HIGH_RISK' | 'REQUIRES_HUMAN_REVIEW';
  confidence: number;
  detected_signals: string[];
  supporting_evidence: string[];
  fields_requiring_review: string[];
  reason: string | null;
}

export interface DocumentUploadResult {
  doc_id: string;
  document_type: string;
  label: string;
  upload_status: string;
  verification_status: VerificationStatus;
  extraction_available: boolean;
  fields: ExtractedField[];
  extraction_notes: string;
  authenticity: AuthenticityAssessment;
}

// ── Digital Twin ─────────────────────────────────────────────────────────────

export interface EconomicActivityEdge {
  from: string;
  to: string;
  via: string;
  evidence_doc_types: string[];
  status: 'connected' | 'pending_verification' | 'not_connected';
}

export interface EvidenceSource {
  source: string;
  value: number;
}

export interface EvidenceReconciliation {
  sources: EvidenceSource[];
  consistency_pct: number | null;
  variance_pct?: number;
  note: string;
}

export interface DataContradiction {
  type: string;
  description: string;
  severity: 'low' | 'medium' | 'high';
}

export interface BusinessHealth {
  score: number;
  label: string;
}

export interface EvidenceConfidence {
  score: number;
  label: 'High' | 'Medium' | 'Low';
  completeness_pct: number;
}

export interface FinancingCapacity {
  sustainable_monthly_capacity: number;
  estimated_principal_capacity: number;
  requested_amount: number;
  within_estimated_capacity: boolean;
  disclaimer: string;
}

export interface DigitalTwin {
  economic_activity_graph: EconomicActivityEdge[];
  evidence_reconciliation: EvidenceReconciliation;
  data_contradictions: DataContradiction[];
  business_health: BusinessHealth;
  evidence_confidence: EvidenceConfidence;
  financing_capacity: FinancingCapacity;
  sector_note: string;
}

// ── Stress test (internal, not in primary nav) ──────────────────────────────

export type ScenarioId =
  | 'revenue_drop_20'
  | 'revenue_drop_30'
  | 'major_customer_lost'
  | 'expenses_increase_20'
  | 'supplier_costs_increase_15'
  | 'debt_payment_increase'
  | 'cash_reserves_decrease';

export interface ScenarioInfo {
  id: ScenarioId;
  label: string;
  description: string;
}

export interface StressTestResult {
  scenario: ScenarioId;
  scenario_label: string;
  scenario_description: string;
  baseline_score: number;
  scenario_score: number;
  score_change: number;
  baseline_dimensions: CreditDNADimensions;
  scenario_dimensions: CreditDNADimensions;
  dimension_deltas: Record<DimensionKey, number>;
  explanation_text: string;
}

// ── ML admin (internal, not in primary nav) ─────────────────────────────────

export interface ModelMetrics {
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
  confusion_matrix: {
    true_negative: number;
    false_positive: number;
    false_negative: number;
    true_positive: number;
  };
  cv_roc_auc_mean?: number;
  cv_roc_auc_std?: number;
}

export interface ModelInfo {
  dataset: string;
  dataset_source: string;
  training_date: string | null;
  n_records: number;
  n_train: number;
  n_test: number;
  target: string;
  numeric_features: string[];
  categorical_features: string[];
  class_distribution: Record<string, { no_default: number; default: number }>;
  best_model: string;
  model_version: string;
  results: Record<string, ModelMetrics>;
}

export interface AuthSyncResponse {
  id: string | number;
  firebase_uid: string;
  name: string;
  email: string;
  has_linked_account: boolean;
}
