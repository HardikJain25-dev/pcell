import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection


def get_financial_distribution(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> list[dict]:

    connection = get_connection()

    try:
        query = """
            SELECT
                o.opportunity_type,
                o.financial_max AS financial_value,
                COUNT(*) AS record_count
            FROM opportunities o
            WHERE o.academic_year_id = ?
              AND o.financial_max IS NOT NULL
        """

        params = [academic_year_id]

        if dataset_id is not None:
            query += " AND o.dataset_id = ?"
            params.append(dataset_id)

        query += """
            GROUP BY
                o.opportunity_type,
                o.financial_max
            ORDER BY
                o.opportunity_type,
                o.financial_max
        """

        rows = connection.execute(query, tuple(params)).fetchall()

        return [
            {
                "opportunity_type": row[0],
                "financial_value": row[1],
                "record_count": row[2],
            }
            for row in rows
        ]

    finally:
        connection.close()


result = get_financial_distribution(
    academic_year_id=1,
    dataset_id=2,
)

print("\n2025-26 FINANCIAL DISTRIBUTION")
print("=" * 70)

current_type = None

for row in result:

    if row["opportunity_type"] != current_type:
        current_type = row["opportunity_type"]
        print(f"\n{current_type}")
        print("-" * 50)

    print(
        f"₹{row['financial_value']:,.0f}: "
        f"{row['record_count']} records"
    )