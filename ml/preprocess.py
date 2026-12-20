"""
Load and clean the raw SBAnational.csv loan dataset.

Defines the prediction point explicitly: only fields knowable at the time a
loan is approved are kept. Anything that reflects how the loan performed
afterwards (charge-off date/amount, outstanding balance, disbursement
timing) is dropped as target leakage.
"""
import os
import pandas as pd

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "SBAnational.csv")

# Columns present only after the loan's outcome is known, or pure identifiers.
# Never used as model features.
LEAKAGE_COLUMNS = [
    "ChgOffDate", "ChgOffPrinGr", "BalanceGross",
    "DisbursementDate", "DisbursementGross",
]
IDENTIFIER_COLUMNS = ["LoanNr_ChkDgt", "Name", "City", "Zip", "Bank"]
DATE_COLUMNS = ["ApprovalDate"]

TARGET_COLUMN = "MIS_Status"
TARGET_MAP = {"P I F": 0, "CHGOFF": 1}  # 1 = defaulted / charged off (credit risk)


def _parse_currency(series: pd.Series) -> pd.Series:
    """'$60,000.00 ' -> 60000.0"""
    cleaned = (
        series.astype(str)
        .str.replace(r"[\$,]", "", regex=True)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _clean_yes_no(series: pd.Series) -> pd.Series:
    """RevLineCr / LowDoc contain Y/N plus stray junk values ('0','1','T','R',...)."""
    s = series.astype(str).str.strip().str.upper()
    return s.where(s.isin(["Y", "N"]), other="Unknown")


def load_raw(path: str = DATA_PATH) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned dataframe: leakage/identifier columns dropped, target
    mapped to binary, currency strings parsed, categorical junk normalised."""
    df = df.copy()

    # Target: drop rows where outcome is unknown
    df = df[df[TARGET_COLUMN].isin(TARGET_MAP.keys())].copy()
    df["default"] = df[TARGET_COLUMN].map(TARGET_MAP).astype(int)

    df = df.drop(columns=[TARGET_COLUMN] + LEAKAGE_COLUMNS + IDENTIFIER_COLUMNS + DATE_COLUMNS)

    # Currency fields
    for col in ["GrAppv", "SBA_Appv"]:
        df[col] = _parse_currency(df[col])

    # Approval year: strip non-digits, coerce
    df["ApprovalFY"] = (
        df["ApprovalFY"].astype(str).str.extract(r"(\d{4})")[0]
    )
    df["ApprovalFY"] = pd.to_numeric(df["ApprovalFY"], errors="coerce")
    df["ApprovalFY"] = df["ApprovalFY"].fillna(df["ApprovalFY"].median())

    # NewExist: 0 = undefined, treat as missing -> most common (existing)
    df["NewExist"] = df["NewExist"].fillna(1.0)
    df.loc[~df["NewExist"].isin([1.0, 2.0]), "NewExist"] = 1.0

    # Dirty categorical fields
    df["RevLineCr"] = _clean_yes_no(df["RevLineCr"])
    df["LowDoc"] = _clean_yes_no(df["LowDoc"])

    # State / BankState missing -> Unknown
    df["State"] = df["State"].fillna("Unknown")
    df["BankState"] = df["BankState"].fillna("Unknown")

    # NAICS 0 = unclassified, keep as its own sector bucket
    df["NAICS"] = df["NAICS"].fillna(0).astype(int)

    return df.reset_index(drop=True)


def load_clean(path: str = DATA_PATH) -> pd.DataFrame:
    return clean(load_raw(path))


if __name__ == "__main__":
    raw = load_raw()
    print(f"Raw shape: {raw.shape}")
    cleaned = clean(raw)
    print(f"Cleaned shape: {cleaned.shape}")
    print(f"Default rate: {cleaned['default'].mean():.2%}")
    print(cleaned.dtypes)
