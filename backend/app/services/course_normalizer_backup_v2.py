import re
import pandas as pd


def clean_course_text(value):
    """
    Basic normalization of course text.

    Keeps the original meaning while standardizing:
    - case
    - whitespace
    - punctuation spacing
    """
    if pd.isna(value):
        return None

    text = str(value).strip()

    if not text:
        return None

    text = text.lower()

    text = text.replace("&", " and ")

    # Normalize common punctuation
    text = re.sub(r"[.]+", ".", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_course(value):
    """
    Convert historical course variants into canonical course names.

    Returns None for missing values.
    """

    text = clean_course_text(value)

    if not text:
        return None

    # --------------------------------------------------
    # B.COM (HONS)
    # --------------------------------------------------

    if (
        "b.com" in text
        or text.startswith("bcom")
    ):
        # Explicit Hons / H markers
        if (
            "hons" in text
            or "hons." in text
            or text.endswith(" h")
            or text in {
                "bcomh",
                "bcom h",
                "bcom(h)",
            }
        ):
            return "B.Com (Hons)"

        # Programme markers
        if (
            "prog" in text
            or text in {
                "bcom p",
                "bcomp",
                "bcom",
            }
        ):
            return "B.Com (Programme)"

    # --------------------------------------------------
    # B.A. PROGRAMME
    # --------------------------------------------------

    if text in {
        "ba",
        "ba prog",
        "ba prog.",
        "ba(p)",
        "ba program",
        "ba programme",
        "b.a. (p)",
    }:
        return "B.A. (Programme)"

    # B.A. Programme with combinations
    if text.startswith("ba prog") or text.startswith("ba program"):
        return "B.A. (Programme)"

    # --------------------------------------------------
    # B.A. HONS ECONOMICS
    # --------------------------------------------------

    if (
        "ba eco hons" in text
        or "ba economics (h)" in text
        or text in {
            "eco h",
            "eco hons",
        }
    ):
        return "B.A. (Hons) Economics"

    # --------------------------------------------------
    # B.A. HONS ENGLISH
    # --------------------------------------------------

    if (
        "ba english (h)" in text
        or text == "english hons"
    ):
        return "B.A. (Hons) English"

    # --------------------------------------------------
    # B.A. HONS HINDI
    # --------------------------------------------------

    if "ba hindi (h)" in text:
        return "B.A. (Hons) Hindi"

    # --------------------------------------------------
    # B.A. HONS POLITICAL SCIENCE
    # --------------------------------------------------

    if (
        "ba pol sci hons" in text
        or "ba pol science (h)" in text
        or text in {
            "pol sc hons",
            "pol sci hons",
            "pol sc. hons.",
            "pol sci. hons.",
        }
    ):
        return "B.A. (Hons) Political Science"

    # --------------------------------------------------
    # B.A. HONS SOCIOLOGY
    # --------------------------------------------------

    if (
        "ba sociology (h)" in text
        or "ba sociology hons" in text
    ):
        return "B.A. (Hons) Sociology"

    # --------------------------------------------------
    # B.A. HONS / OTHER
    # --------------------------------------------------

    if text == "ba(hons)":
        return "B.A. (Hons)"

    # --------------------------------------------------
    # BCA
    # --------------------------------------------------

    if text == "bca":
        return "BCA"

    # --------------------------------------------------
    # B.SC PHYSICAL SCIENCE + ELECTRONICS
    # --------------------------------------------------

    if (
        "bsc" in text
        and "phy sci" in text
        and "electronics" in text
    ):
        return "B.Sc. (Physical Science + Electronics)"

    # --------------------------------------------------
    # B.SC PHYSICAL SCIENCE
    # --------------------------------------------------

    if (
        "bsc" in text
        and (
            "phy sci" in text
            or "physci" in text
            or "phy.sci" in text
        )
    ):
        return "B.Sc. (Physical Science)"

    # --------------------------------------------------
    # B.SC MATHEMATICS HONS
    # --------------------------------------------------

    if (
        "bsc maths" in text
        and (
            "(h)" in text
            or "maths(h)" in text
        )
    ):
        return "B.Sc. (Hons) Mathematics"

    # --------------------------------------------------
    # B.SC MATHEMATICS
    # --------------------------------------------------

    if "bsc maths" in text:
        return "B.Sc. Mathematics"

    if text in {
        "bsc. maths",
        "bsc maths",
    }:
        return "B.Sc. Mathematics"

    # --------------------------------------------------
    # B.SC PROGRAMME
    # --------------------------------------------------

    if text in {
        "bsc",
        "b sc",
        "b.sc",
        "bsc(g)",
        "bscg",
        "bsc prog.",
        "bsc prog",
    }:
        return "B.Sc. (Programme)"

    # --------------------------------------------------
    # SOCIAL WORK
    # --------------------------------------------------

    if text == "b social work":
        return "Social Work (Unresolved)"

    # --------------------------------------------------
    # FALLBACK
    # --------------------------------------------------

    return str(value).strip()


def normalize_courses(df):
    """
    Normalize the course column in a DataFrame.

    The original `course` column is replaced with its
    canonical representation.
    """

    result = df.copy()

    if "course" not in result.columns:
        return result

    result["course"] = result["course"].apply(normalize_course)

    return result