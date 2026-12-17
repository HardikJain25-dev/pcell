from app.db.turso import get_connection


def get_or_create_student(
    roll_no: str,
    name: str | None = None,
    email: str | None = None,
    contact_no: str | None = None,
    gender: str | None = None,
    category: str | None = None,
    course_id: int | None = None,
    batch: str | None = None,
):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT id
            FROM students
            WHERE roll_no = ?
            LIMIT 1
            """,
            (roll_no,),
        )

        row = cursor.fetchone()

        if row:
            student_id = row[0]

            # Update available information
            connection.execute(
                """
                UPDATE students
                SET
                    name = COALESCE(?, name),
                    email = COALESCE(?, email),
                    contact_no = COALESCE(?, contact_no),
                    gender = COALESCE(?, gender),
                    category = COALESCE(?, category),
                    course_id = COALESCE(?, course_id),
                    batch = COALESCE(?, batch)
                WHERE id = ?
                """,
                (
                    name,
                    email,
                    contact_no,
                    gender,
                    category,
                    course_id,
                    batch,
                    student_id,
                ),
            )

            connection.commit()

            return student_id

        cursor = connection.execute(
            """
            INSERT INTO students (
                roll_no,
                name,
                email,
                contact_no,
                gender,
                category,
                course_id,
                batch
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                roll_no,
                name,
                email,
                contact_no,
                gender,
                category,
                course_id,
                batch,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_student(student_id: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                roll_no,
                name,
                email,
                contact_no,
                gender,
                category,
                course_id,
                batch,
                created_at
            FROM students
            WHERE id = ?
            """,
            (student_id,),
        )

        return cursor.fetchone()

    finally:
        connection.close()