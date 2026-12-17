from __future__ import annotations

import math
from typing import Any

from app.db.turso import get_connection


def import_canonical_data(
    canonical_data: dict[str, Any],
    academic_year_id: int,
    dataset_id: int,
) -> dict[str, int]:
    """
    Import validated canonical dataset data into Turso.

    Expected canonical_data structure:

    {
        "students": [...],
        "companies": [...],
        "courses": [...],
        "opportunities": [...]
    }

    Safety:
    - Dataset must exist.
    - Dataset must belong to the supplied academic year.
    - Dataset must have status='validated'.
    - Published datasets cannot be imported.
    - A dataset cannot be imported twice.
    - Entire import runs inside one transaction.
    - Any failure rolls back the complete import.

    Historical-data support:
    - roll_no is optional because older datasets may not contain it.
    - financial_min / financial_max are optional.
    - None, NaN and infinite financial values are treated as missing.
    - Missing financial values are stored as SQL NULL.
    """

    students = canonical_data.get("students", [])
    companies = canonical_data.get("companies", [])
    courses = canonical_data.get("courses", [])
    opportunities = canonical_data.get("opportunities", [])

    connection = get_connection()

    try:
        # =========================================================
        # DATASET SAFETY CHECKS
        # =========================================================

        dataset = connection.execute(
            """
            SELECT
                id,
                academic_year_id,
                status,
                published_at
            FROM datasets
            WHERE id = ?
            """,
            (dataset_id,),
        ).fetchone()

        if dataset is None:
            raise ValueError(
                f"Dataset {dataset_id} does not exist."
            )

        dataset_academic_year_id = dataset[1]
        dataset_status = dataset[2]
        dataset_published_at = dataset[3]

        if dataset_academic_year_id != academic_year_id:
            raise ValueError(
                f"Dataset {dataset_id} does not belong to "
                f"academic year {academic_year_id}."
            )

        if dataset_status != "validated":
            raise ValueError(
                f"Dataset {dataset_id} must be validated "
                f"before import. Current status: "
                f"{dataset_status}"
            )

        if dataset_published_at is not None:
            raise ValueError(
                f"Dataset {dataset_id} is already published."
            )

        # =========================================================
        # PREVENT DUPLICATE IMPORT
        # =========================================================

        existing = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE dataset_id = ?
            """,
            (dataset_id,),
        ).fetchone()[0]

        if existing:
            raise ValueError(
                f"Dataset {dataset_id} already has "
                f"{existing} imported opportunities."
            )

        # =========================================================
        # BEGIN TRANSACTION
        # =========================================================

        connection.execute("BEGIN")

        # =========================================================
        # COURSES
        # =========================================================

        course_id_map: dict[int, int] = {}

        for course in courses:
            name = course.get("name")

            if not name:
                raise ValueError(
                    "Course record is missing name."
                )

            name = str(name).strip()

            if not name:
                raise ValueError(
                    "Course record contains an empty name."
                )

            # Reuse existing normalized course if possible.
            existing_course = connection.execute(
                """
                SELECT id
                FROM courses
                WHERE LOWER(name) = LOWER(?)
                LIMIT 1
                """,
                (name,),
            ).fetchone()

            if existing_course:
                real_id = existing_course[0]

            else:
                cursor = connection.execute(
                    """
                    INSERT INTO courses (
                        name,
                        course_group,
                        active
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        name,
                        course.get("course_group"),
                        course.get("active", 1),
                    ),
                )

                real_id = cursor.lastrowid

            course_id_map[course["id"]] = real_id

        # =========================================================
        # COMPANIES
        # =========================================================

        company_id_map: dict[int, int] = {}

        for company in companies:
            name = company.get("name")
            match_key = company.get("match_key")

            if not name:
                raise ValueError(
                    "Company record is missing name."
                )

            if not match_key:
                raise ValueError(
                    f"Company '{name}' is missing match_key."
                )

            name = str(name).strip()
            match_key = str(match_key).strip()

            if not name:
                raise ValueError(
                    "Company record contains an empty name."
                )

            if not match_key:
                raise ValueError(
                    f"Company '{name}' has an empty match_key."
                )

            # Reuse existing company if possible.
            existing_company = connection.execute(
                """
                SELECT id
                FROM companies
                WHERE match_key = ?
                LIMIT 1
                """,
                (match_key,),
            ).fetchone()

            if existing_company:
                real_id = existing_company[0]

            else:
                cursor = connection.execute(
                    """
                    INSERT INTO companies (
                        name,
                        match_key
                    )
                    VALUES (?, ?)
                    """,
                    (
                        name,
                        match_key,
                    ),
                )

                real_id = cursor.lastrowid

            company_id_map[company["id"]] = real_id

        # =========================================================
        # STUDENTS
        # =========================================================

        student_id_map: dict[int, int] = {}

        for student in students:

            # -----------------------------------------------------
            # Roll number is optional.
            #
            # Older datasets such as 2022-23 do not contain
            # roll numbers.
            # -----------------------------------------------------

            roll_no = student.get("roll_no")

            if roll_no is not None:
                roll_no = str(roll_no).strip() or None

            # -----------------------------------------------------
            # Resolve course
            # -----------------------------------------------------

            course_id = None

            course_name = student.get("course_name")

            if course_name:
                course_name = str(course_name).strip()

                course_row = connection.execute(
                    """
                    SELECT id
                    FROM courses
                    WHERE LOWER(name) = LOWER(?)
                    LIMIT 1
                    """,
                    (course_name,),
                ).fetchone()

                if course_row:
                    course_id = course_row[0]

            # -----------------------------------------------------
            # Check whether student already exists
            # -----------------------------------------------------

            existing_student = None

            # NULL roll numbers cannot identify a student.
            # Only use roll number for matching when available.
            if roll_no is not None:
                existing_student = connection.execute(
                    """
                    SELECT id
                    FROM students
                    WHERE roll_no = ?
                    LIMIT 1
                    """,
                    (roll_no,),
                ).fetchone()

            if existing_student:

                real_id = existing_student[0]

                # -------------------------------------------------
                # Update existing student
                # -------------------------------------------------

                connection.execute(
                    """
                    UPDATE students
                    SET
                        name = ?,
                        email = ?,
                        contact_no = ?,
                        gender = ?,
                        category = ?,
                        course_id = ?,
                        batch = ?
                    WHERE id = ?
                    """,
                    (
                        student.get("name"),
                        student.get("email"),
                        student.get("contact_no"),
                        student.get("gender"),
                        student.get("category"),
                        course_id,
                        student.get("batch"),
                        real_id,
                    ),
                )

            else:

                # -------------------------------------------------
                # Insert new student
                # -------------------------------------------------

                cursor = connection.execute(
                    """
                    INSERT INTO students (
                        roll_no,
                        name,
                        email,
                        contact_no,
                        gender,
                        category,
                        course_id,
                        batch
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        roll_no,
                        student.get("name"),
                        student.get("email"),
                        student.get("contact_no"),
                        student.get("gender"),
                        student.get("category"),
                        course_id,
                        student.get("batch"),
                    ),
                )

                real_id = cursor.lastrowid

            student_id_map[student["id"]] = real_id

        # =========================================================
        # OPPORTUNITIES
        # =========================================================

        inserted_opportunities = 0

        OPPORTUNITY_TYPE_MAP = {
            "internship": "Internship",
            "placement": "Placement",
        }

        for opportunity in opportunities:

            # -----------------------------------------------------
            # Opportunity type
            # -----------------------------------------------------

            opportunity_type = opportunity.get(
                "opportunity_type"
            )

            if not opportunity_type:
                raise ValueError(
                    f"Opportunity {opportunity.get('id')} "
                    "has no opportunity_type."
                )

            opportunity_type = str(
                opportunity_type
            ).strip().lower()

            if opportunity_type not in OPPORTUNITY_TYPE_MAP:
                raise ValueError(
                    f"Invalid opportunity_type "
                    f"'{opportunity_type}' for opportunity "
                    f"{opportunity.get('id')}."
                )

            opportunity_type = OPPORTUNITY_TYPE_MAP[
                opportunity_type
            ]

            # -----------------------------------------------------
            # Resolve student
            # -----------------------------------------------------

            student_id = None

            if opportunity.get("student_id") is not None:

                student_id = student_id_map.get(
                    opportunity["student_id"]
                )

                if student_id is None:
                    raise ValueError(
                        f"Could not resolve student "
                        f"{opportunity.get('student_id')} "
                        f"for opportunity "
                        f"{opportunity.get('id')}."
                    )

            # -----------------------------------------------------
            # Resolve company
            # -----------------------------------------------------

            company_id = None

            if opportunity.get("company_id") is not None:

                company_id = company_id_map.get(
                    opportunity["company_id"]
                )

                if company_id is None:
                    raise ValueError(
                        f"Could not resolve company "
                        f"{opportunity.get('company_id')} "
                        f"for opportunity "
                        f"{opportunity.get('id')}."
                    )

            # -----------------------------------------------------
            # Resolve course
            # -----------------------------------------------------

            course_id = None

            if opportunity.get("course_id") is not None:

                course_id = course_id_map.get(
                    opportunity["course_id"]
                )

                if course_id is None:
                    raise ValueError(
                        f"Could not resolve course "
                        f"{opportunity.get('course_id')} "
                        f"for opportunity "
                        f"{opportunity.get('id')}."
                    )

            # -----------------------------------------------------
            # Financial values
            # -----------------------------------------------------

            financial_min = opportunity.get(
                "financial_min"
            )

            financial_max = opportunity.get(
                "financial_max"
            )

            def clean_financial_value(
                value: Any,
            ) -> float | None:
                """
                Convert a financial value into a valid float.

                None:
                    Missing value.

                NaN:
                    Missing/invalid numeric value.

                Infinity:
                    Invalid numeric value.

                All invalid/missing values become None so they
                can be stored as SQL NULL.

                IMPORTANT:
                Missing financial information is NOT converted
                to zero because zero has a different meaning
                from missing.
                """

                if value is None:
                    return None

                try:
                    numeric_value = float(value)
                except (TypeError, ValueError):
                    return None

                if math.isnan(numeric_value):
                    return None

                if math.isinf(numeric_value):
                    return None

                return numeric_value

            financial_min = clean_financial_value(
                financial_min
            )

            financial_max = clean_financial_value(
                financial_max
            )

            # -----------------------------------------------------
            # Remaining opportunity values
            # -----------------------------------------------------

            profile = opportunity.get("profile")

            financial_currency = opportunity.get(
                "financial_currency"
            )

            financial_period = opportunity.get(
                "financial_period"
            )

            selection_date = opportunity.get(
                "selection_date"
            )

            drive_date = opportunity.get(
                "drive_date"
            )

            evidence_level = opportunity.get(
                "evidence_level",
                "UNKNOWN",
            )

            verification_link = opportunity.get(
                "verification_link"
            )

            # -----------------------------------------------------
            # Insert opportunity
            #
            # We deliberately use SQL NULL literals for missing
            # financial values instead of passing None as a REAL
            # parameter.
            #
            # This keeps:
            #
            # missing = NULL
            # unpaid  = 0
            #
            # as two different meanings.
            # -----------------------------------------------------

            if (
                financial_min is not None
                and financial_max is not None
            ):

                connection.execute(
                    """
                    INSERT INTO opportunities (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_min,
                        financial_max,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?,
                        ?, ?,
                        ?, ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_min,
                        financial_max,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link,
                    ),
                )

            elif financial_min is not None:

                connection.execute(
                    """
                    INSERT INTO opportunities (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_min,
                        financial_max,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?,
                        ?,
                        NULL,
                        ?, ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_min,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link,
                    ),
                )

            elif financial_max is not None:

                connection.execute(
                    """
                    INSERT INTO opportunities (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_min,
                        financial_max,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?,
                        NULL,
                        ?,
                        ?, ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_max,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link,
                    ),
                )

            else:

                connection.execute(
                    """
                    INSERT INTO opportunities (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_min,
                        financial_max,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?,
                        NULL,
                        NULL,
                        ?, ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        student_id,
                        company_id,
                        academic_year_id,
                        course_id,
                        dataset_id,
                        opportunity_type,
                        profile,
                        financial_currency,
                        financial_period,
                        selection_date,
                        drive_date,
                        evidence_level,
                        verification_link,
                    ),
                )

            inserted_opportunities += 1

        # =========================================================
        # COMMIT
        # =========================================================

        connection.commit()

        return {
            "students": len(students),
            "companies": len(companies),
            "courses": len(courses),
            "opportunities": inserted_opportunities,
        }

    except Exception:
        # Roll back EVERYTHING if any part of the import fails.
        connection.rollback()
        raise

    finally:
        connection.close()