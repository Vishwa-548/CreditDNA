from app.services.creditdna_scoring import (
    compute_creditdna_dimensions, compute_creditdna_score, DIMENSION_WEIGHTS,
)

STABLE_PROFILE = {
    "business_age_years": 8, "monthly_revenue": 1_800_000, "monthly_expenses": 1_250_000,
    "cash_reserves": 3_200_000, "revenue_growth_rate": 0.12, "existing_debt": 1_500_000,
    "monthly_debt_payment": 65_000, "supplier_payment_rate": 0.97,
    "customer_retention_rate": 0.88, "customer_concentration": 0.18,
    "monthly_transactions": 3400, "digital_transaction_ratio": 0.82,
    "inventory_turnover": 9.5, "compliance_status": "compliant",
    "previous_default_history": False, "employee_count": 24,
}

STRESSED_PROFILE = {
    "business_age_years": 1.2, "monthly_revenue": 280_000, "monthly_expenses": 295_000,
    "cash_reserves": 45_000, "revenue_growth_rate": -0.15, "existing_debt": 650_000,
    "monthly_debt_payment": 38_000, "supplier_payment_rate": 0.58,
    "customer_retention_rate": 0.41, "customer_concentration": 0.65,
    "monthly_transactions": 210, "digital_transaction_ratio": 0.22,
    "inventory_turnover": 2.1, "compliance_status": "non_compliant",
    "previous_default_history": True, "employee_count": 5,
}


def test_dimension_weights_sum_to_one():
    assert round(sum(DIMENSION_WEIGHTS.values()), 6) == 1.0


def test_all_five_dimensions_present():
    dims = compute_creditdna_dimensions(STABLE_PROFILE)
    assert set(dims.keys()) == set(DIMENSION_WEIGHTS.keys())
    for d in dims.values():
        assert 0 <= d["score"] <= 100
        assert d["explanation"]


def test_reproducible_for_identical_input():
    score1 = compute_creditdna_score(compute_creditdna_dimensions(STABLE_PROFILE))
    score2 = compute_creditdna_score(compute_creditdna_dimensions(dict(STABLE_PROFILE)))
    assert score1 == score2


def test_stable_business_scores_higher_than_stressed():
    stable_score = compute_creditdna_score(compute_creditdna_dimensions(STABLE_PROFILE))
    stressed_score = compute_creditdna_score(compute_creditdna_dimensions(STRESSED_PROFILE))
    assert stable_score > stressed_score


def test_explanations_reference_real_values():
    dims = compute_creditdna_dimensions(STABLE_PROFILE)
    assert "8.0" in dims["revenue_stability"]["explanation"]
