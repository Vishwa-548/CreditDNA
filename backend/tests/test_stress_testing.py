from app.services.stress_testing import run_stress_test, SCENARIOS

BASELINE = {
    "business_age_years": 5, "monthly_revenue": 500_000, "monthly_expenses": 350_000,
    "cash_reserves": 900_000, "revenue_growth_rate": 0.08, "existing_debt": 400_000,
    "monthly_debt_payment": 20_000, "supplier_payment_rate": 0.9,
    "customer_retention_rate": 0.75, "customer_concentration": 0.3,
    "monthly_transactions": 800, "digital_transaction_ratio": 0.6,
    "inventory_turnover": 6.0, "compliance_status": "compliant",
    "previous_default_history": False, "employee_count": 10,
}


def test_all_scenarios_run_without_error():
    for scenario in SCENARIOS:
        result = run_stress_test(dict(BASELINE), scenario)
        assert "baseline_score" in result
        assert "scenario_score" in result
        assert set(result["dimension_deltas"].keys()) == {
            "revenue_stability", "cash_flow_health", "debt_pressure",
            "payment_discipline", "customer_stability",
        }


def test_revenue_drop_lowers_score():
    result = run_stress_test(dict(BASELINE), "revenue_drop_30")
    assert result["scenario_score"] < result["baseline_score"]
    assert result["score_change"] < 0


def test_unknown_scenario_raises():
    import pytest
    with pytest.raises(ValueError):
        run_stress_test(dict(BASELINE), "not_a_real_scenario")


def test_baseline_unaffected_by_perturbation():
    original_revenue = BASELINE["monthly_revenue"]
    run_stress_test(dict(BASELINE), "revenue_drop_20")
    assert BASELINE["monthly_revenue"] == original_revenue
