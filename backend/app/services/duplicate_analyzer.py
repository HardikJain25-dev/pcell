import pandas as pd


def normalize_match_value(value):
    """
    Normalize a value for conservative matching.

    Missing values become an empty string.
    """
    if pd.isna(value):
        return ""

    return str(value).strip().lower()


def has_value(value):
    """
    Return True if a value is actually present.
    """
    return normalize_match_value(value) != ""


def build_opportunity_key(df: pd.DataFrame) -> pd.Series:
    """
    Build an opportunity fingerprint using fields that are available.

    This is used ONLY for detecting potentially duplicated records.
    It does NOT delete, merge, or reject records.

    Identity strength:
        roll_no       -> strongest
        email/contact -> strong
        name/course   -> weak/conservative

    Missing roll numbers are completely valid.
    """

    key_df = pd.DataFrame(index=df.index)

    # Use only columns that actually exist.
    preferred_columns = [
        "roll_no",
        "email",
        "contact_no",
        "name",
        "course",
        "batch",
        "company_match_key",
        "ip_type",
        "financial_min",
        "financial_max",
        "date_of_selection_normalized",
    ]

    for column in preferred_columns:
        if column in df.columns:
            key_df[column] = df[column]
        else:
            key_df[column] = ""

    # Normalize everything before building the fingerprint.
    for column in key_df.columns:
        key_df[column] = key_df[column].map(
            normalize_match_value
        )

    return key_df.astype(str).agg("|".join, axis=1)


def find_domain_duplicates(df: pd.DataFrame):
    """
    Find potentially duplicated opportunity records.

    Important:
    - Missing roll numbers are allowed.
    - A missing roll number does NOT cause validation failure.
    - Records are never deleted or merged.
    - Students can legitimately have multiple opportunities.
    """

    df = df.copy()

    df["opportunity_key"] = build_opportunity_key(df)

    # Determine whether we have a strong identity field.
    strong_identity = pd.Series(
        False,
        index=df.index,
    )

    if "roll_no" in df.columns:
        strong_identity |= df["roll_no"].map(has_value)

    if "email" in df.columns:
        strong_identity |= df["email"].map(has_value)

    if "contact_no" in df.columns:
        strong_identity |= df["contact_no"].map(has_value)

    # Exact opportunity fingerprint duplicates.
    duplicate_mask = (
        df["opportunity_key"].duplicated(keep=False)
        & strong_identity
    )

    duplicates = (
        df[duplicate_mask]
        .sort_values("opportunity_key")
    )

    return duplicates


def classify_domain_duplicates(df: pd.DataFrame):
    """
    Classify potential duplicate opportunity records.

    IMPORTANT:
    This function does not decide that a student/opportunity
    should actually be deleted.

    Classification:
        LIKELY_DUPLICATE
            Strong identity matches and opportunity details also match.

        IDENTITY_CONFLICT
            Strong identity information is present but names differ.

        POTENTIAL_MATCH
            Only weak identity information is available.
    """

    duplicates = find_domain_duplicates(df)

    if duplicates.empty:
        return pd.DataFrame(
            columns=[
                "opportunity_key",
                "records",
                "classification",
            ]
        )

    results = []

    for key, group in duplicates.groupby(
        "opportunity_key"
    ):

        names = []

        if "name" in group.columns:
            names = (
                group["name"]
                .dropna()
                .map(normalize_match_value)
                .loc[lambda x: x != ""]
                .unique()
            )

        # If strong identity fields are available and names
        # agree, this is a likely duplicate.
        if len(names) <= 1:
            classification = "LIKELY_DUPLICATE"
        else:
            classification = "IDENTITY_CONFLICT"

        results.append(
            {
                "opportunity_key": key,
                "records": len(group),
                "classification": classification,
            }
        )

    return pd.DataFrame(results)


def analyze_student_records(df: pd.DataFrame):
    """
    Identify students who have multiple opportunity records.

    This is NOT a duplicate detector.

    A student having multiple records can be completely legitimate,
    for example:

        Student A -> Internship at Company X
        Student A -> Internship at Company Y
        Student A -> Placement at Company Z

    Therefore this function only reports the pattern.
    """

    # Historical datasets may not contain roll numbers.
    if "roll_no" not in df.columns:
        return pd.DataFrame(
            columns=[
                "roll_no",
                "record_count",
            ]
        )

    working = df.copy()

    # Remove missing roll numbers from this particular analysis.
    working = working[
        working["roll_no"].map(has_value)
    ]

    if working.empty:
        return pd.DataFrame(
            columns=[
                "roll_no",
                "record_count",
            ]
        )

    student_counts = (
        working
        .groupby("roll_no")
        .size()
        .reset_index(name="record_count")
    )

    return student_counts[
        student_counts["record_count"] > 1
    ].sort_values(
        "record_count",
        ascending=False,
    )