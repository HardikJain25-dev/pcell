from __future__ import annotations

from typing import Any

from app.db.turso import get_connection


def get_available_years() -> list[dict[str, Any]]:
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                year_label,
                start_year,
                end_year,
                status
            FROM academic_years
            WHERE status IN ('draft', 'published')
            ORDER BY start_year DESC
            """
        ).fetchall()

        return [
            {
                "id": row[0],
                "year_label": row[1],
                "start_year": row[2],
                "end_year": row[3],
                "status": row[4],
            }
            for row in rows
        ]

    finally:
        connection.close()


def get_statistics(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> list[dict[str, Any]]:

    connection = get_connection()

    try:
        if dataset_id is not None:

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
                (academic_year_id, dataset_id),
            ).fetchall()

        else:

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
                  AND source_dataset_id = (
                      SELECT MAX(source_dataset_id)
                      FROM statistics
                      WHERE academic_year_id = ?
                  )
                ORDER BY scope_type, metric_key
                """,
                (academic_year_id, academic_year_id),
            ).fetchall()

        return [
            {
                "metric_key": row[0],
                "metric_value": row[1],
                "metric_text": row[2],
                "scope_type": row[3],
                "scope_id": row[4],
            }
            for row in rows
        ]

    finally:
        connection.close()