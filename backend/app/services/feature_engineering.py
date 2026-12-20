"""
Derived financial/operational indicators computed from an MSME onboarding
profile. These feed the CreditDNA scoring engine (services/creditdna_scoring.py).

Every calculation is guarded against division by zero, missing values,
negative/invalid inputs, and extreme outliers (Part 9 requirement).
"""
from typing import Any, Dict


def _safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    if denominator is None or denominator == 0:
        return default
    return numerator / denominator


def _clip(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def _num(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
        if v != v:  # NaN
            return default
        return v
    except (TypeError, ValueError):
        return default


def compute_indicators(profile: Dict[str, Any]) -> Dict[str, float]:
    """Return every derived financial/operational indicator used by the
    CreditDNA dimensions, computed from raw MSME onboarding fields."""

    monthly_revenue = max(_num(profile.get("monthly_revenue")), 0.0)
    monthly_expenses = max(_num(profile.get("monthly_expenses")), 0.0)
    cash_reserves = max(_num(profile.get("cash_reserves")), 0.0)
    existing_debt = max(_num(profile.get("existing_debt")), 0.0)
    monthly_debt_payment = max(_num(profile.get("monthly_debt_payment")), 0.0)
    revenue_growth_rate = _clip(_num(profile.get("revenue_growth_rate")), -1.0, 3.0)
    business_age_years = max(_num(profile.get("business_age_years")), 0.0)
    employee_count = max(_num(profile.get("employee_count")), 0.0)
    monthly_transactions = max(_num(profile.get("monthly_transactions")), 0.0)
    digital_transaction_ratio = _clip(_num(profile.get("digital_transaction_ratio")))
    inventory_turnover = max(_num(profile.get("inventory_turnover")), 0.0)
    supplier_payment_rate = _clip(_num(profile.get("supplier_payment_rate"), 1.0))
    customer_retention_rate = _clip(_num(profile.get("customer_retention_rate"), 1.0))
    customer_concentration = _clip(_num(profile.get("customer_concentration")))

    annual_revenue = monthly_revenue * 12

    operating_cash_flow = monthly_revenue - monthly_expenses
    cash_flow_margin = _clip(_safe_div(operating_cash_flow, monthly_revenue), -1.0, 1.0)
    cash_reserve_months = min(_safe_div(cash_reserves, max(monthly_expenses, 1.0)), 36.0)

    debt_to_revenue = min(_safe_div(existing_debt, max(annual_revenue, 1.0)), 5.0)
    debt_service_ratio = _clip(_safe_div(monthly_debt_payment, max(monthly_revenue, 1.0)), 0.0, 2.0)

    return {
        "monthly_revenue": monthly_revenue,
        "monthly_expenses": monthly_expenses,
        "cash_reserves": cash_reserves,
        "existing_debt": existing_debt,
        "monthly_debt_payment": monthly_debt_payment,
        "revenue_growth_rate": revenue_growth_rate,
        "business_age_years": business_age_years,
        "employee_count": employee_count,
        "monthly_transactions": monthly_transactions,
        "digital_transaction_ratio": digital_transaction_ratio,
        "inventory_turnover": inventory_turnover,
        "supplier_payment_rate": supplier_payment_rate,
        "customer_retention_rate": customer_retention_rate,
        "customer_concentration": customer_concentration,
        "operating_cash_flow": operating_cash_flow,
        "cash_flow_margin": cash_flow_margin,
        "cash_reserve_months": cash_reserve_months,
        "debt_to_revenue": debt_to_revenue,
        "debt_service_ratio": debt_service_ratio,
        "compliance_status": profile.get("compliance_status", "compliant"),
        "previous_default_history": bool(profile.get("previous_default_history", False)),
        "previous_loan_history": bool(profile.get("previous_loan_history", False)),
        "collateral_availability": bool(profile.get("collateral_availability", False)),
    }
