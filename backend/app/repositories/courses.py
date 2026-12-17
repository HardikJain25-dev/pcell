from app.db.turso import get_connection


def get_or_create_course(
    name: str,
    course_group: str | None = None,
):
    connection = get_connection()

    try:
        # Check whether course already exists
        cursor = connection.execute(
            """
            SELECT id
            FROM courses
            WHERE LOWER(name) = LOWER(?)
            LIMIT 1
            """,
            (name,),
        )

        row = cursor.fetchone()

        if row:
            return row[0]

        # Create course
        cursor = connection.execute(
            """
            INSERT INTO courses (
                name,
                course_group
            )
            VALUES (?, ?)
            """,
            (name, course_group),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_course(course_id: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                name,
                course_group,
                active,
                created_at
            FROM courses
            WHERE id = ?
            """,
            (course_id,),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def list_courses():
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                name,
                course_group,
                active,
                created_at
            FROM courses
            ORDER BY name
            """
        )

        return cursor.fetchall()

    finally:
        connection.close()