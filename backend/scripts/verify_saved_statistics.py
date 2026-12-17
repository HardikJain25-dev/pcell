import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection

ACADEMIC_YEAR_ID = 1
DATASET_ID = 2

connection = get_connection()

try:
    rows = connection.execute(
        """
        SELECT
            metric_key,
            metric_value,
            metric_text,
            scope_type,
            scope_id
        FROM statistics
        WHERE academic_year_id = ?
          AND source_dataset_id = ?
        ORDER BY scope_type, metric_key
        """,
        (ACADEMIC_YEAR_ID, DATASET_ID),
    ).fetchall()

    print("\nSAVED STATISTICS")
    print("=" * 70)
    print(f"Total rows: {len(rows)}")

    for row in rows:
        print(
            f"{row[0]:40} | "
            f"value={row[1]} | "
            f"scope={row[3]} | "
            f"scope_id={row[4]}"
        )

    if len(rows) != 48:
        raise RuntimeError(
            f"Expected 48 statistics, found {len(rows)}"
        )

    print("\n✅ DATABASE VERIFICATION PASSED")

finally:
    connection.close()