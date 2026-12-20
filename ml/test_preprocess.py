"""pytest: preprocessing correctness on the real SBAnational.csv."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from preprocess import load_raw, clean, TARGET_MAP, LEAKAGE_COLUMNS  # noqa: E402


def test_clean_drops_leakage_columns():
    raw = load_raw().sample(2000, random_state=0)
    cleaned = clean(raw)
    for col in LEAKAGE_COLUMNS:
        assert col not in cleaned.columns


def test_clean_maps_target_binary():
    raw = load_raw().sample(2000, random_state=0)
    cleaned = clean(raw)
    assert set(cleaned["default"].unique()) <= {0, 1}
    assert "MIS_Status" not in cleaned.columns


def test_clean_drops_unresolved_target_rows():
    raw = load_raw().sample(5000, random_state=1)
    cleaned = clean(raw)
    assert len(cleaned) <= len(raw)
    assert cleaned["default"].isin(list(TARGET_MAP.values())).all()


def test_currency_columns_parsed_numeric():
    raw = load_raw().sample(2000, random_state=2)
    cleaned = clean(raw)
    assert cleaned["GrAppv"].dtype.kind == "f"
    assert cleaned["SBA_Appv"].dtype.kind == "f"
    assert (cleaned["GrAppv"] >= 0).all()


def test_no_missing_values_in_key_columns():
    raw = load_raw().sample(3000, random_state=3)
    cleaned = clean(raw)
    for col in ["State", "BankState", "RevLineCr", "LowDoc", "NAICS", "ApprovalFY"]:
        assert cleaned[col].isnull().sum() == 0
