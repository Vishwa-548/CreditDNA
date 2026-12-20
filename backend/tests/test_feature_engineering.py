from app.services.feature_engineering import compute_indicators


def test_guards_against_zero_revenue():
    profile = {"monthly_revenue": 0, "monthly_expenses": 5000, "existing_debt": 1000}
    ind = compute_indicators(profile)
    # zero revenue -> denominator guard returns the neutral default, no ZeroDivisionError
    assert ind["cash_flow_margin"] == 0.0
    assert ind["debt_service_ratio"] == 0.0


def test_guards_against_missing_fields():
    ind = compute_indicators({})
    assert ind["monthly_revenue"] == 0.0
    assert ind["cash_flow_margin"] == 0.0
    assert ind["debt_to_revenue"] == 0.0


def test_guards_against_negative_inputs():
    profile = {"monthly_revenue": -500, "cash_reserves": -100}
    ind = compute_indicators(profile)
    assert ind["monthly_revenue"] == 0.0
    assert ind["cash_reserves"] == 0.0


def test_guards_against_extreme_outliers():
    profile = {
        "monthly_revenue": 1000, "existing_debt": 10_000_000_000,
        "customer_concentration": 5.0, "supplier_payment_rate": 3.0,
    }
    ind = compute_indicators(profile)
    assert ind["debt_to_revenue"] <= 5.0
    assert ind["customer_concentration"] <= 1.0
    assert ind["supplier_payment_rate"] <= 1.0


def test_healthy_business_indicators():
    profile = {
        "monthly_revenue": 100_000, "monthly_expenses": 70_000,
        "cash_reserves": 300_000, "existing_debt": 200_000,
        "monthly_debt_payment": 5_000,
    }
    ind = compute_indicators(profile)
    assert ind["operating_cash_flow"] == 30_000
    assert round(ind["cash_flow_margin"], 2) == 0.30
    assert ind["cash_reserve_months"] > 4
