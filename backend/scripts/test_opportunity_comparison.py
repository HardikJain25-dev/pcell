import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection


def get_opportunity_comparison(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> list[dict]:

    connection = get_connection()

    try:
        query = """
            SELECT
                o.opportunity_type,
                COUNT(o.id) AS opportunities,
                COUNT(DISTINCT o.student_id) AS students,
                COUNT(DISTINCT o.company_id) AS companies,

                MIN(o.financial_max) AS lowest_value,
                MAX(o.financial_max) AS highest_value,
                AVG(o.financial_max) AS average_value

            FROM opportunities o

            WHERE o.academic_year_id = ?
        """

        params = [academic_year_id]

        if dataset_id is not None:
            query += """
                AND o.dataset_id = ?
            """
            params.append(dataset_id)

        query += """
            GROUP BY o.opportunity_type
            ORDER BY o.opportunity_type
        """

        rows = connection.execute(query, tuple(params)).fetchall()

        return [
            {
                "opportunity_type": row[0],
                "opportunities": row[1],
                "students": row[2],
                "companies": row[3],
                "lowest_value": row[4],
                "highest_value": row[5],
                "average_value": row[6],
            }
            for row in rows
        ]

    finally:
        connection.close()


result = get_opportunity_comparison(
    academic_year_id=1,
    dataset_id=2,
)

print("\n2025-26 OPPORTUNITY COMPARISON")
print("=" * 70)

for row in result:
    print(f"\n{row['opportunity_type']}")
    print("-" * 50)
    print(f"Opportunities: {row['opportunities']}")
    print(f"Students:      {row['students']}")
    print(f"Companies:     {row['companies']}")

    if row["lowest_value"] is not None:
        print(f"Lowest value:  ₹{row['lowest_value']:,.0f}")
        print(f"Highest value: ₹{row['highest_value']:,.0f}")
        print(f"Average value: ₹{row['average_value']:,.2f}")
    else:
        print("No financial values reported")