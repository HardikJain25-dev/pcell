from __future__ import annotations

from app.db.turso import get_connection


def get_opportunity_rows(
    academic_year_id: int | None = None,
    dataset_id: int | None = None,
) -> list[dict]:

    connection = get_connection()

    try:

        query = """
            SELECT
                o.id,
                o.student_id,
                o.company_id,
                o.academic_year_id,
                o.course_id,
                o.dataset_id,
                o.opportunity_type,
                o.profile,
                o.financial_min,
                o.financial_max,
                o.financial_currency,
                o.financial_period,
                o.selection_date,
                o.drive_date,
                o.evidence_level,
                o.verification_link,

                c.name AS company_name,

                co.name AS course_name

            FROM opportunities o

            LEFT JOIN companies c
                ON c.id = o.company_id

            LEFT JOIN courses co
                ON co.id = o.course_id

            WHERE 1 = 1
        """

        params = []

        if academic_year_id is not None:
            query += """
                AND o.academic_year_id = ?
            """
            params.append(academic_year_id)

        if dataset_id is not None:
            query += """
                AND o.dataset_id = ?
            """
            params.append(dataset_id)

        query += """
            ORDER BY o.id
        """

        result = connection.execute(
            query,
            tuple(params),
        )

        columns = [
            column[0]
            for column in result.description
        ]

        return [
            dict(zip(columns, row))
            for row in result.fetchall()
        ]

    finally:
        connection.close()