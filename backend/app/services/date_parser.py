import re
from datetime import date
import pandas as pd


MONTHS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feburary": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}


def parse_academic_year(academic_year: str):

    if not academic_year:
        raise ValueError("Academic year is required.")

    match = re.fullmatch(
        r"(\d{4})\s*[-/]\s*(\d{2}|\d{4})",
        str(academic_year).strip(),
    )

    if not match:
        raise ValueError(
            f"Invalid academic year format: {academic_year}"
        )

    start_year = int(match.group(1))
    end_part = match.group(2)

    if len(end_part) == 2:
        end_year = (
            (start_year // 100) * 100
            + int(end_part)
        )
    else:
        end_year = int(end_part)

    return start_year, end_year


def clean_date_text(value):

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    value = value.lower()

    # Remove ordinal suffixes:
    # 1st -> 1
    # 2nd -> 2
    # 3rd -> 3
    # 4th -> 4

    value = re.sub(
        r"(\d{1,2})(st|nd|rd|th)",
        r"\1",
        value,
    )

    value = value.replace("feburary", "february")

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def parse_date(value, academic_year=None, default_period="start"):
    """
    Parse both:

        Jan 31, 2023
        Feb 13, 2023
        18 february
        19 feb

    Full dates are parsed directly.

    Day/month-only values use academic-year context.
    """

    value = clean_date_text(value)

    if value is None:
        return None

    # --------------------------------------------------
    # FULL DATE
    # --------------------------------------------------

    parsed = pd.to_datetime(
        value,
        errors="coerce",
    )

    if not pd.isna(parsed):

        return parsed.date()

    # --------------------------------------------------
    # DAY + MONTH WITHOUT YEAR
    # --------------------------------------------------

    value_without_punctuation = value.replace(",", " ")

    value_without_punctuation = re.sub(
        r"\s+",
        " ",
        value_without_punctuation,
    ).strip()

    match = re.fullmatch(
        r"(\d{1,2})\s+([a-z]+)",
        value_without_punctuation,
    )

    if not match:
        return None

    if academic_year is None:
        return None

    day = int(match.group(1))

    month_name = match.group(2)

    month = MONTHS.get(month_name)

    if month is None:
        return None

    start_year, end_year = parse_academic_year(
        academic_year
    )

    if month >= 7:
        year = start_year
    else:
        year = end_year

    try:
        return date(
            year,
            month,
            day,
        )

    except ValueError:
        return None


def normalize_date_column(
    df: pd.DataFrame,
    column: str,
    academic_year: str,
):

    df = df.copy()

    if column not in df.columns:
        return df

    normalized_column = (
        f"{column}_normalized"
    )

    df[normalized_column] = df[column].map(
        lambda value: parse_date(
            value,
            academic_year=academic_year,
        )
    )

    return df
