import pandas as pd


def clean_text(value):
    """
    Clean an individual cell value.

    Converts:
    - NaN / None → None
    - whitespace-only strings → None
    - other values → stripped string
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    return value


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean a raw dataframe before column mapping and normalization.

    Steps:
    1. Copy dataframe
    2. Clean column names
    3. Remove completely empty rows
    4. Remove completely empty columns
    5. Clean individual cell values
    6. Remove rows that became completely empty
    7. Reset dataframe index
    """

    df = df.copy()

    # --------------------------------------------------
    # 1. CLEAN COLUMN NAMES
    # --------------------------------------------------

    df.columns = [
        str(column).strip()
        for column in df.columns
    ]

    # --------------------------------------------------
    # 2. REMOVE COMPLETELY EMPTY ROWS
    # --------------------------------------------------

    df = df.dropna(
        axis=0,
        how="all"
    )

    # --------------------------------------------------
    # 3. REMOVE COMPLETELY EMPTY COLUMNS
    # --------------------------------------------------

    df = df.dropna(
        axis=1,
        how="all"
    )

    # --------------------------------------------------
    # 4. CLEAN CELL VALUES
    # --------------------------------------------------

    for column in df.columns:
        df[column] = df[column].apply(clean_text)

    # --------------------------------------------------
    # 5. CONVERT EMPTY STRINGS TO NA
    # --------------------------------------------------

    df = df.replace(
        r"^\s*$",
        pd.NA,
        regex=True
    )

    # --------------------------------------------------
    # 6. REMOVE ROWS THAT BECAME EMPTY
    # --------------------------------------------------

    df = df.dropna(
        axis=0,
        how="all"
    )

    # --------------------------------------------------
    # 7. RESET INDEX
    # --------------------------------------------------

    return df.reset_index(drop=True)