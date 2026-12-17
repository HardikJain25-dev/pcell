from app.db.turso import get_connection


def get_or_create_company(
    name: str,
    match_key: str,
):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT id
            FROM companies
            WHERE match_key = ?
            LIMIT 1
            """,
            (match_key,),
        )

        row = cursor.fetchone()

        if row:
            return row[0]

        cursor = connection.execute(
            """
            INSERT INTO companies (
                name,
                match_key
            )
            VALUES (?, ?)
            """,
            (name, match_key),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_company(company_id: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                name,
                match_key,
                created_at
            FROM companies
            WHERE id = ?
            """,
            (company_id,),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def list_companies():
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                name,
                match_key,
                created_at
            FROM companies
            ORDER BY name
            """
        )

        return cursor.fetchall()

    finally:
        connection.close()