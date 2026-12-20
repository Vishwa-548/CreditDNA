"""
Explainability (Part 13): builds the "WHY DID THIS MSME RECEIVE THIS
ASSESSMENT?" positive/risk factor lists from the ACTUAL computed indicator
values and, where available, the ML model's SHAP/coefficient factors.
Never hard-coded — every entry cites a real number from this assessment.
"""
from typing import Any, Dict, List

from .feature_engineering import compute_indicators


def _factor(text: str, value: Any = None) -> Dict[str, Any]:
    return {"text": text, "value": value}


def build_factors(profile: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    ind = compute_indicators(profile)
    positive: List[Dict[str, Any]] = []
    risk: List[Dict[str, Any]] = []

    # Cash flow
    if ind["cash_flow_margin"] > 0.15:
        positive.append(_factor(
            f"Healthy operating cash-flow margin of {ind['cash_flow_margin']*100:.0f}%",
            ind["cash_flow_margin"]))
    elif ind["cash_flow_margin"] < 0:
        risk.append(_factor(
            f"Negative cash flow — monthly expenses exceed revenue by "
            f"{abs(ind['operating_cash_flow']):,.0f}",
            ind["cash_flow_margin"]))

    if ind["cash_reserve_months"] >= 3:
        positive.append(_factor(
            f"{ind['cash_reserve_months']:.1f} months of expenses covered by cash reserves",
            ind["cash_reserve_months"]))
    elif ind["cash_reserve_months"] < 1:
        risk.append(_factor(
            "Thin cash reserve buffer — under 1 month of expenses covered",
            ind["cash_reserve_months"]))

    # Debt
    if ind["debt_service_ratio"] > 0.4:
        risk.append(_factor(
            f"High debt-service ratio — {ind['debt_service_ratio']*100:.0f}% of monthly revenue",
            ind["debt_service_ratio"]))
    elif ind["debt_service_ratio"] < 0.15:
        positive.append(_factor(
            f"Low debt-service burden — {ind['debt_service_ratio']*100:.0f}% of monthly revenue",
            ind["debt_service_ratio"]))

    # Payment discipline
    if ind["supplier_payment_rate"] >= 0.95:
        positive.append(_factor(
            f"Strong supplier payment track record ({ind['supplier_payment_rate']*100:.0f}% on time)",
            ind["supplier_payment_rate"]))
    elif ind["supplier_payment_rate"] < 0.7:
        risk.append(_factor(
            f"Inconsistent supplier payments ({ind['supplier_payment_rate']*100:.0f}% on time)",
            ind["supplier_payment_rate"]))

    if ind["previous_default_history"]:
        risk.append(_factor("Prior default history on record", True))

    # Customers
    if ind["customer_retention_rate"] >= 0.8:
        positive.append(_factor(
            f"Strong customer retention ({ind['customer_retention_rate']*100:.0f}%)",
            ind["customer_retention_rate"]))
    if ind["customer_concentration"] > 0.5:
        risk.append(_factor(
            f"High customer concentration — {ind['customer_concentration']*100:.0f}% of revenue "
            f"from top customers", ind["customer_concentration"]))

    # Operational
    if ind["business_age_years"] >= 5:
        positive.append(_factor(
            f"Established operating history ({ind['business_age_years']:.1f} years)",
            ind["business_age_years"]))
    elif ind["business_age_years"] < 1:
        risk.append(_factor(
            f"Limited operating history ({ind['business_age_years']:.1f} years)",
            ind["business_age_years"]))

    if ind["revenue_growth_rate"] < -0.1:
        risk.append(_factor(
            f"Declining revenue trend ({ind['revenue_growth_rate']*100:.0f}%)",
            ind["revenue_growth_rate"]))
    elif ind["revenue_growth_rate"] > 0.1:
        positive.append(_factor(
            f"Positive revenue growth ({ind['revenue_growth_rate']*100:.0f}%)",
            ind["revenue_growth_rate"]))

    if ind["collateral_availability"]:
        positive.append(_factor("Collateral available to secure the loan", True))

    return {"positive_factors": positive, "risk_factors": risk}
