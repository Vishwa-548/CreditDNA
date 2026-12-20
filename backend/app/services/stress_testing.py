"""
MSME stress-test engine (Part 14). Perturbs the MSME profile per scenario,
then recomputes CreditDNA dimensions + overall score live. No hard-coded
scenario outcomes.
"""
import copy
from typing import Any, Dict

from .creditdna_scoring import compute_creditdna_dimensions, compute_creditdna_score

SCENARIOS = {
    "revenue_drop_20": {
        "label": "Revenue Decreases 20%",
        "description": "Monthly revenue falls by 20%.",
    },
    "revenue_drop_30": {
        "label": "Revenue Decreases 30%",
        "description": "Monthly revenue falls by 30%.",
    },
    "major_customer_lost": {
        "label": "Major Customer Lost",
        "description": "Revenue falls by the customer-concentration share; customer retention drops.",
    },
    "expenses_increase_20": {
        "label": "Operating Expenses Increase 20%",
        "description": "Monthly operating expenses rise by 20%.",
    },
    "supplier_costs_increase_15": {
        "label": "Supplier Costs Increase 15%",
        "description": "Monthly expenses rise by 15% and supplier payment rate is pressured.",
    },
    "debt_payment_increase": {
        "label": "Monthly Debt Payment Increases",
        "description": "Monthly debt payment rises by 25% (e.g. a rate hike).",
    },
    "cash_reserves_decrease": {
        "label": "Cash Reserves Decrease",
        "description": "Cash reserves fall by 40% (e.g. an unplanned cash draw).",
    },
}


def _perturb(profile: Dict[str, Any], scenario: str) -> Dict[str, Any]:
    p = copy.deepcopy(profile)

    if scenario == "revenue_drop_20":
        p["monthly_revenue"] = float(p.get("monthly_revenue", 0)) * 0.80
    elif scenario == "revenue_drop_30":
        p["monthly_revenue"] = float(p.get("monthly_revenue", 0)) * 0.70
    elif scenario == "major_customer_lost":
        concentration = float(p.get("customer_concentration", 0.3))
        p["monthly_revenue"] = float(p.get("monthly_revenue", 0)) * (1 - concentration)
        p["customer_retention_rate"] = max(0.0, float(p.get("customer_retention_rate", 0.8)) - 0.2)
    elif scenario == "expenses_increase_20":
        p["monthly_expenses"] = float(p.get("monthly_expenses", 0)) * 1.20
    elif scenario == "supplier_costs_increase_15":
        p["monthly_expenses"] = float(p.get("monthly_expenses", 0)) * 1.15
        p["supplier_payment_rate"] = max(0.0, float(p.get("supplier_payment_rate", 1.0)) - 0.1)
    elif scenario == "debt_payment_increase":
        p["monthly_debt_payment"] = float(p.get("monthly_debt_payment", 0)) * 1.25
    elif scenario == "cash_reserves_decrease":
        p["cash_reserves"] = float(p.get("cash_reserves", 0)) * 0.60

    return p


def run_stress_test(profile: Dict[str, Any], scenario: str) -> Dict[str, Any]:
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown stress scenario: {scenario}")

    baseline_dims = compute_creditdna_dimensions(profile)
    baseline_score = compute_creditdna_score(baseline_dims)

    stressed_profile = _perturb(profile, scenario)
    stressed_dims = compute_creditdna_dimensions(stressed_profile)
    stressed_score = compute_creditdna_score(stressed_dims)

    dimension_deltas = {
        dim: round(stressed_dims[dim]["score"] - baseline_dims[dim]["score"], 1)
        for dim in baseline_dims
    }

    return {
        "scenario": scenario,
        "scenario_label": SCENARIOS[scenario]["label"],
        "scenario_description": SCENARIOS[scenario]["description"],
        "baseline_score": baseline_score,
        "scenario_score": stressed_score,
        "score_change": round(stressed_score - baseline_score, 1),
        "baseline_dimensions": baseline_dims,
        "scenario_dimensions": stressed_dims,
        "dimension_deltas": dimension_deltas,
    }
