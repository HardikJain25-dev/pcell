from pathlib import Path

import pandas as pd


# =========================================================
# HEADER DETECTION
# =========================================================

HEADER_ANCHORS = {
    "s. no.",
    "name",
    "roll no",
    "gender",
    "course",
    "company name",
    "i/p",
}


# =========================================================
# LOAD DATASET
# =========================================================

def load_dataset(
    file_path: str | Path,
) -> pd.DataFrame:
    """
    Load a CSV or Excel dataset without assuming
    that the first row contains the actual headers.
    """

    file_path = Path(file_path)

    if not file_path.exists():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    extension = file_path.suffix.lower()

    # -----------------------------------------------------
    # CSV
    # -----------------------------------------------------

    if extension == ".csv":

        return pd.read_csv(
            file_path,
            header=None,
            dtype=str,
            encoding="utf-8-sig",
        )

    # -----------------------------------------------------
    # Excel
    # -----------------------------------------------------

    if extension in {".xlsx", ".xls"}:

        return pd.read_excel(
            file_path,
            header=None,
            dtype=str,
        )

    # -----------------------------------------------------
    # Unsupported
    # -----------------------------------------------------

    raise ValueError(
        f"Unsupported dataset format: {extension}"
    )


# =========================================================
# BACKWARDS COMPATIBILITY
# =========================================================

def load_csv(
    file_path: str | Path,
) -> pd.DataFrame:
    """
    Backwards-compatible wrapper.

    Existing scripts such as dry_run_2025_26.py
    can continue using load_csv().
    """

    return load_dataset(
        file_path
    )


# =========================================================
# HEADER DETECTION
# =========================================================

def detect_header_row(
    df: pd.DataFrame,
) -> int:
    """
    Detect the row containing the actual column headers.

    Uses known anchor fields instead of assuming
    a fixed row number.
    """

    best_row = None

    best_score = 0

    for index, row in df.iterrows():

        values = {
            str(value).strip().lower()
            for value in row.tolist()
            if pd.notna(value)
        }

        score = len(
            values.intersection(
                HEADER_ANCHORS
            )
        )

        if score > best_score:

            best_score = score

            best_row = index

    if (
        best_row is None
        or best_score < 3
    ):

        raise ValueError(
            "Could not reliably detect the header row."
        )

    return int(best_row)


# =========================================================
# EXTRACT TABLE
# =========================================================

def extract_table(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    """
    Detect the header row and convert the raw dataframe
    into a normal tabular dataframe.
    """

    header_row = detect_header_row(
        df
    )

    headers = [

        str(column).strip()
        if pd.notna(column)
        else f"unnamed_{index}"

        for index, column
        in enumerate(
            df.iloc[header_row]
        )

    ]

    data = df.iloc[
        header_row + 1:
    ].copy()

    data.columns = headers

    # Remove completely empty rows
    data = data.dropna(
        how="all"
    )

    return (
        data.reset_index(
            drop=True
        ),
        header_row,
    )