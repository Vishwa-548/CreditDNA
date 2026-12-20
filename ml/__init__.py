"""
CreditDNA ML Package — Alternative MSME Credit Intelligence.

Trains a loan-default-risk model on the real SBAnational.csv dataset and
provides the MSME-onboarding-to-SBA-schema translation layer used to score
new MSME applications. The deterministic CreditDNA scoring engine lives in
backend/app/services/ (kept conceptually separate — see docs/CREDITDNA_MSME.md).
"""
from .preprocess import load_raw, load_clean, clean, TARGET_MAP
from .feature_engineering import (
    ALL_FEATURES,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    NAICS_SECTOR_LABELS,
    INDUSTRY_TO_NAICS_SECTOR,
    engineer_dataset_features,
    dataset_row_to_model_input,
    map_msme_to_sba_features,
)
from .llm_client import generate_explanation
from .train import train

__all__ = [
    "load_raw",
    "load_clean",
    "clean",
    "TARGET_MAP",
    "ALL_FEATURES",
    "NUMERIC_FEATURES",
    "CATEGORICAL_FEATURES",
    "NAICS_SECTOR_LABELS",
    "INDUSTRY_TO_NAICS_SECTOR",
    "engineer_dataset_features",
    "dataset_row_to_model_input",
    "map_msme_to_sba_features",
    "generate_explanation",
    "train",
]
