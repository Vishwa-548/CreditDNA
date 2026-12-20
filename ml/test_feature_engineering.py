"""pytest: dataset feature engineering + MSME-to-SBA translation layer."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from preprocess import load_raw, clean  # noqa: E402
from feature_engineering import (  # noqa: E402
    engineer_dataset_features, dataset_row_to_model_input, map_msme_to_sba_features,
    ALL_FEATURES,
)


def test_engineer_dataset_features_no_missing():
    df = clean(load_raw().sample(3000, random_state=0))
    df = engineer_dataset_features(df)
    X = dataset_row_to_model_input(df)
    assert list(X.columns) == ALL_FEATURES
    assert X.isnull().sum().sum() == 0


def test_sba_guarantee_ratio_bounded():
    df = clean(load_raw().sample(3000, random_state=1))
    df = engineer_dataset_features(df)
    assert (df["sba_guarantee_ratio"] >= 0).all()
    assert (df["sba_guarantee_ratio"] <= 1).all()


def test_map_msme_to_sba_features_complete():
    msme = {
        "business_age_years": 5, "employee_count": 12, "industry": "retail",
        "location": "Mumbai, Maharashtra", "requested_loan_amount": 1_000_000,
        "loan_term_months": 60,
    }
    features = map_msme_to_sba_features(msme)
    assert set(features.keys()) == set(ALL_FEATURES)
    assert features["NAICS_sector"] == "44"  # retail
    assert features["is_new_business"] == 0  # 5 years old


def test_map_msme_to_sba_features_new_business():
    msme = {
        "business_age_years": 0.5, "employee_count": 2, "industry": "unknown_industry",
        "location": "", "requested_loan_amount": 200_000, "loan_term_months": 36,
    }
    features = map_msme_to_sba_features(msme)
    assert features["is_new_business"] == 1
    assert features["NAICS_sector"] == "00"  # unmapped industry -> unclassified


def test_map_msme_to_sba_features_handles_missing_fields():
    features = map_msme_to_sba_features({})
    assert set(features.keys()) == set(ALL_FEATURES)
    assert features["GrAppv"] == 0
