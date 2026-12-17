from __future__ import annotations

from typing import Any

from app.db.turso import get_connection


def get_public_statistics_by_year(
    year_label: str,
) -> dict[str, Any]:

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT id
            FROM academic_years
            WHERE year_label = ?
            LIMIT 1
            """,
            (year_label,),
        ).fetchone()

        if not row:
            raise ValueError(
                f"Academic year '{year_label}' not found."
            )

        academic_year_id = row[0]

    finally:
        connection.close()

    return get_public_statistics(
        academic_year_id=academic_year_id
    )




def get_public_statistics(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> dict[str, Any]:

    connection = get_connection()

    try:
        # ---------------------------------------------------------
        # Find dataset
        # ---------------------------------------------------------

        if dataset_id is None:
            dataset_row = connection.execute(
                """
                SELECT id
                FROM datasets
                WHERE academic_year_id = ?
                  AND status = 'published'
                ORDER BY version DESC, id DESC
                LIMIT 1
                """,
                (academic_year_id,),
            ).fetchone()

            if not dataset_row:
                raise ValueError(
                    "No published dataset found for this academic year."
                )

            dataset_id = dataset_row[0]

        # ---------------------------------------------------------
        # Academic year
        # ---------------------------------------------------------

        year_row = connection.execute(
            """
            SELECT
                id,
                year_label,
                start_year,
                end_year,
                status
            FROM academic_years
            WHERE id = ?
            """,
            (academic_year_id,),
        ).fetchone()

        if not year_row:
            raise ValueError("Academic year not found.")

        # ---------------------------------------------------------
        # Overview
        # ---------------------------------------------------------

        overview_row = connection.execute(
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT student_id),
                COUNT(DISTINCT company_id),
                COUNT(DISTINCT course_id)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
            """,
            (academic_year_id, dataset_id),
        ).fetchone()

        # ---------------------------------------------------------
        # Opportunity types
        # ---------------------------------------------------------

        type_rows = connection.execute(
            """
            SELECT
                opportunity_type,
                COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
            GROUP BY opportunity_type
            """,
            (academic_year_id, dataset_id),
        ).fetchall()

        opportunity_types = {
            row[0].lower(): row[1]
            for row in type_rows
        }

        # ---------------------------------------------------------
        # Financial
        # ---------------------------------------------------------

        financial_rows = connection.execute(
            """
            SELECT
                opportunity_type,
                MIN(financial_max),
                MAX(financial_max),
                AVG(financial_max)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND financial_max IS NOT NULL
            GROUP BY opportunity_type
            """,
            (academic_year_id, dataset_id),
        ).fetchall()

        financial = {}

        for opportunity_type, minimum, maximum, average in financial_rows:
            financial[opportunity_type.lower()] = {
                "lowest": minimum,
                "highest": maximum,
                "average": round(average, 2),
            }

        # ---------------------------------------------------------
        # Gender
        # ---------------------------------------------------------

        gender_rows = connection.execute(
            """
            SELECT
                COALESCE(
                    NULLIF(TRIM(s.gender), ''),
                    'Not reported'
                ),
                COUNT(*)
            FROM opportunities o
            LEFT JOIN students s
                ON s.id = o.student_id
            WHERE o.academic_year_id = ?
              AND o.dataset_id = ?
            GROUP BY
                COALESCE(
                    NULLIF(TRIM(s.gender), ''),
                    'Not reported'
                )
            ORDER BY COUNT(*) DESC
            """,
            (academic_year_id, dataset_id),
        ).fetchall()

        gender = [
            {
                "label": row[0],
                "opportunities": row[1],
            }
            for row in gender_rows
        ]

        # ---------------------------------------------------------
        # Categories
        # ---------------------------------------------------------

        category_rows = connection.execute(
            """
            SELECT
                COALESCE(
                    NULLIF(TRIM(s.category), ''),
                    'Not reported'
                ),
                COUNT(*)
            FROM opportunities o
            LEFT JOIN students s
                ON s.id = o.student_id
            WHERE o.academic_year_id = ?
              AND o.dataset_id = ?
            GROUP BY
                COALESCE(
                    NULLIF(TRIM(s.category), ''),
                    'Not reported'
                )
            ORDER BY COUNT(*) DESC
            """,
            (academic_year_id, dataset_id),
        ).fetchall()

        categories = [
            {
                "label": row[0],
                "opportunities": row[1],
            }
            for row in category_rows
        ]

        # ---------------------------------------------------------
        # Courses
        # ---------------------------------------------------------

        course_rows = connection.execute(
            """
            SELECT
                c.id,
                c.name,
                COUNT(*),
                COUNT(
                    CASE
                        WHEN o.opportunity_type = 'Placement'
                        THEN 1
                    END
                ),
                COUNT(
                    CASE
                        WHEN o.opportunity_type = 'Internship'
                        THEN 1
                    END
                ),
                COUNT(DISTINCT o.student_id),
                COUNT(DISTINCT o.company_id)
            FROM opportunities o
            LEFT JOIN courses c
                ON c.id = o.course_id
            WHERE o.academic_year_id = ?
              AND o.dataset_id = ?
            GROUP BY c.id, c.name
            ORDER BY COUNT(*) DESC
            """,
            (academic_year_id, dataset_id),
        ).fetchall()

        courses = [
            {
                "id": row[0],
                "name": row[1] or "Course not reported",
                "opportunities": row[2],
                "placements": row[3],
                "internships": row[4],
                "students": row[5],
                "companies": row[6],
            }
            for row in course_rows
        ]

        # ---------------------------------------------------------
        # Companies
        # ---------------------------------------------------------

        company_rows = connection.execute(
            """
            SELECT
                c.id,
                c.name,
                COUNT(*)
            FROM opportunities o
            LEFT JOIN companies c
                ON c.id = o.company_id
            WHERE o.academic_year_id = ?
              AND o.dataset_id = ?
            GROUP BY c.id, c.name
            ORDER BY COUNT(*) DESC
            """,
            (academic_year_id, dataset_id),
        ).fetchall()

        companies = [
            {
                "id": row[0],
                "name": row[1] or "Company not reported",
                "opportunities": row[2],
            }
            for row in company_rows
        ]

        # ---------------------------------------------------------
        # Final response
        # ---------------------------------------------------------

        return {
            "academic_year": {
                "id": year_row[0],
                "label": year_row[1],
                "start_year": year_row[2],
                "end_year": year_row[3],
            },
            "dataset_id": dataset_id,
            "overview": {
                "total_opportunities": overview_row[0],
                "unique_students": overview_row[1],
                "unique_companies": overview_row[2],
                "unique_courses": overview_row[3],
            },
            "opportunity_types": opportunity_types,
            "financial": financial,
            "gender": gender,
            "categories": categories,
            "courses": courses,
            "companies": companies,
        }

    finally:
        connection.close()