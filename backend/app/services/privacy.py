import pandas as pd

SENSITIVE_COLUMNS = {
    "name",
    "email",
    "contact_no",
    "roll_no",
    "name_and_contact_details_of_employer",
    "offer_letter",
}


def remove_sensitive_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Creates a public-safe copy of the dataframe.
    Sensitive student/employer-identifying columns are removed.
    """
    df = df.copy()

    columns_to_remove = [
        column
        for column in SENSITIVE_COLUMNS
        if column in df.columns
    ]

    return df.drop(columns=columns_to_remove)


def get_sensitive_columns(df: pd.DataFrame) -> list[str]:
    """Return sensitive columns present in the dataframe."""
    return [
        column
        for column in SENSITIVE_COLUMNS
        if column in df.columns
    ]