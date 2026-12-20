"""
KYC status aggregation. The mandatory gate for dashboard access is the
Business Info -> Financial Info -> Review -> Submit flow only (all stored in
Firestore, no file storage) -- document upload and email verification stay
fully functional but are optional, not gating (routes/msme.py,
routes/kyc.py, DocumentUploadPage/EmailVerificationPage are unchanged and
still reachable directly).
"""
from typing import Any, Dict, List

from .document_intelligence import DOCUMENT_CATALOG

# A document counts as trustworthy evidence once its authenticity assessment
# comes back low/medium risk. "high_risk" and "requires_human_review" do NOT
# count — they still show up in the checklist as uploaded, but shouldn't
# raise confidence anywhere until a human clears them.
TRUSTED_VERIFICATION_STATUSES = {"low_risk", "medium_risk"}


def required_document_types(profile: Dict[str, Any]) -> List[str]:
    """Document types required for this specific MSME, based on what it
    actually reported. GST documents are only required if it has a GSTIN.
    The existing-loan statement is always optional (never dynamically
    required), even when the MSME reports existing debt."""
    required = [dt for dt, meta in DOCUMENT_CATALOG.items() if meta["base_required"]]
    if profile.get("gstin"):
        required.append("gst_certificate")
    return required


def build_document_checklist(profile: Dict[str, Any], uploaded_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Full checklist for the document-upload UI: every applicable document
    type, its required/optional flag, and its current upload/verification
    status."""
    required = set(required_document_types(profile))

    by_type: Dict[str, Dict[str, Any]] = {}
    for d in uploaded_docs:
        existing = by_type.get(d["document_type"])
        if existing is None or d.get("uploaded_at", "") > existing.get("uploaded_at", ""):
            by_type[d["document_type"]] = d

    checklist = []
    for doc_type, meta in DOCUMENT_CATALOG.items():
        uploaded = by_type.get(doc_type)
        checklist.append({
            "document_type": doc_type,
            "label": meta["label"],
            "category": meta["category"],
            "required": doc_type in required,
            "upload_status": "uploaded" if uploaded else "not_uploaded",
            "verification_status": (uploaded.get("verification_status") if uploaded else "not_uploaded") or "pending",
            "confidence": uploaded.get("confidence") if uploaded else None,
            "issues_detected": uploaded.get("issues_detected", []) if uploaded else [],
            "doc_id": uploaded.get("id") if uploaded else None,
        })

    checklist.sort(key=lambda c: (not c["required"], c["label"]))
    return checklist


def compute_kyc_status(
    profile_completed: bool,
    email_verified: bool,
    checklist: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """`documents_complete`/`email_verified` are still computed and returned
    for display (e.g. an optional "add more verification" prompt on the
    dashboard), but only `profile_completed` gates dashboard access — the
    KYC flow is Business Info -> Financial Info -> Review -> Submit,
    persisted to Firestore, then straight to the dashboard."""
    required_items = [c for c in checklist if c["required"]]
    required_uploaded = [c for c in required_items if c["upload_status"] == "uploaded"]
    documents_complete = len(required_items) > 0 and len(required_uploaded) == len(required_items)

    overall_complete = profile_completed
    next_step = "profile" if not profile_completed else "dashboard"

    return {
        "profile_completed": profile_completed,
        "email_verified": email_verified,
        "documents_required_count": len(required_items),
        "documents_uploaded_count": len(required_uploaded),
        "documents_complete": documents_complete,
        "overall_complete": overall_complete,
        "next_step": next_step,
    }
