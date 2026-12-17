import re
import pandas as pd


def clean_course_text(value):
    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    # Remove periods
    value = re.sub(r"\.", "", value)

    # Normalize brackets spacing
    value = re.sub(r"\(\s+", "(", value)
    value = re.sub(r"\s+\)", ")", value)

    # Normalize whitespace
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def normalize_course(value):
    value = clean_course_text(value)

    if value is None:
        return None

    # ==================================================
    # B.COM
    # ==================================================

    if "bcom" in value or "b com" in value:

        # ----------------------------------------------
        # B.Com Hons
        # ----------------------------------------------

        if (
        "bcom(h)" in value
        or "bcom (h)" in value
        or "bcom h" in value
        or "b com(h)" in value
        or "b com (h)" in value
        or "b com h" in value
        or any(word in value for word in [
        "hons",
        "hon",
        "honour",
        "honours",
        ])
         ):
          return "B.Com (Hons)"
 
        # ----------------------------------------------
        # B.Com Programme
        # ----------------------------------------------

        if (
            "bcom(p)" in value
            or "b com(p)" in value
            or "(p)" in value
            or "prog" in value
            or "program" in value
            or "programme" in value
        ):
            return "B.Com (Programme)"

        # ----------------------------------------------
        # Plain B.Com
        #
        # If the source simply says "B.Com" and does not
        # specify Hons, treat it as B.Com Programme.
        # ----------------------------------------------

        if value in {
            "bcom",
            "b com",
        }:
            return "B.Com (Programme)"


    # ==================================================
    # B.A.
    # ==================================================

    if "ba" in value or value.startswith("b a"):

        # ----------------------------------------------
        # B.A. Programme
        # ----------------------------------------------

        if (
            "ba(p)" in value
            or "ba (p)" in value
            or "(p)" in value
            or "programme" in value
            or "program" in value
            or "prog" in value
        ):
            return "B.A. (Programme)"

        # ----------------------------------------------
        # B.A. (Hons) English
        # ----------------------------------------------

        if (
            "english" in value
            and any(
                word in value
                for word in [
                    "hons",
                    "hon",
                    "honour",
                    "honours",
                ]
            )
        ):
            return "B.A. (Hons) English"

        # ----------------------------------------------
        # B.A. (Hons) Economics
        # ----------------------------------------------

        if (
            ("economics" in value or "economis" in value)
            and any(
                word in value
                for word in [
                    "hons",
                    "hon",
                    "honour",
                    "honours",
                ]
            )
        ):
            return "B.A. (Hons) Economics"

        # ----------------------------------------------
        # B.A. (Hons) History
        # ----------------------------------------------

        if (
            "history" in value
            and any(
                word in value
                for word in [
                    "hons",
                    "hon",
                    "honour",
                    "honours",
                ]
            )
        ):
            return "B.A. (Hons) History"


    # ==================================================
    # B.SC.
    # ==================================================

    if "bsc" in value or "b sc" in value:

        # ----------------------------------------------
        # B.Sc. (Hons)
        # ----------------------------------------------

        has_hons = any(
            word in value
            for word in [
                "hons",
                "hon",
                "honour",
                "honours",
            ]
        )

        # Explicit "(h)" / " h " abbreviation
        if (
            "bsc(h)" in value
            or "bsc h" in value
            or "b sc(h)" in value
            or "b sc h" in value
        ):
            has_hons = True

        if has_hons:

            if "mathematics" in value:
                return "B.Sc. (Hons) Mathematics"

            return "B.Sc. (Hons)"


        # ----------------------------------------------
        # B.Sc. Programme
        # ----------------------------------------------

        if any(
            word in value
            for word in [
                "prog",
                "program",
                "programme",
            ]
        ):

            if "chemistry" in value:
                return "B.Sc. (Programme) Chemistry"

            if "computer science" in value:
                return "B.Sc. (Programme) Computer Science"

            if "physical science" in value:
                return "B.Sc. (Programme) Physical Science"

            return "B.Sc. (Programme)"

        # ----------------------------------------------
        # B.Sc. Physical Science
        # ----------------------------------------------

        if "physical science" in value:
            return "B.Sc. (Programme) Physical Science"


    # ==================================================
    # ADD-ON COURSES
    # ==================================================

    if "add on course" in value:

        if (
            "digital" in value
            and "social media marketing" in value
        ):
            return (
                "Add-on Course: "
                "Digital and Social Media Marketing"
            )

        return "Add-on Course"


    # ==================================================
    # KNOWN PROGRAMME VARIANT
    # ==================================================

    if value == "ba (p) (eco + omsp)":
        return "B.A. (Programme)"


    # ==================================================
    # IMPORTANT
    # ==================================================
    # Do NOT guess ambiguous values.
    #
    # Example:
    # "economics hons"
    #
    # remains unresolved because the source does not
    # explicitly establish the degree.
    # ==================================================

    return value


def normalize_courses(df: pd.DataFrame):
    df = df.copy()

    if "course" in df.columns:
        df["course"] = df["course"].map(
            normalize_course
        )

    return df