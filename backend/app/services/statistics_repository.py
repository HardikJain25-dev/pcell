from __future__ import annotations

from typing import Any

from app.db.turso import get_connection


def clear_dataset_statistics(
    academic_year_id: int,
    dataset_id: int | None = None,
) -> None:
    """
    Remove previously generated statistics for an academic year.

    If dataset_id is supplied, only statistics generated from
    that dataset are removed.
    """

    connection = get_connection()

    try:
        if dataset_id is not None:
            connection.execute(
                """
                DELETE FROM statistics
                WHERE academic_year_id = ?
                  AND source_dataset_id = ?
                """,
                (
                    academic_year_id,
                    dataset_id,
                ),
            )
        else:
            connection.execute(
                """
                DELETE FROM statistics
                WHERE academic_year_id = ?
                """,
                (academic_year_id,),
            )

        connection.commit()

    finally:
        connection.close()


def save_statistic(
    academic_year_id: int,
    metric_key: str,
    metric_value: float | int | None = None,
    metric_text: str | None = None,
    scope_type: str = "overall",
    scope_id: int | None = None,
    source_dataset_id: int | None = None,
) -> int:

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            INSERT INTO statistics (
                academic_year_id,
                metric_key,
                metric_value,
                metric_text,
                scope_type,
                scope_id,
                source_dataset_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                academic_year_id,
                metric_key,
                metric_value,
                metric_text,
                scope_type,
                scope_id,
                source_dataset_id,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def save_statistics_batch(
    academic_year_id: int,
    statistics: list[dict[str, Any]],
) -> int:
    """
    Save multiple statistics in a single transaction.
    """

    connection = get_connection()

    try:

        connection.execute("BEGIN")

        inserted = 0

        for statistic in statistics:

            connection.execute(
                """
                INSERT INTO statistics (
                    academic_year_id,
                    metric_key,
                    metric_value,
                    metric_text,
                    scope_type,
                    scope_id,
                    source_dataset_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    academic_year_id,
                    statistic["metric_key"],
                    statistic.get("metric_value"),
                    statistic.get("metric_text"),
                    statistic.get(
                        "scope_type",
                        "overall",
                    ),
                    statistic.get("scope_id"),
                    statistic.get(
                        "source_dataset_id"
                    ),
                ),
            )

            inserted += 1

        connection.commit()

        return inserted

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_statistics(
    academic_year_id: int,
    scope_type: str | None = None,
    metric_key: str | None = None,
) -> list[dict]:

    connection = get_connection()

    try:

        query = """
            SELECT
                id,
                academic_year_id,
                metric_key,
                metric_value,
                metric_text,
                scope_type,
                scope_id,
                source_dataset_id,
                calculated_at
            FROM statistics
            WHERE academic_year_id = ?
        """

        params: list[Any] = [
            academic_year_id
        ]

        if scope_type is not None:
            query += """
                AND scope_type = ?
            """
            params.append(scope_type)

        if metric_key is not None:
            query += """
                AND metric_key = ?
            """
            params.append(metric_key)

        query += """
            ORDER BY metric_key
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