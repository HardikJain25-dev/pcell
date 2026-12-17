import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection


def get_category_statistics(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> list[dict]:

    connection = get_connection()

    try:
        query = """
            SELECT
                COALESCE(NULLIF(TRIM(s.category), ''), 'Not reported') AS category,
                COUNT(o.id) AS opportunities,
                COUNT(DISTINCT o.student_id) AS students
            FROM opportunities o
            LEFT JOIN students s
                ON s.id = o.student_id
            WHERE o.academic_year_id = ?
        """

        params = [academic_year_id]

        if dataset_id is not None:
            query += " AND o.dataset_id = ?"
            params.append(dataset_id)

        query += """
            GROUP BY COALESCE(NULLIF(TRIM(s.category), ''), 'Not reported')
            ORDER BY opportunities DESC
        """

        rows = connection.execute(query, tuple(params)).fetchall()

        return [
            {
                "category": row[0],
                "opportunities": row[1],
                "students": row[2],
            }
            for row in rows
        ]

    finally:
        connection.close()


result = get_category_statistics(
    academic_year_id=1,
    dataset_id=2,
)

print("\n2025-26 CATEGORY STATISTICS")
print("=" * 70)

for row in result:
    print(
        f"{row['category']}: "
        f"{row['opportunities']} opportunities | "
        f"{row['students']} students"
    )