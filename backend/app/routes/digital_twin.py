"""GET /api/digital-twin — MSME Digital Twin (Part 9), reads the cached
result on the MSME document (recomputed after profile submission / document
upload / phone verification — see routes/utils.py::recompute_and_persist)."""
from fastapi import APIRouter, Depends

from app.database import get_db
from app.dependencies import get_current_user
from app import models, schemas
from app.routes.utils import get_linked_msme_account

router = APIRouter(prefix="/api", tags=["digital-twin"])


@router.get("/digital-twin", response_model=schemas.DigitalTwinOut)
def get_digital_twin(
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    account = get_linked_msme_account(current_user, db)
    twin = account.digital_twin or {}
    return schemas.DigitalTwinOut(
        economic_activity_graph=[
            {**e, "from": e.get("from")} for e in twin.get("economic_activity_graph", [])
        ],
        evidence_reconciliation=twin.get("evidence_reconciliation", {"sources": [], "note": "Not yet computed."}),
        data_contradictions=twin.get("data_contradictions", []),
        business_health=twin.get("business_health", {"score": account.creditdna.overall_score, "label": "Needs Attention"}),
        evidence_confidence=twin.get("evidence_confidence", {"score": 0.0, "label": "Low", "completeness_pct": 0.0}),
        financing_capacity=twin.get("financing_capacity", {
            "sustainable_monthly_capacity": 0.0, "estimated_principal_capacity": 0.0,
            "requested_amount": 0.0, "within_estimated_capacity": False,
            "disclaimer": "This is an analytical estimate based on reported cash flow, not a loan offer, approval, or guarantee.",
        }),
        sector_note=twin.get("sector_note", ""),
    )
