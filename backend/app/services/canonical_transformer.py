import pandas as pd


REQUIRED_COLUMNS = {
    "name",
    "course",
}


def _clean_optional(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    return value if value else None


def _clean_id(value):
    return _clean_optional(value)


def _normalize_identity_value(value):
    value = _clean_optional(value)

    if value is None:
        return None

    return value.strip().lower()


def _build_student_identity_key(
    roll_no,
    email,
    contact_no,
    name,
    course_name,
    batch,
):
    """
    Build the strongest available dataset-local student identity.

    Priority:
        1. roll number
        2. email
        3. contact number
        4. name + course + batch

    No artificial roll numbers are generated.
    """

    normalized_roll = _normalize_identity_value(
        roll_no
    )

    if normalized_roll:
        return (
            "roll",
            normalized_roll,
        )

    normalized_email = _normalize_identity_value(
        email
    )

    if normalized_email:
        return (
            "email",
            normalized_email,
        )

    normalized_contact = _normalize_identity_value(
        contact_no
    )

    if normalized_contact:
        return (
            "contact",
            normalized_contact,
        )

    normalized_name = _normalize_identity_value(
        name
    )

    normalized_course = _normalize_identity_value(
        course_name
    )

    normalized_batch = _normalize_identity_value(
        batch
    )

    if normalized_name:
        return (
            "name_course_batch",
            normalized_name,
            normalized_course or "",
            normalized_batch or "",
        )

    return None


def _has_value(value):
    return _clean_optional(value) is not None


def _classify_opportunity_evidence(row):
    """
    Classify how much evidence exists that a row represents
    an actual internship/placement opportunity.

    PROFILE_ONLY:
        No opportunity evidence.

    FINANCIAL_ONLY:
        Only stipend/package information exists.

    PARTIAL:
        Some opportunity evidence exists, but not enough
        to call it strongly confirmed.

    EXPLICIT:
        Company + selection/verification evidence.
    """

    company = _clean_optional(
        row.get("company_name")
    )

    stipend = _clean_optional(
        row.get("stipend_package")
    )

    selection_date = _clean_optional(
        row.get("date_of_selection")
    )

    normalized_selection = _clean_optional(
        row.get("date_of_selection_normalized")
    )

    verification = _clean_optional(
        row.get("verification_link")
    )

    drive_date = _clean_optional(
        row.get("date_of_circulation_of_drive")
    )

    normalized_drive = _clean_optional(
        row.get(
            "date_of_circulation_of_drive_normalized"
        )
    )

    has_company = company is not None
    has_financial = stipend is not None

    has_selection = (
        selection_date is not None
        or normalized_selection is not None
    )

    has_verification = verification is not None

    has_drive = (
        drive_date is not None
        or normalized_drive is not None
    )

    # Strongest historical evidence
    if has_company and (
        has_selection
        or has_verification
    ):
        return "EXPLICIT"

    # Company itself is meaningful evidence
    if has_company:
        return "PARTIAL"

    # Selection/verification without company
    if has_selection or has_verification:
        return "PARTIAL"

    # Financial information without employer/outcome
    if has_financial:
        return "FINANCIAL_ONLY"

    # Drive date alone isn't enough to call this an opportunity
    if has_drive:
        return "PARTIAL"

    return "PROFILE_ONLY"


def _should_create_opportunity(
    row,
    dataset_type,
):
    """
    Decide whether the row should produce an opportunity.

    Historical 2022-23 data contains many profile-only rows,
    so only rows with actual opportunity evidence become
    opportunities.

    Modern placement/internship datasets continue to behave
    as before.
    """

    evidence_level = _classify_opportunity_evidence(
        row
    )

    # Historical dataset:
    #
    # Do NOT create opportunities for profile-only records.
    #
    # Financial-only records are retained as opportunities
    # because the source explicitly reports a financial value.
    #
    # This preserves source information without inventing
    # a company or selection outcome.

    if dataset_type == "internship":
        return evidence_level != "PROFILE_ONLY"

    if dataset_type == "placement":
        return evidence_level != "PROFILE_ONLY"

    if dataset_type in {
        "combined",
        "student_detail",
    }:
        return (
            evidence_level != "PROFILE_ONLY"
            and (
                _has_value(row.get("ip_type"))
                or _has_value(row.get("company_name"))
                or _has_value(row.get("stipend_package"))
                or _has_value(
                    row.get(
                        "date_of_selection"
                    )
                )
            )
        )

    return evidence_level != "PROFILE_ONLY"


def _get_opportunity_type(
    row,
    dataset_type,
):
    """
    Return the exact capitalization required by Turso:

        Internship
        Placement
    """

    if dataset_type == "internship":
        return "Internship"

    if dataset_type == "placement":
        return "Placement"

    source_type = _clean_optional(
        row.get("ip_type")
    )

    if source_type:
        normalized = source_type.lower()

        if "intern" in normalized:
            return "Internship"

        if "placement" in normalized:
            return "Placement"

    return None


def prepare_canonical_records(
    df: pd.DataFrame,
    academic_year_id: int,
    dataset_id: int,
    dataset_type: str,
) -> dict[str, list[dict]]:
    """
    Transform a cleaned/normalized dataset into canonical
    records.

    Returns:

        students
        companies
        courses
        opportunities

    Important historical rule:

        Student/profile records are preserved as students.

        Opportunity records are created only when the source
        contains opportunity evidence.
    """

    # --------------------------------------------------
    # 1. CHECK REQUIRED COLUMNS
    # --------------------------------------------------

    missing = sorted(
        REQUIRED_COLUMNS
        - set(df.columns)
    )

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    working = df.copy()

    # --------------------------------------------------
    # 2. LOOKUPS
    # --------------------------------------------------

    student_key_to_id = {}
    company_key_to_id = {}
    course_name_to_id = {}

    # --------------------------------------------------
    # 3. COLLECTIONS
    # --------------------------------------------------

    students = []
    companies = []
    courses = []
    opportunities = []

    next_student_id = 1
    next_company_id = 1
    next_course_id = 1
    next_opportunity_id = 1

    # --------------------------------------------------
    # 4. PROCESS ROWS
    # --------------------------------------------------

    for _, row in working.iterrows():

        # ==================================================
        # STUDENT
        # ==================================================

        roll_no = _clean_id(
            row.get("roll_no")
        )

        name = _clean_optional(
            row.get("name")
        )

        email = _clean_optional(
            row.get("email")
        )

        contact_no = _clean_optional(
            row.get("contact_no")
        )

        gender = _clean_optional(
            row.get("gender")
        )

        category = _clean_optional(
            row.get("category")
        )

        course_name = _clean_optional(
            row.get("course")
        )

        batch = _clean_optional(
            row.get("batch")
        )

        student_identity_key = (
            _build_student_identity_key(
                roll_no=roll_no,
                email=email,
                contact_no=contact_no,
                name=name,
                course_name=course_name,
                batch=batch,
            )
        )

        student_id = None

        if student_identity_key is not None:

            if (
                student_identity_key
                not in student_key_to_id
            ):

                student_id = next_student_id

                student_key_to_id[
                    student_identity_key
                ] = student_id

                students.append(
                    {
                        "id": student_id,
                        "roll_no": roll_no,
                        "name": name,
                        "email": email,
                        "contact_no": contact_no,
                        "gender": gender,
                        "category": category,
                        "course_name": course_name,
                        "batch": batch,
                    }
                )

                next_student_id += 1

            else:

                student_id = (
                    student_key_to_id[
                        student_identity_key
                    ]
                )

        # ==================================================
        # COURSE
        # ==================================================

        course_id = None

        if course_name is not None:

            course_key = (
                course_name
                .strip()
                .lower()
            )

            if (
                course_key
                not in course_name_to_id
            ):

                course_id = next_course_id

                course_name_to_id[
                    course_key
                ] = course_id

                courses.append(
                    {
                        "id": course_id,
                        "name": course_name,
                        "course_group": None,
                        "active": 1,
                    }
                )

                next_course_id += 1

            else:

                course_id = (
                    course_name_to_id[
                        course_key
                    ]
                )

        # ==================================================
        # COMPANY
        # ==================================================

        company_name = _clean_optional(
            row.get("company_name")
        )

        company_match_key = _clean_optional(
            row.get("company_match_key")
        )

        company_id = None

        if company_name is not None:

            match_key = (
                company_match_key
                or company_name
                .strip()
                .lower()
                .replace(" ", "")
            )

            if (
                match_key
                not in company_key_to_id
            ):

                company_id = next_company_id

                company_key_to_id[
                    match_key
                ] = company_id

                companies.append(
                    {
                        "id": company_id,
                        "name": company_name,
                        "match_key": match_key,
                    }
                )

                next_company_id += 1

            else:

                company_id = (
                    company_key_to_id[
                        match_key
                    ]
                )

        # ==================================================
        # OPPORTUNITY EVIDENCE
        # ==================================================

        evidence_level = (
            _classify_opportunity_evidence(
                row
            )
        )

        should_create = (
            _should_create_opportunity(
                row=row,
                dataset_type=dataset_type,
            )
        )

        # ==================================================
        # OPPORTUNITY
        # ==================================================

        if should_create:

            opportunity_type = (
                _get_opportunity_type(
                    row=row,
                    dataset_type=dataset_type,
                )
            )

            profile = _clean_optional(
                row.get("profile")
            )

            selection_date = row.get(
                "date_of_selection_normalized"
            )

            drive_date = row.get(
                "date_of_circulation_of_drive_normalized"
            )

            def as_iso_date(value):

                if pd.isna(value):
                    return None

                if hasattr(
                    value,
                    "isoformat",
                ):
                    return value.isoformat()

                return _clean_optional(
                    value
                )

            opportunities.append(
                {
                    "id": next_opportunity_id,

                    "student_id": student_id,

                    "company_id": company_id,

                    "academic_year_id": academic_year_id,

                    "course_id": course_id,

                    "dataset_id": dataset_id,

                    "opportunity_type": (
                        opportunity_type
                    ),

                    "profile": profile,

                    "financial_min": row.get(
                        "financial_min"
                    ),

                    "financial_max": row.get(
                        "financial_max"
                    ),

                    "financial_currency": (
                        _clean_optional(
                            row.get(
                                "financial_currency"
                            )
                        )
                    ),

                    "financial_period": (
                        _clean_optional(
                            row.get(
                                "financial_period"
                            )
                        )
                    ),

                    "selection_date": (
                        as_iso_date(
                            selection_date
                        )
                    ),

                    "drive_date": (
                        as_iso_date(
                            drive_date
                        )
                    ),

                    # Useful for historical auditability.
                    "evidence_level": (
                        evidence_level
                    ),
                }
            )

            next_opportunity_id += 1

    # ==================================================
    # RETURN
    # ==================================================

    return {
        "students": students,
        "companies": companies,
        "courses": courses,
        "opportunities": opportunities,
    }
