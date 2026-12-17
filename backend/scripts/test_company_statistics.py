import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection


def get_company_statistics(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> list[dict]:

    connection = get_connection()

    try:
        query = """
            SELECT
                c.id AS company_id,
                c.name AS company_name,

                COUNT(o.id) AS total_opportunities,

                COUNT(
                    CASE
                        WHEN o.opportunity_type = 'Placement'
                        THEN 1
                    END
                ) AS placements,

                COUNT(
                    CASE
                        WHEN o.opportunity_type = 'Internship'
                        THEN 1
                    END
                ) AS internships,

                COUNT(DISTINCT o.student_id) AS unique_students,

                COUNT(
                    CASE
                        WHEN o.financial_max IS NOT NULL
                        THEN 1
                    END
                ) AS financial_records

            FROM opportunities o

            LEFT JOIN companies c
                ON c.id = o.company_id

            WHERE o.academic_year_id = ?
        """

        params = [academic_year_id]

        if dataset_id is not None:
            query += """
                AND o.dataset_id = ?
            """
            params.append(dataset_id)

        query += """
            GROUP BY c.id, c.name
            ORDER BY total_opportunities DESC, c.name ASC
        """

        rows = connection.execute(query, tuple(params)).fetchall()

        return [
            {
                "company_id": row[0],
                "company_name": row[1] or "Company not reported",
                "total_opportunities": row[2],
                "placements": row[3],
                "internships": row[4],
                "unique_students": row[5],
                "financial_records": row[6],
            }
            for row in rows
        ]

    finally:
        connection.close()


result = get_company_statistics(
    academic_year_id=1,
    dataset_id=2,
)

print("\n2025-26 COMPANY STATISTICS")
print("=" * 80)

for row in result:
    print(
        f"{row['company_name']}: "
        f"{row['total_opportunities']} opportunities | "
        f"{row['placements']} placements | "
        f"{row['internships']} internships | "
        f"{row['unique_students']} students | "
        f"{row['financial_records']} financial records"
    )