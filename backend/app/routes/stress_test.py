"""POST /api/stress-test — perturb an MSME profile and recompute CreditDNA live."""
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.dependencies import get_current_user
from app import models, schemas
from app.routes.utils import get_linked_msme_account
from app.services.stress_testing import run_stress_test, SCENARIOS

try:
    from ml.llm_client import generate_explanation
except ImportError:
    from llm_client import generate_explanation

router = APIRouter(prefix="/api", tags=["stress-test"])


@router.get("/stress-test/scenarios")
def list_scenarios():
    return [{"id": k, **v} for k, v in SCENARIOS.items()]


@router.post("/stress-test", response_model=schemas.StressTestResponse)
def stress_test(
    payload: schemas.StressTestRequest,
    current_user: models.User = Depends(get_current_user),
    db=Depends(get_db),
):
    if payload.scenario not in SCENARIOS:
        raise HTTPException(status_code=400, detail=f"Unknown scenario '{payload.scenario}'")

    account = get_linked_msme_account(current_user, db)
    profile_dict = account.msme_profile.to_dict()

    result = run_stress_test(profile_dict, payload.scenario)

    ctx = {
        "scenario": result["scenario_label"],
        "baseline_score": result["baseline_score"],
        "scenario_score": result["scenario_score"],
        "score_change": result["score_change"],
    }
    explanation = generate_explanation(ctx, "stress_test")

    # Record into stress_test_history on the MSME document
    try:
        db.collection("msme_profiles").document(account.id).update({
            "stress_test_history": account.stress_test_history + [{
                "scenario": payload.scenario,
                "baseline_score": result["baseline_score"],
                "scenario_score": result["scenario_score"],
                "score_change": result["score_change"],
            }]
        })
    except Exception as exc:
        print(f"[Firestore] Note: could not save stress test history: {exc}")

    return schemas.StressTestResponse(
        scenario=result["scenario"],
        scenario_label=result["scenario_label"],
        scenario_description=result["scenario_description"],
        baseline_score=result["baseline_score"],
        scenario_score=result["scenario_score"],
        score_change=result["score_change"],
        baseline_dimensions=result["baseline_dimensions"],
        scenario_dimensions=result["scenario_dimensions"],
        dimension_deltas=result["dimension_deltas"],
        explanation_text=explanation,
    )
