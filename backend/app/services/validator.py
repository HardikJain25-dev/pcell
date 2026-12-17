import pandas as pd


VALID_IP_TYPES = {
    "internship",
    "placement",
}


# --------------------------------------------------
# DATASET FIELD DEFINITIONS
# --------------------------------------------------

REQUIRED_STUDENT_COLUMNS = {
    "name",
    "course",
    "company_name",
}


OPTIONAL_STUDENT_COLUMNS = {
    "roll_no",
    "email",
    "contact_no",
    "gender",
    "category",
    "batch",
    "profile",
    "name_and_contact_details_of_employer",
    "stipend_package",
    "date_of_circulation_of_drive",
    "date_of_selection",
    "offer_letter",
    "verification_link",
    "ip_type",
}


def validate_dataframe(
    df: pd.DataFrame,
    dataset_type: str,
) -> dict:

    errors = []
    warnings = []
    info = []

    # --------------------------------------------------
    # BASIC DATASET INFORMATION
    # --------------------------------------------------

    rows = len(df)
    columns = len(df.columns)

    info.append(
        f"Dataset contains {rows} records and {columns} columns."
    )

    # --------------------------------------------------
    # EXACT DUPLICATE ROWS
    # --------------------------------------------------

    duplicate_rows = int(
        df.duplicated().sum()
    )

    if duplicate_rows > 0:

        warnings.append(
            f"{duplicate_rows} exact duplicate rows found."
        )

    else:

        info.append(
            "No exact duplicate rows found."
        )

    # --------------------------------------------------
    # REQUIRED COLUMNS
    # --------------------------------------------------

    missing_required_columns = []

    for column in REQUIRED_STUDENT_COLUMNS:

        if column not in df.columns:

            missing_required_columns.append(
                column
            )

            errors.append(
                f"Required column missing: {column}"
            )

    # --------------------------------------------------
    # OPTIONAL COLUMN AVAILABILITY
    # --------------------------------------------------

    available_optional = []
    missing_optional = []

    for column in OPTIONAL_STUDENT_COLUMNS:

        if column in df.columns:

            available_optional.append(
                column
            )

        else:

            missing_optional.append(
                column
            )

    if available_optional:

        info.append(
            "Optional fields available: "
            + ", ".join(
                sorted(available_optional)
            )
        )

    if missing_optional:

        info.append(
            "Optional fields not available: "
            + ", ".join(
                sorted(missing_optional)
            )
        )

    # --------------------------------------------------
    # MISSING VALUES IN REQUIRED COLUMNS
    # --------------------------------------------------

    for column in REQUIRED_STUDENT_COLUMNS:

        if column not in df.columns:
            continue

        missing = int(
            df[column].isna().sum()
        )

        if missing > 0:

            warnings.append(
                f"{column}: {missing} missing values."
            )

    # --------------------------------------------------
    # FIELD COVERAGE INFORMATION
    # --------------------------------------------------

    coverage_fields = [
        "roll_no",
        "email",
        "contact_no",
        "gender",
        "category",
        "batch",
        "profile",
        "stipend_package",
        "date_of_circulation_of_drive",
        "date_of_selection",
        "offer_letter",
        "verification_link",
    ]

    for column in coverage_fields:

        if column not in df.columns:
            continue

        total = len(df)

        if total == 0:
            continue

        available = int(
            df[column].notna().sum()
        )

        percentage = (
            available / total
        ) * 100

        info.append(
            f"{column}: {available}/{total} "
            f"records populated ({percentage:.1f}%)."
        )

    # --------------------------------------------------
    # OPPORTUNITY TYPE
    # --------------------------------------------------

    if dataset_type == "internship":

        info.append(
            "Dataset context: internship. "
            "Opportunity type will be assigned automatically."
        )

    elif dataset_type == "placement":

        info.append(
            "Dataset context: placement. "
            "Opportunity type will be assigned automatically."
        )

    elif dataset_type == "combined":

        if "ip_type" not in df.columns:

            errors.append(
                "Combined dataset requires an opportunity "
                "type column such as I/P."
            )

        else:

            normalized_ip_types = (
                df["ip_type"]
                .dropna()
                .astype(str)
                .str.strip()
                .str.lower()
            )

            invalid_types = (
                normalized_ip_types[
                    ~normalized_ip_types.isin(
                        VALID_IP_TYPES
                    )
                ]
                .unique()
            )

            if len(invalid_types) > 0:

                errors.append(
                    "Invalid opportunity types: "
                    + ", ".join(
                        map(str, invalid_types)
                    )
                )

            missing_ip_type = int(
                df["ip_type"].isna().sum()
            )

            if missing_ip_type > 0:

                errors.append(
                    "Combined dataset contains "
                    f"{missing_ip_type} records with "
                    "missing opportunity type."
                )

    elif dataset_type == "student_detail":

        if "ip_type" in df.columns:

            normalized_ip_types = (
                df["ip_type"]
                .dropna()
                .astype(str)
                .str.strip()
                .str.lower()
            )

            invalid_types = (
                normalized_ip_types[
                    ~normalized_ip_types.isin(
                        VALID_IP_TYPES
                    )
                ]
                .unique()
            )

            if len(invalid_types) > 0:

                errors.append(
                    "Invalid opportunity types: "
                    + ", ".join(
                        map(str, invalid_types)
                    )
                )

            missing_ip_type = int(
                df["ip_type"].isna().sum()
            )

            if missing_ip_type > 0:

                warnings.append(
                    "student_detail dataset contains "
                    f"{missing_ip_type} records with "
                    "missing opportunity type."
                )

        else:

            info.append(
                "student_detail dataset does not "
                "contain an opportunity type column."
            )

    elif dataset_type == "company_detail":

        # Company-detail datasets are handled separately
        # from student-level opportunity datasets.

        info.append(
            "Dataset context: company/recruitment drive."
        )

    elif dataset_type == "registration":

        info.append(
            "Dataset context: registration/participation."
        )

    else:

        errors.append(
            f"Unsupported dataset type: {dataset_type}"
        )

    # --------------------------------------------------
    # UNRESOLVED COURSES
    # --------------------------------------------------

    if "course" in df.columns:

        unresolved_courses = []

        for course in (
            df["course"]
            .dropna()
            .unique()
        ):

            course_text = str(course).strip().lower()

            if (
                course_text.startswith("ba ")
                or course_text.startswith("bcom")
                or course_text.startswith("bsc")
                or course_text == "economics hons"
            ):

                unresolved_courses.append(
                    course
                )

        if unresolved_courses:

            warnings.append(
                "Potentially unresolved course values: "
                + ", ".join(
                    map(str, unresolved_courses)
                )
            )

    # --------------------------------------------------
    # MISSING FINANCIAL VALUES
    # --------------------------------------------------

    if "stipend_package" in df.columns:

        missing_financial = int(
            df["stipend_package"]
            .isna()
            .sum()
        )

        if missing_financial > 0:

            warnings.append(
                "stipend_package: "
                f"{missing_financial} missing values."
            )

    else:

        info.append(
            "Financial value column is not available "
            "in this dataset."
        )

    # --------------------------------------------------
    # MISSING DATES
    # --------------------------------------------------

    for date_column in [
        "date_of_circulation_of_drive",
        "date_of_selection",
    ]:

        if date_column not in df.columns:

            continue

        missing_dates = int(
            df[date_column]
            .isna()
            .sum()
        )

        if missing_dates > 0:

            warnings.append(
                f"{date_column}: "
                f"{missing_dates} missing values."
            )

    # --------------------------------------------------
    # MULTIPLE RECORDS PER STUDENT
    # --------------------------------------------------

    if "roll_no" in df.columns:

        valid_roll_numbers = (
            df["roll_no"]
            .dropna()
            .astype(str)
            .str.strip()
        )

        if len(valid_roll_numbers) > 0:

            duplicate_students = (
                valid_roll_numbers
                .value_counts()
            )

            multiple_record_students = (
                duplicate_students[
                    duplicate_students > 1
                ]
            )

            if len(multiple_record_students) > 0:

                warnings.append(
                    f"{len(multiple_record_students)} "
                    "students have multiple records. "
                    "These may represent multiple legitimate "
                    "opportunities."
                )

    else:

        info.append(
            "Roll number is not available; "
            "student-level identity matching will be limited."
        )

    # --------------------------------------------------
    # FINAL STATUS
    # --------------------------------------------------

    if errors:

        validation_status = "failed"

    elif warnings:

        validation_status = "warning"

    else:

        validation_status = "passed"

    return {
        "errors": errors,
        "warnings": warnings,
        "info": info,
        "rows_count": rows,
        "columns_count": columns,
        "duplicate_rows": duplicate_rows,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "validation_status": validation_status,
    }