"""
Document intelligence pipeline (Part 7/14/15):

  Upload -> file validation (storage_service) -> OCR/NLP extraction (Gemini,
  multimodal — reads the actual document image/PDF) -> structured fields with
  per-field confidence -> authenticity-risk assessment (Gemini, text-only,
  fed the *structured extraction* + metadata, never the raw document again)
  -> risk_level / confidence / detected_signals.

Gemini is used as the OCR/NLP engine here (there is no traditional OCR engine
available in this environment) and, separately, as an authenticity-risk
*analysis* layer — never asked to assert a document is genuinely fake or
genuine, only to surface reviewable signals. Every result carries an
`available` flag; a failed/unavailable model call is surfaced as
"requires manual review", never silently treated as a pass.
"""
from typing import Any, Dict, List, Optional

from . import gemini_client

# ── Document catalog (Part 5) ───────────────────────────────────────────────
# "required" here is the BASE default; kyc_service.py adjusts per-MSME based
# on what's actually applicable (e.g. GST docs only if the business has a
# GSTIN; loan documents only if existing_debt > 0) — Part 5: "Do not force
# documents that are not applicable to the business."

DOCUMENT_CATALOG: Dict[str, Dict[str, Any]] = {
    "pan_card": {"label": "PAN Card", "category": "identity", "base_required": True},
    "business_registration": {"label": "Business Registration Certificate", "category": "identity", "base_required": True},
    "gst_certificate": {"label": "GST Certificate", "category": "identity", "base_required": False},
    "shop_establishment_license": {"label": "Shop & Establishment / Trade Licence", "category": "identity", "base_required": False},
    "address_proof": {"label": "Business Address Proof (utility bill etc.)", "category": "address", "base_required": True},
    "bank_statement": {"label": "Bank Statement (last 6 months)", "category": "financial", "base_required": True},
    "itr": {"label": "Income Tax Return (ITR)", "category": "financial", "base_required": False},
    "profit_loss_statement": {"label": "Profit & Loss Statement", "category": "financial", "base_required": False},
    "balance_sheet": {"label": "Balance Sheet", "category": "financial", "base_required": False},
    "gst_returns": {"label": "GST Returns", "category": "financial", "base_required": False},
    "existing_loan_statement": {"label": "Existing Loan Statement", "category": "credit", "base_required": False},
    "repayment_record": {"label": "Repayment Record", "category": "credit", "base_required": False},
}

# Field schema Gemini is asked to extract, per document type (Part 7 examples).
_FIELD_SCHEMAS: Dict[str, List[str]] = {
    "pan_card": ["holder_name", "pan_number"],
    "gst_certificate": ["gstin", "legal_business_name", "registration_date", "gst_status", "business_constitution_type"],
    "gst_returns": ["gstin", "return_period", "declared_turnover"],
    "itr": ["assessment_year", "declared_income", "turnover", "tax_paid"],
    "bank_statement": [
        "account_holder_name", "account_number_masked", "statement_period_start", "statement_period_end",
        "total_credits", "total_debits", "average_balance", "cash_deposit_total", "returned_payment_count",
    ],
    "profit_loss_statement": ["period", "revenue", "expenses", "net_profit"],
    "balance_sheet": ["period", "total_assets", "total_liabilities", "net_worth"],
    "business_registration": ["business_name", "registration_number", "registration_date", "business_type"],
    "shop_establishment_license": ["business_name", "licence_number", "issue_date", "address"],
    "address_proof": ["holder_name_or_business_name", "address", "document_date"],
    "existing_loan_statement": ["lender_name", "loan_amount", "outstanding_balance", "emi_amount"],
    "repayment_record": ["lender_name", "on_time_payment_count", "missed_payment_count"],
}


def get_required_fields(document_type: str) -> List[str]:
    return _FIELD_SCHEMAS.get(document_type, ["key_fields"])


