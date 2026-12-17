from app.db.turso import get_connection


def create_academic_year(
    start_year: int,
    status: str = "draft",
):
    end_year = start_year + 1
    year_label = f"{start_year}-{str(end_year)[-2:]}"

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO academic_years (
                year_label,
                start_year,
                end_year,
                status
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                year_label,
                start_year,
                end_year,
                status,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_academic_year(year_id: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                year_label,
                start_year,
                end_year,
                status,
                created_at
            FROM academic_years
            WHERE id = ?
            """,
            (year_id,),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def get_academic_year_by_start_year(start_year: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                year_label,
                start_year,
                end_year,
                status,
                created_at
            FROM academic_years
            WHERE start_year = ?
            """,
            (start_year,),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def list_academic_years():
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                year_label,
                start_year,
                end_year,
                status,
                created_at
            FROM academic_years
            ORDER BY start_year DESC
            """
        )

        return cursor.fetchall()

    finally:
        connection.close()