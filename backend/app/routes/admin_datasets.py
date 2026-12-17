from __future__ import annotations

import json
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.db.turso import get_connection
from app.repositories.datasets import (
    create_validation_report,
    update_dataset_status,
)
from app.services.dataset_pipeline import run_dataset_pipeline
from app.services.turso_importer import import_canonical_data


router = APIRouter(
    prefix="/api/admin/datasets",
    tags=["Admin - Datasets"],
)


ALLOWED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".xls",
}

ALLOWED_DATASET_TYPES = {
    "placement",
    "internship",
    "student_detail",
    "combined",
}


# =========================================================
# GET ALL DATASETS
# =========================================================

@router.get("")
def get_datasets(
    academic_year_id: int | None = None,
):
    """
    Return dataset metadata for the admin panel.

    No student-level data is exposed.
    """

    connection = get_connection()

    try:

        if academic_year_id is not None:

            rows = connection.execute(
                """
                SELECT
                    d.id,
                    d.academic_year_id,
                    ay.year_label,
                    d.dataset_type,
                    d.version,
                    d.source_filename,
                    d.row_count,
                    d.status,
                    d.uploaded_at,
                    d.published_at,
                    d.uploaded_by
                FROM datasets d
                JOIN academic_years ay
                    ON ay.id = d.academic_year_id
                WHERE d.academic_year_id = ?
                ORDER BY
                    d.version DESC,
                    d.id DESC
                """,
                (academic_year_id,),
            ).fetchall()

        else:

            rows = connection.execute(
                """
                SELECT
                    d.id,
                    d.academic_year_id,
                    ay.year_label,
                    d.dataset_type,
                    d.version,
                    d.source_filename,
                    d.row_count,
                    d.status,
                    d.uploaded_at,
                    d.published_at,
                    d.uploaded_by
                FROM datasets d
                JOIN academic_years ay
                    ON ay.id = d.academic_year_id
                ORDER BY
                    ay.start_year DESC,
                    d.version DESC,
                    d.id DESC
                """
            ).fetchall()

        datasets = []

        for row in rows:

            dataset_id = row[0]

            imported_count = connection.execute(
                """
                SELECT COUNT(*)
                FROM opportunities
                WHERE dataset_id = ?
                """,
                (dataset_id,),
            ).fetchone()[0]

            datasets.append(
                {
                    "id": dataset_id,
                    "academic_year_id": row[1],
                    "academic_year": row[2],
                    "dataset_type": row[3],
                    "version": row[4],
                    "source_filename": row[5],
                    "row_count": row[6],
                    "status": row[7],
                    "imported": imported_count > 0,
                    "imported_opportunities": imported_count,
                    "uploaded_at": row[8],
                    "published_at": row[9],
                    "uploaded_by": row[10],
                }
            )

        return {
            "count": len(datasets),
            "datasets": datasets,
        }

    finally:

        connection.close()


# =========================================================
# GET SINGLE DATASET
# =========================================================

@router.get("/{dataset_id}")
def get_dataset(
    dataset_id: int,
):
    """
    Return metadata, import status and validation information
    for one dataset.
    """

    connection = get_connection()

    try:

        # -----------------------------------------------------
        # Dataset metadata
        # -----------------------------------------------------

        dataset = connection.execute(
            """
            SELECT
                d.id,
                d.academic_year_id,
                ay.year_label,
                d.dataset_type,
                d.version,
                d.source_filename,
                d.row_count,
                d.status,
                d.uploaded_at,
                d.published_at,
                d.uploaded_by
            FROM datasets d
            JOIN academic_years ay
                ON ay.id = d.academic_year_id
            WHERE d.id = ?
            """,
            (dataset_id,),
        ).fetchone()

        if dataset is None:

            raise HTTPException(
                status_code=404,
                detail="Dataset not found",
            )

        # -----------------------------------------------------
        # Validation report
        # -----------------------------------------------------

        validation = connection.execute(
            """
            SELECT
                id,
                rows_count,
                columns_count,
                duplicate_rows,
                error_count,
                warning_count,
                validation_status,
                report_json,
                created_at
            FROM dataset_validation_reports
            WHERE dataset_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (dataset_id,),
        ).fetchone()

        validation_data = None

        if validation:

            report_json = validation[7]

            try:

                report = (
                    json.loads(report_json)
                    if report_json
                    else None
                )

            except json.JSONDecodeError:

                report = None

            validation_data = {
                "id": validation[0],
                "rows": validation[1],
                "columns": validation[2],
                "duplicate_rows": validation[3],
                "errors": validation[4],
                "warnings": validation[5],
                "status": validation[6],
                "report": report,
                "created_at": validation[8],
            }

        # -----------------------------------------------------
        # Import status
        # -----------------------------------------------------

        imported_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE dataset_id = ?
            """,
            (dataset_id,),
        ).fetchone()[0]

        is_imported = imported_count > 0

        # -----------------------------------------------------
        # Return
        # -----------------------------------------------------

        return {
            "dataset": {
                "id": dataset[0],
                "academic_year_id": dataset[1],
                "academic_year": dataset[2],
                "dataset_type": dataset[3],
                "version": dataset[4],
                "source_filename": dataset[5],
                "row_count": dataset[6],
                "status": dataset[7],
                "imported": is_imported,
                "imported_opportunities": imported_count,
                "uploaded_at": dataset[8],
                "published_at": dataset[9],
                "uploaded_by": dataset[10],
            },
            "validation": validation_data,
        }

    finally:

        connection.close()


