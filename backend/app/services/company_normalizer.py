import re
import pandas as pd


COMPANY_ALIASES = {
    "zielhoch": "Zeilhoch",
    "countryedu": "Country edu",
    "onit services": "Onit Services",
}


def normalize_company_name(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    key = " ".join(value.lower().split())

    return COMPANY_ALIASES.get(key, value)


def build_company_match_key(value):
    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    # Remove punctuation and spaces for matching
    return re.sub(r"[^a-z0-9]", "", value)


def normalize_companies(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    if "company_name" not in df.columns:
        return df

    df["company_name"] = df["company_name"].apply(
        normalize_company_name
    )

    df["company_match_key"] = df["company_name"].apply(
        build_company_match_key
    )

    return df