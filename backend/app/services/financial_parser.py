import re
import pandas as pd


def _result(raw, minimum=None, maximum=None, period=None):
    return {
        "raw": raw,
        "min": minimum,
        "max": maximum,
        "period": period,
        "currency": "INR",
    }


def _parse_amount(value: str):
    """
    Parse values such as:
        5000
        10k
        2.5k
        1.2 lakh
    """
    value = value.strip().lower()

    try:
        if value.endswith("k"):
            return float(value[:-1]) * 1000

        if value.endswith("lakh"):
            return float(value[:-4]) * 100000

        if value.endswith("lac"):
            return float(value[:-3]) * 100000

        return float(value)

    except (ValueError, TypeError):
        return None


def parse_financial_value(value):

    if pd.isna(value):
        return _result(None)

    raw = str(value).strip()

    if not raw:
        return _result(raw)

    cleaned = raw.lower().strip()

    # --------------------------------------------------
    # CLEAN CURRENCY / FORMATTING
    # --------------------------------------------------

    cleaned = cleaned.replace("₹", "")
    cleaned = cleaned.replace("rs.", "")
    cleaned = cleaned.replace("rs", "")
    cleaned = cleaned.replace(",", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # --------------------------------------------------
    # UNPAID
    # --------------------------------------------------

    if cleaned in {
        "unpaid",
        "un-paid",
        "no stipend",
        "nil",
        "none",
    }:
        return _result(
            raw,
            minimum=0,
            maximum=0,
            period="unpaid",
        )

    # --------------------------------------------------
    # PERIOD
    # --------------------------------------------------

    period = None

    if re.search(r"\b(pm|per month|monthly|month)\b", cleaned):
        period = "monthly"
        cleaned = re.sub(
            r"\b(pm|per month|monthly|month)\b",
            "",
            cleaned,
        ).strip()

    elif re.search(r"\b(pa|per annum|per year|annual|yearly)\b", cleaned):
        period = "annual"
        cleaned = re.sub(
            r"\b(pa|per annum|per year|annual|yearly)\b",
            "",
            cleaned,
        ).strip()

    # --------------------------------------------------
    # LPA / LAKH
    # --------------------------------------------------

    lpa_match = re.fullmatch(
        r"([\d.]+)\s*(lpa|lac|lakh)",
        cleaned,
    )

    if lpa_match:

        amount = float(lpa_match.group(1)) * 100000

        return _result(
            raw,
            minimum=amount,
            maximum=amount,
            period="annual",
        )

    # --------------------------------------------------
    # RANGE
    #
    # Examples:
    # 2-10k
    # 8k-15k
    # 2500-10k
    # 10k-15k
    # --------------------------------------------------

        # Range values
    range_match = re.match(
        r"^\s*(\d+(?:\.\d+)?)\s*(k)?\s*[-–]\s*(\d+(?:\.\d+)?)\s*(k)?\s*$",
        cleaned,
        flags=re.IGNORECASE,
    )

    if range_match:
        first = float(range_match.group(1))
        first_has_k = bool(range_match.group(2))

        second = float(range_match.group(3))
        second_has_k = bool(range_match.group(4))

        # Convert thousands notation
        if first_has_k:
            first *= 1000
        elif first < 1000 and second_has_k:
            first *= 1000

        if second_has_k:
            second *= 1000
        elif second < 1000 and first_has_k:
            second *= 1000

        return _result(
            value,
            minimum=first,
            maximum=second,
            period=period,
        )

    # --------------------------------------------------
    # SINGLE AMOUNT
    #
    # Examples:
    # 5000
    # 10k
    # --------------------------------------------------

    single_match = re.fullmatch(
        r"([\d.]+)\s*(k)?",
        cleaned,
    )

    if single_match:

        amount = float(single_match.group(1))

        if single_match.group(2):
            amount *= 1000

        return _result(
            raw,
            minimum=amount,
            maximum=amount,
            period=period,
        )

    # --------------------------------------------------
    # UNKNOWN
    # --------------------------------------------------

    return _result(
        raw,
        period=period,
    )