# =========================================================
# UPLOAD + VALIDATE DATASET
# =========================================================

@router.post("/upload")
async def upload_dataset(
    academic_year_id: int,
    dataset_type: str,
    file: UploadFile = File(...),
):
    """
    Upload and validate a dataset.

    Flow:

        Upload
            ↓
        Pipeline
            ↓
        Validation
            ↓
        validated / failed

    A validated source file is retained until import.
    """

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. "
                "Only CSV, XLSX and XLS files are allowed."
            ),
        )

    if dataset_type not in ALLOWED_DATASET_TYPES:

        raise HTTPException(
            status_code=400,
            detail="Invalid dataset_type",
        )

    connection = get_connection()

    temp_path: Path | None = None
    dataset_id: int | None = None

    try:

        # -----------------------------------------------------
        # 1. Verify academic year
        # -----------------------------------------------------

        academic_year = connection.execute(
            """
            SELECT
                id,
                year_label
            FROM academic_years
            WHERE id = ?
            """,
            (academic_year_id,),
        ).fetchone()

        if academic_year is None:

            raise HTTPException(
                status_code=404,
                detail="Academic year not found",
            )

        academic_year_label = academic_year[1]

        # -----------------------------------------------------
        # 2. Determine next version
        # -----------------------------------------------------

        latest_version = connection.execute(
            """
            SELECT
                COALESCE(MAX(version), 0)
            FROM datasets
            WHERE academic_year_id = ?
            """,
            (academic_year_id,),
        ).fetchone()[0]

        next_version = latest_version + 1

        # -----------------------------------------------------
        # 3. Read uploaded file
        # -----------------------------------------------------

        file_bytes = await file.read()

        if not file_bytes:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty",
            )

        # -----------------------------------------------------
        # 4. Save temporary source file
        # -----------------------------------------------------

        temp_dir = (
            Path(tempfile.gettempdir())
            / "pcell_datasets"
        )

        temp_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        temp_path = (
            temp_dir
            / f"{academic_year_id}_{next_version}_{file.filename}"
        )

        temp_path.write_bytes(file_bytes)

        # -----------------------------------------------------
        # 5. Create dataset record
        # -----------------------------------------------------

        cursor = connection.execute(
            """
            INSERT INTO datasets (
                academic_year_id,
                dataset_type,
                version,
                source_filename,
                row_count,
                status,
                uploaded_by,
                stored_file_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                academic_year_id,
                dataset_type,
                next_version,
                file.filename,
                0,
                "processing",
                "admin",
                str(temp_path),
            ),
        )

        dataset_id = cursor.lastrowid

        connection.commit()

        # -----------------------------------------------------
        # 6. Run validation pipeline
        # -----------------------------------------------------

        pipeline_result = run_dataset_pipeline(
            file_path=temp_path,
            academic_year_id=academic_year_id,
            dataset_id=dataset_id,
            academic_year_label=academic_year_label,
            dataset_type=dataset_type,
        )

        # -----------------------------------------------------
        # 7. Update row count
        # -----------------------------------------------------

        connection = get_connection()

        connection.execute(
            """
            UPDATE datasets
            SET row_count = ?
            WHERE id = ?
            """,
            (
                pipeline_result.cleaned_rows,
                dataset_id,
            ),
        )

        connection.commit()
        connection.close()

        # -----------------------------------------------------
        # 8. Validation result
        # -----------------------------------------------------

        validation_errors = pipeline_result.errors
        validation_warnings = pipeline_result.warnings

        validation_status = (
            "failed"
            if validation_errors
            else "passed"
        )

        report = {
            "source_filename": pipeline_result.source_filename,
            "raw_rows": pipeline_result.raw_rows,
            "raw_columns": pipeline_result.raw_columns,
            "header_row": pipeline_result.header_row,
            "table_rows": pipeline_result.table_rows,
            "table_columns": pipeline_result.table_columns,
            "cleaned_rows": pipeline_result.cleaned_rows,
            "canonical_counts": pipeline_result.canonical_counts,
            "errors": validation_errors,
            "warnings": validation_warnings,
            "duplicate_analysis": pipeline_result.domain_duplicates,
            "duplicate_classifications": (
                pipeline_result.duplicate_classifications
            ),
            "student_analysis": pipeline_result.student_analysis,
        }

        # -----------------------------------------------------
        # 9. Save validation report
        # -----------------------------------------------------

        create_validation_report(
            dataset_id=dataset_id,
            rows_count=pipeline_result.cleaned_rows,
            columns_count=pipeline_result.table_columns,
            duplicate_rows=0,
            error_count=len(validation_errors),
            warning_count=len(validation_warnings),
            validation_status=validation_status,
            report_json=json.dumps(
                report,
                default=str,
            ),
        )

        # -----------------------------------------------------
        # 10. Update dataset status
        # -----------------------------------------------------

        if validation_errors:

            update_dataset_status(
                dataset_id,
                "failed",
            )

            if temp_path.exists():

                temp_path.unlink()

            connection = get_connection()

            connection.execute(
                """
                UPDATE datasets
                SET stored_file_path = NULL
                WHERE id = ?
                """,
                (dataset_id,),
            )

            connection.commit()
            connection.close()

        else:

            update_dataset_status(
                dataset_id,
                "validated",
            )

        # -----------------------------------------------------
        # 11. Response
        # -----------------------------------------------------

        return {
            "success": not bool(validation_errors),
            "message": (
                "Dataset validated successfully"
                if not validation_errors
                else "Dataset validation completed with errors"
            ),
            "dataset": {
                "id": dataset_id,
                "academic_year_id": academic_year_id,
                "academic_year": academic_year_label,
                "dataset_type": dataset_type,
                "version": next_version,
                "filename": file.filename,
                "status": (
                    "failed"
                    if validation_errors
                    else "validated"
                ),
            },
            "validation": {
                "raw_rows": pipeline_result.raw_rows,
                "cleaned_rows": pipeline_result.cleaned_rows,
                "students": pipeline_result.canonical_counts[
                    "students"
                ],
                "companies": pipeline_result.canonical_counts[
                    "companies"
                ],
                "courses": pipeline_result.canonical_counts[
                    "courses"
                ],
                "opportunities": pipeline_result.canonical_counts[
                    "opportunities"
                ],
                "errors": len(validation_errors),
                "warnings": len(validation_warnings),
            },
        }

    except HTTPException:

        raise

    except Exception as exc:

        if dataset_id is not None:

            try:

                update_dataset_status(
                    dataset_id,
                    "failed",
                )

            except Exception:

                pass

        raise HTTPException(
            status_code=500,
            detail=f"Dataset processing failed: {exc}",
        )

    finally:

        try:

            connection.close()

        except Exception:

            pass

        # Successfully validated files are intentionally retained
        # until the import step.


# =========================================================
# IMPORT VALIDATED DATASET
# =========================================================

@router.post("/{dataset_id}/import")
def import_dataset(
    dataset_id: int,
):
    """
    Import a validated dataset into canonical Turso tables.

    IMPORTANT:
    The database schema does not have an 'imported' status.

    Therefore:

        status = validated
        +
        opportunities exist for dataset_id
        =
        successfully imported
    """

    connection = get_connection()

    try:

        # -----------------------------------------------------
        # 1. Get dataset
        # -----------------------------------------------------

        dataset = connection.execute(
            """
            SELECT
                d.id,
                d.academic_year_id,
                ay.year_label,
                d.dataset_type,
                d.status,
                d.stored_file_path,
                d.published_at
            FROM datasets d
            JOIN academic_years ay
                ON ay.id = d.academic_year_id
            WHERE d.id = ?
            """,
            (dataset_id,),
        ).fetchone()

        if dataset is None:

            raise HTTPException(
                status_code=404,
                detail="Dataset not found",
            )

        academic_year_id = dataset[1]
        academic_year_label = dataset[2]
        dataset_type = dataset[3]
        status = dataset[4]
        stored_file_path = dataset[5]
        published_at = dataset[6]

        # -----------------------------------------------------
        # 2. Status checks
        # -----------------------------------------------------

        if status != "validated":

            raise HTTPException(
                status_code=400,
                detail=(
                    f"Dataset cannot be imported. "
                    f"Current status: {status}"
                ),
            )

        if published_at is not None:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Published datasets cannot be imported again."
                ),
            )

        # -----------------------------------------------------
        # 3. Check whether already imported
        # -----------------------------------------------------

        existing = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE dataset_id = ?
            """,
            (dataset_id,),
        ).fetchone()[0]

        if existing > 0:

            return {
                "success": True,
                "message": "Dataset is already imported.",
                "dataset": {
                    "id": dataset_id,
                    "academic_year_id": academic_year_id,
                    "academic_year": academic_year_label,
                    "dataset_type": dataset_type,
                    "status": "validated",
                    "imported": True,
                },
                "import": {
                    "students": 0,
                    "companies": 0,
                    "courses": 0,
                    "opportunities": existing,
                },
            }

        # -----------------------------------------------------
        # 4. Source file must exist for a new import
        # -----------------------------------------------------

        if not stored_file_path:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Validated source file is not available."
                ),
            )

        source_file = Path(stored_file_path)

        if not source_file.exists():

            raise HTTPException(
                status_code=400,
                detail=(
                    "Validated source file no longer exists."
                ),
            )

    finally:

        connection.close()

    # ---------------------------------------------------------
    # 5. Re-run deterministic pipeline
    # ---------------------------------------------------------

    try:

        pipeline_result = run_dataset_pipeline(
            file_path=source_file,
            academic_year_id=academic_year_id,
            dataset_id=dataset_id,
            academic_year_label=academic_year_label,
            dataset_type=dataset_type,
        )

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Dataset reprocessing failed: {exc}",
        )

    # ---------------------------------------------------------
    # 6. Verify pipeline
    # ---------------------------------------------------------

    if pipeline_result.errors:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Dataset is no longer valid.",
                "errors": pipeline_result.errors,
            },
        )

    # ---------------------------------------------------------
    # 7. Import canonical data
    # ---------------------------------------------------------

    try:

        import_result = import_canonical_data(
            canonical_data=pipeline_result.canonical_data,
            academic_year_id=academic_year_id,
            dataset_id=dataset_id,
        )

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Dataset import failed: {exc}",
        )

    # ---------------------------------------------------------
    # 8. Remove temporary source file
    # ---------------------------------------------------------

    try:

        if source_file.exists():

            source_file.unlink()

    except Exception:

        # Import succeeded, so don't report the import as failed
        # just because cleanup failed.
        pass

    # ---------------------------------------------------------
    # 9. Clear stored file path
    # ---------------------------------------------------------

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE datasets
            SET stored_file_path = NULL
            WHERE id = ?
            """,
            (dataset_id,),
        )

        connection.commit()

    finally:

        connection.close()

    # ---------------------------------------------------------
    # 10. Return result
    # ---------------------------------------------------------

    return {
        "success": True,
        "message": "Dataset imported successfully.",
        "dataset": {
            "id": dataset_id,
            "academic_year_id": academic_year_id,
            "academic_year": academic_year_label,
            "dataset_type": dataset_type,
            "status": "validated",
            "imported": True,
        },
        "import": import_result,
    }


# =========================================================
# DELETE FAILED DATASET
# =========================================================

@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: int,
):
    """
    Delete a dataset only when it is failed and unpublished.
    """

    connection = get_connection()

    stored_file_path = None

    try:

        dataset = connection.execute(
            """
            SELECT
                id,
                status,
                published_at,
                stored_file_path
            FROM datasets
            WHERE id = ?
            """,
            (dataset_id,),
        ).fetchone()

        if dataset is None:

            raise HTTPException(
                status_code=404,
                detail="Dataset not found",
            )

        status = dataset[1]
        published_at = dataset[2]
        stored_file_path = dataset[3]

        if status != "failed":

            raise HTTPException(
                status_code=400,
                detail="Only failed datasets can be deleted.",
            )

        if published_at is not None:

            raise HTTPException(
                status_code=400,
                detail="Published datasets cannot be deleted.",
            )

        # -----------------------------------------------------
        # Delete validation reports
        # -----------------------------------------------------

        connection.execute(
            """
            DELETE FROM dataset_validation_reports
            WHERE dataset_id = ?
            """,
            (dataset_id,),
        )

        # -----------------------------------------------------
        # Delete publish history
        # -----------------------------------------------------

        connection.execute(
            """
            DELETE FROM dataset_publish_history
            WHERE dataset_id = ?
            """,
            (dataset_id,),
        )

        # -----------------------------------------------------
        # Delete dataset
        # -----------------------------------------------------

        connection.execute(
            """
            DELETE FROM datasets
            WHERE id = ?
            """,
            (dataset_id,),
        )

        connection.commit()

    except HTTPException:

        connection.rollback()
        raise

    except Exception as exc:

        connection.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete dataset: {exc}",
        )

    finally:

        connection.close()

    # ---------------------------------------------------------
    # Delete stored file
    # ---------------------------------------------------------

    if stored_file_path:

        try:

            stored_file = Path(stored_file_path)

            if stored_file.exists():

                stored_file.unlink()

        except Exception:

            pass

    return {
        "success": True,
        "message": "Failed dataset deleted successfully.",
        "dataset_id": dataset_id,
    }


# =========================================================
# PUBLISH DATASET
# =========================================================

@router.post("/{dataset_id}/publish")
def publish_dataset(
    dataset_id: int,
):
    """
    Publish an imported and validated dataset.

    Normal workflow:

        validated
            ↓
        validation report = passed
            ↓
        imported opportunities > 0
            ↓
        published

    Legacy compatibility:

        Older datasets that were already validated/imported
        before validation reports were introduced may not have
        a validation report.

        Such a dataset can be published ONLY when:
            - status == 'validated'
            - imported opportunities > 0

    New datasets still require a validation report.
    """

    connection = get_connection()

    try:

        # -----------------------------------------------------
        # 1. Get dataset
        # -----------------------------------------------------

        dataset = connection.execute(
            """
            SELECT
                id,
                academic_year_id,
                dataset_type,
                status,
                published_at
            FROM datasets
            WHERE id = ?
            """,
            (dataset_id,),
        ).fetchone()

        if dataset is None:

            raise HTTPException(
                status_code=404,
                detail="Dataset not found",
            )

        academic_year_id = dataset[1]
        dataset_type = dataset[2]
        status = dataset[3]
        published_at = dataset[4]

        # -----------------------------------------------------
        # 2. Check current status
        # -----------------------------------------------------

        if published_at is not None:

            raise HTTPException(
                status_code=400,
                detail="Dataset is already published.",
            )

        if status != "validated":

            raise HTTPException(
                status_code=400,
                detail=(
                    f"Dataset cannot be published. "
                    f"Current status: {status}"
                ),
            )

        # -----------------------------------------------------
        # 3. Verify imported data
        # -----------------------------------------------------

        imported_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE dataset_id = ?
            """,
            (dataset_id,),
        ).fetchone()[0]

        if imported_count == 0:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Dataset has not been imported yet. "
                    "Import the dataset before publishing."
                ),
            )

        # -----------------------------------------------------
        # 4. Check latest validation report
        # -----------------------------------------------------

        validation = connection.execute(
            """
            SELECT
                error_count,
                validation_status
            FROM dataset_validation_reports
            WHERE dataset_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (dataset_id,),
        ).fetchone()

        # -----------------------------------------------------
        # 5. Legacy dataset compatibility
        # -----------------------------------------------------

        if validation is None:

            # This is allowed ONLY because:
            #
            #   status == validated
            #   imported_count > 0
            #
            # This handles datasets that were processed/imported
            # before validation reports were introduced.

            pass

        else:

            error_count = validation[0]
            validation_status = validation[1]

            if error_count > 0:

                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Dataset has validation errors and "
                        "cannot be published."
                    ),
                )

            if validation_status != "passed":

                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Dataset validation status is "
                        f"'{validation_status}', not 'passed'."
                    ),
                )

        # -----------------------------------------------------
        # 6. Publish dataset
        # -----------------------------------------------------

        connection.execute(
            """
            UPDATE datasets
            SET
                status = 'published',
                published_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (dataset_id,),
        )

        # -----------------------------------------------------
        # 7. Create audit record
        # -----------------------------------------------------

        connection.execute(
            """
            INSERT INTO dataset_publish_history (
                dataset_id,
                published_by
            )
            VALUES (?, ?)
            """,
            (
                dataset_id,
                "admin",
            ),
        )

        connection.commit()

        # -----------------------------------------------------
        # 8. Fetch final state
        # -----------------------------------------------------

        published_dataset = connection.execute(
            """
            SELECT
                id,
                academic_year_id,
                status,
                published_at
            FROM datasets
            WHERE id = ?
            """,
            (dataset_id,),
        ).fetchone()

        return {
            "success": True,
            "message": "Dataset published successfully.",
            "dataset": {
                "id": published_dataset[0],
                "academic_year_id": published_dataset[1],
                "dataset_type": dataset_type,
                "status": published_dataset[2],
                "published_at": published_dataset[3],
                "imported_opportunities": imported_count,
            },
        }

    except HTTPException:

        connection.rollback()
        raise

    except Exception as exc:

        connection.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Dataset publishing failed: {exc}",
        )

    finally:

        connection.close()