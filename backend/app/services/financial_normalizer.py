import pandas as pd

from app.services.financial_parser import parse_financial_value


def normalize_financial_columns(df: pd.DataFrame):
    df = df.copy()

    if "stipend_package" not in df.columns:
        return df

    parsed = df["stipend_package"].map(
        parse_financial_value
    )

    df["financial_min"] = parsed.map(
        lambda x: x["min"]
    )

    df["financial_max"] = parsed.map(
        lambda x: x["max"]
    )

    df["financial_currency"] = parsed.map(
        lambda x: x["currency"]
    )

    df["financial_period"] = parsed.map(
        lambda x: x["period"]
    )

    return df