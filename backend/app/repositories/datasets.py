from app.db.turso import get_connection


def create_dataset(
    academic_year_id: int,
    dataset_type: str,
    source_filename: str,
    row_count: int = 0,
    uploaded_by: str | None = None,
):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT COALESCE(MAX(version), 0)
            FROM datasets
            WHERE academic_year_id = ?
              AND dataset_type = ?
            """,
            (
                academic_year_id,
                dataset_type,
            ),
        )

        current_version = cursor.fetchone()[0]
        next_version = current_version + 1

        cursor = connection.execute(
            """
            INSERT INTO datasets (
                academic_year_id,
                dataset_type,
                version,
                source_filename,
                row_count,
                status,
                uploaded_by
            )
            VALUES (?, ?, ?, ?, ?, 'processing', ?)
            """,
            (
                academic_year_id,
                dataset_type,
                next_version,
                source_filename,
                row_count,
                uploaded_by,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_dataset(dataset_id: int):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT
                id,
                academic_year_id,
                dataset_type,
                version,
                source_filename,
                row_count,
                status,
                uploaded_at,
                published_at,
                uploaded_by
            FROM datasets
            WHERE id = ?
            """,
            (dataset_id,),
        )

        return cursor.fetchone()

    finally:
        connection.close()


def update_dataset_status(
    dataset_id: int,
    status: str,
):
    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE datasets
            SET status = ?
            WHERE id = ?
            """,
            (
                status,
                dataset_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()


def create_validation_report(
    dataset_id: int,
    rows_count: int,
    columns_count: int,
    duplicate_rows: int,
    error_count: int,
    warning_count: int,
    validation_status: str,
    report_json: str,
):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO dataset_validation_reports (
                dataset_id,
                rows_count,
                columns_count,
                duplicate_rows,
                error_count,
                warning_count,
                validation_status,
                report_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dataset_id,
                rows_count,
                columns_count,
                duplicate_rows,
                error_count,
                warning_count,
                validation_status,
                report_json,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()