def extract_document_fields(document_type: str, filename: str, file_bytes: bytes, mime_type: str) -> Dict[str, Any]:
    """OCR + NLP extraction via Gemini multimodal. Returns a dict with
    `available` (bool) and, if available, `fields`: a list of
    {field, value, confidence, source} per Part 7's schema."""
    label = DOCUMENT_CATALOG.get(document_type, {}).get("label", document_type)
    expected_fields = get_required_fields(document_type)

    prompt = f"""You are a document-intelligence engine extracting structured data from an
MSME's "{label}" document for a credit-assessment application.

Read the attached document image/PDF carefully and extract ONLY information that is
actually visible in it. Do not infer or invent values that are not present.

Expected fields for this document type: {", ".join(expected_fields)}.
Extract these where present; omit any field that is not visible in the document
rather than guessing a value.

Return ONLY a JSON object of this exact shape:
{{
  "fields": [
    {{"field": "<field_name>", "value": "<extracted value>", "confidence": <0.0-1.0>}}
  ],
  "extraction_notes": "<any caveats, e.g. blurry sections, or empty string>"
}}

confidence reflects how legible/certain the extracted value is (1.0 = perfectly clear,
lower for unclear handwriting, partial visibility, or low image quality)."""

    result = gemini_client.generate_json(prompt, file_bytes=file_bytes, mime_type=mime_type)

    if not result.get("available"):
        return {"available": False, "error": result.get("error", "Extraction unavailable"), "fields": []}

    data = result["data"]
    raw_fields = data.get("fields", []) if isinstance(data, dict) else []
    fields = []
    for f in raw_fields:
        if not isinstance(f, dict) or "field" not in f:
            continue
        fields.append({
            "field": f.get("field"),
            "value": f.get("value"),
            "confidence": _clamp01(f.get("confidence", 0.5)),
            "source": filename,
        })

    return {
        "available": True,
        "fields": fields,
        "extraction_notes": data.get("extraction_notes", "") if isinstance(data, dict) else "",
    }


def assess_authenticity(
    document_type: str,
    filename: str,
    extraction: Dict[str, Any],
    file_metadata: Dict[str, Any],
    cross_document_context: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Authenticity-RISK assessment (Part 14/15) — analysis only, never a
    genuine/fake verdict. Fed the *structured extraction* + metadata, not the
    raw document. Returns risk_level/confidence/detected_signals/
    supporting_evidence/fields_requiring_review, or REQUIRES_HUMAN_REVIEW if
    the model is unavailable or evidence is insufficient."""
    label = DOCUMENT_CATALOG.get(document_type, {}).get("label", document_type)

    if not extraction.get("available") or not extraction.get("fields"):
        return _requires_human_review("No extracted data available to analyze.")

    context_block = ""
    if cross_document_context:
        context_block = "\n\nOther documents already on file for this same MSME (for cross-document checks):\n" + \
            "\n".join(f"- {d['document_type']}: {d['fields']}" for d in cross_document_context)

    prompt = f"""You are analyzing an MSME's "{label}" document for authenticity-risk signals,
as part of a credit-intelligence assessment. Review ONLY the supplied document data below.

Extracted fields: {extraction['fields']}
File metadata: filename={filename}, size_bytes={file_metadata.get('size_bytes')}, sha256={file_metadata.get('file_hash')}
{context_block}

Identify:
1. Field inconsistencies
2. Formatting anomalies
3. Financial inconsistencies
4. Identity mismatches
5. Date inconsistencies
6. Cross-document contradictions
7. Missing expected information
8. Possible signs of alteration

Return ONLY a JSON object of this exact shape:
{{
  "risk_level": "LOW_RISK" | "MEDIUM_RISK" | "HIGH_RISK" | "REQUIRES_HUMAN_REVIEW",
  "confidence": <0.0-1.0>,
  "detected_signals": ["<short signal description>", ...],
  "supporting_evidence": ["<short evidence description>", ...],
  "fields_requiring_review": ["<field name>", ...]
}}

Do not state that a document is definitively fake or genuine — only assess risk signals.
Do not invent missing information. If the evidence is insufficient to assess, return
risk_level "REQUIRES_HUMAN_REVIEW"."""

    result = gemini_client.generate_json(prompt)
    if not result.get("available"):
        return _requires_human_review(result.get("error", "Authenticity model unavailable"))

    data = result["data"]
    if not isinstance(data, dict) or "risk_level" not in data:
        return _requires_human_review("Model response was malformed.")

    risk_level = data.get("risk_level")
    if risk_level not in {"LOW_RISK", "MEDIUM_RISK", "HIGH_RISK", "REQUIRES_HUMAN_REVIEW"}:
        risk_level = "REQUIRES_HUMAN_REVIEW"

    return {
        "risk_level": risk_level,
        "confidence": _clamp01(data.get("confidence", 0.5)),
        "detected_signals": data.get("detected_signals", []) or [],
        "supporting_evidence": data.get("supporting_evidence", []) or [],
        "fields_requiring_review": data.get("fields_requiring_review", []) or [],
    }


def _requires_human_review(reason: str) -> Dict[str, Any]:
    return {
        "risk_level": "REQUIRES_HUMAN_REVIEW",
        "confidence": 0.0,
        "detected_signals": [],
        "supporting_evidence": [],
        "fields_requiring_review": [],
        "reason": reason,
    }


def _clamp01(value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.5
    return max(0.0, min(1.0, v))
