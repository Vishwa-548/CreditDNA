"""
Feature engineering for the SBA loan-risk model.

Two responsibilities:
1. Derive model-ready features from the cleaned SBAnational.csv rows
   (`engineer_dataset_features`).
2. Translate an MSME onboarding profile (business/financial/operational
   fields collected by the app — NOT present in SBAnational.csv) into the
   same feature schema so the trained model can score it
   (`map_msme_to_sba_features`). Fields the onboarding form does not collect
   (e.g. franchise status, lender's state, projected job creation) are
   filled with documented default assumptions — never claimed to be real
   data. See docs/ML_MODEL.md "Translation layer" section.
"""
from datetime import datetime, timezone
from typing import Any, Dict
import numpy as np
import pandas as pd

# Feature schema shared by dataset training and live MSME scoring.
NUMERIC_FEATURES = [
    "Term", "NoEmp", "CreateJob", "RetainedJob",
    "GrAppv", "SBA_Appv", "ApprovalFY",
    "sba_guarantee_ratio", "log_loan_amount", "term_years",
]
CATEGORICAL_FEATURES = [
    "NAICS_sector", "State", "UrbanRural", "RevLineCr", "LowDoc",
    "is_new_business", "is_franchise", "same_state",
]
ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# 2-digit NAICS sector -> human label (for docs/UI; not exhaustive of all codes)
NAICS_SECTOR_LABELS = {
    "00": "Unclassified", "11": "Agriculture, Forestry, Fishing",
    "21": "Mining, Quarrying, Oil & Gas", "22": "Utilities",
    "23": "Construction", "31": "Manufacturing", "32": "Manufacturing",
    "33": "Manufacturing", "42": "Wholesale Trade", "44": "Retail Trade",
    "45": "Retail Trade", "48": "Transportation & Warehousing",
    "49": "Transportation & Warehousing", "51": "Information",
    "52": "Finance & Insurance", "53": "Real Estate", "54": "Professional Services",
    "55": "Management of Companies", "56": "Administrative & Support Services",
    "61": "Educational Services", "62": "Health Care & Social Assistance",
    "71": "Arts, Entertainment & Recreation", "72": "Accommodation & Food Services",
    "81": "Other Services", "92": "Public Administration",
}

# Onboarding-form "Industry" dropdown -> representative 2-digit NAICS sector.
# Used only by the MSME translation layer (not derived from the dataset).
INDUSTRY_TO_NAICS_SECTOR = {
    "retail": "44", "manufacturing": "31", "food_beverage": "72",
    "construction": "23", "technology": "51", "professional_services": "54",
    "healthcare": "62", "transportation": "48", "wholesale_trade": "42",
    "agriculture": "11", "hospitality": "72", "other_services": "81",
}


def _naics_sector(naics: Any) -> str:
    try:
        code = int(naics)
    except (TypeError, ValueError):
        return "00"
    return f"{code // 10000:02d}" if code else "00"


def engineer_dataset_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived columns to a cleaned SBAnational dataframe (from preprocess.clean)."""
    df = df.copy()

    df["is_new_business"] = (df["NewExist"] == 2.0).astype(int)
    df["is_franchise"] = (~df["FranchiseCode"].isin([0, 1])).astype(int)
    df["same_state"] = (df["State"] == df["BankState"]).astype(int)
    df["NAICS_sector"] = df["NAICS"].apply(_naics_sector)

    gr_appv = df["GrAppv"].replace(0, np.nan)
    df["sba_guarantee_ratio"] = (df["SBA_Appv"] / gr_appv).clip(0, 1).fillna(0.75)
    df["log_loan_amount"] = np.log1p(df["GrAppv"].clip(lower=0))
    df["term_years"] = df["Term"] / 12.0

    return df


def dataset_row_to_model_input(df: pd.DataFrame) -> pd.DataFrame:
    """Select+order the final feature columns the model/preprocessor expects."""
    return df[ALL_FEATURES].copy()


# ── MSME onboarding -> SBA feature schema translation ──────────────────────

DEFAULT_GUARANTEE_RATE = 0.75  # typical SBA 7(a) guarantee percentage; not reported by MSMEs

# The MSME onboarding form and UI display monetary amounts in INR (Rs.), but
# SBAnational.csv (and therefore the trained model's GrAppv/SBA_Appv/log_loan_amount
# features) is USD-denominated. Without converting, an INR figure fed straight in
# would look like a ~83x larger USD loan than it actually is. This is an approximate,
# documented conversion -- not a live FX rate -- purely so the loan-amount features
# land on the right order of magnitude for the model, not a claim of financial precision.
INR_TO_USD_RATE = 1 / 83.0


def map_msme_to_sba_features(msme: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build a single-row SBA-schema feature dict from an MSME onboarding profile.

    `msme` is expected to carry the Part-8 application fields (business_age_years,
    employee_count, industry, location, requested_loan_amount, loan_term_months,
    ...). Fields the form does not collect are filled with a documented default
    (flagged in comments below) rather than invented as if they were reported.
    """
    business_age_years = float(msme.get("business_age_years", 0) or 0)
    employee_count = float(msme.get("employee_count", 0) or 0)
    requested_loan_amount_inr = float(msme.get("requested_loan_amount", 0) or 0)
    requested_loan_amount_usd = max(requested_loan_amount_inr, 0) * INR_TO_USD_RATE
    loan_term_months = float(msme.get("loan_term_months", 60) or 60)
    industry = str(msme.get("industry", "")).lower().strip()
    location = str(msme.get("location", "")).lower()

    naics_sector = INDUSTRY_TO_NAICS_SECTOR.get(industry, "00")
    sba_appv = requested_loan_amount_usd * DEFAULT_GUARANTEE_RATE  # assumption, not reported

    # Best-effort state extraction from the free-text "location" field (e.g.
    # "Bengaluru, Karnataka" -> "Karnataka"). The trained model only saw U.S.
    # state abbreviations, so non-U.S. state names will be an unseen category
    # for the encoder (handled via OneHotEncoder(handle_unknown="ignore") --
    # degrades gracefully to "no state signal", never a crash or a fabricated
    # U.S. state).
    location_raw = str(msme.get("location", "")).strip()
    state = location_raw.rsplit(",", 1)[-1].strip() if "," in location_raw else location_raw
    state = state or "Unknown"

    return {
        "Term": loan_term_months,
        "NoEmp": employee_count,
        "CreateJob": 0,       # not collected by the MSME form (assumption)
        "RetainedJob": employee_count,  # proxy: current headcount retained
        "GrAppv": requested_loan_amount_usd,
        "SBA_Appv": sba_appv,
        "ApprovalFY": float(msme.get("approval_year") or datetime.now(timezone.utc).year),
        "sba_guarantee_ratio": DEFAULT_GUARANTEE_RATE,
        "log_loan_amount": np.log1p(requested_loan_amount_usd),
        "term_years": loan_term_months / 12.0,
        "NAICS_sector": naics_sector,
        "State": state,
        "UrbanRural": 0 if "rural" in location else 1,  # coarse heuristic, documented limitation
        "RevLineCr": "Y" if msme.get("has_revolving_credit") else "N",
        "LowDoc": "N",
        "is_new_business": int(business_age_years < 2),
        "is_franchise": int(bool(msme.get("is_franchise", False))),
        "same_state": 1,  # bank location not collected by the MSME form (assumption)
    }
