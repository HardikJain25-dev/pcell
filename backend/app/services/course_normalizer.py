import re
import pandas as pd


def clean_course_text(value):
    if pd.isna(value):
        return None

    text = str(value).strip().lower()

    if not text:
        return None

    text = text.replace("&", " and ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def compact_course_text(value):
    """
    Remove punctuation and whitespace so that variants such as:

    B.Com (H)
    B.Com.(H)
    BCOM(H)
    bcomh

    can be compared consistently.
    """
    text = clean_course_text(value)

    if not text:
        return None

    return re.sub(r"[^a-z0-9+]", "", text)


def normalize_course(value):

    text = clean_course_text(value)

    if not text:
        return None

    compact = compact_course_text(value)

    # ==================================================
    # B.COM — HONS
    # ==================================================

    if compact.startswith("bcom"):

        if (
            "hons" in compact
            or compact in {
                "bcomh",
                "bcom(h)",
            }
            or compact.endswith("h")
        ):
            return "B.Com (Hons)"

        # ==================================================
        # B.COM — PROGRAMME
        # ==================================================

        if (
            "prog" in compact
            or compact in {
                "bcomp",
                "bcomp",
                "bcomp",
            }
        ):
            return "B.Com (Programme)"

        # Plain B.Com is ambiguous historically.
        # Treat it as Programme only when there is
        # no evidence that it is Hons.
        if compact == "bcom":
            return "B.Com (Programme)"

    # ==================================================
    # B.A. — PROGRAMME
    # ==================================================

    if compact in {
        "ba",
        "bap",
        "baprog",
        "baprogram",
        "baprogramme",
    }:
        return "B.A. (Programme)"

    if compact.startswith("baprog") or compact.startswith("baprogram"):
        return "B.A. (Programme)"

    # ==================================================
    # B.A. PROGRAMME COMBINATIONS
    # ==================================================

    if compact.startswith("baprog") or compact.startswith("baprogram"):
        return "B.A. (Programme)"

    # ==================================================
    # B.A. HONS ECONOMICS
    # ==================================================

    if (
        compact in {
            "baecohons",
            "baeconomics(h)",
            "baeconomicsh",
            "ecoh",
            "ecohons",
        }
        or "baecohons" in compact
        or "baeconomicsh" in compact
    ):
        return "B.A. (Hons) Economics"

    # ==================================================
    # B.A. HONS ENGLISH
    # ==================================================

    if (
        "baenglishh" in compact
        or compact == "englishhons"
    ):
        return "B.A. (Hons) English"

    # ==================================================
    # B.A. HONS HINDI
    # ==================================================

    if "bahindih" in compact:
        return "B.A. (Hons) Hindi"

    # ==================================================
    # B.A. HONS POLITICAL SCIENCE
    # ==================================================

    if (
     "bapolscienceh" in compact
     or "bapolschons" in compact
     or "BA pol sci hons" in compact
     or "bapolscienhons" in compact
     or compact in {
        "polschons",
        "polscihons",
    }
  ):
     return "B.A. (Hons) Political Science"
 
    # ==================================================
    # B.A. HONS SOCIOLOGY
    # ==================================================

    if (
        "basociologyh" in compact
        or "basociologyhons" in compact
    ):
        return "B.A. (Hons) Sociology"

    # ==================================================
    # GENERIC B.A. HONS
    # ==================================================

    if compact == "bahons":
        return "B.A. (Hons)"

    # ==================================================
    # BCA
    # ==================================================

    if compact == "bca":
        return "BCA"

    # ==================================================
    # B.SC — PHYSICAL SCIENCE + ELECTRONICS
    # ==================================================

    if (
        compact.startswith("bsc")
        and "physci" in compact
        and "electronics" in compact
    ):
        return "B.Sc. (Physical Science + Electronics)"

    # ==================================================
    # B.SC — PHYSICAL SCIENCE
    # ==================================================

    if (
        compact.startswith("bsc")
        and (
            "physci" in compact
            or "bscphysci" in compact
        )
    ):
        return "B.Sc. (Physical Science)"

    # ==================================================
    # B.SC — MATHEMATICS HONS
    # ==================================================

    if (
        compact.startswith("bscmaths")
        and (
            compact.endswith("h")
            or "hons" in compact
        )
    ):
        return "B.Sc. (Hons) Mathematics"

    # ==================================================
    # B.SC — MATHEMATICS
    # ==================================================

    if compact.startswith("bscmaths"):
        return "B.Sc. Mathematics"

    # ==================================================
    # B.SC — PROGRAMME
    # ==================================================

    if compact in {
        "bsc",
        "bscg",
        "bscprog",
    }:
        return "B.Sc. (Programme)"

    # ==================================================
    # SOCIAL WORK
    # ==================================================

    if compact == "bsocialwork":
        return "Social Work (Unresolved)"

    # ==================================================
    # FALLBACK
    # ==================================================

    return str(value).strip()


def normalize_courses(df):

    result = df.copy()

    if "course" not in result.columns:
        return result

    result["course"] = result["course"].apply(normalize_course)

    return result