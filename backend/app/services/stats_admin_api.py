from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from app.db.turso import get_connection
from app.services.dataset_pipeline import run_dataset_pipeline
from app.services.ingestion import extract_table, load_dataset
from app.services.turso_importer import import_canonical_data


MAX_UPLOAD_BYTES = 4 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
ALLOWED_DATASET_TYPES = {"placement", "internship", "student_detail", "combined"}

app = FastAPI(title="Placement Cell Statistics Admin")


def _verify_session(token: str | None) -> bool:
    secret = os.getenv("ADMIN_SESSION_SECRET") or os.getenv("ADMIN_PASSWORD")
    if not secret or not token:
        return False
    try:
        expiry_text, signature = token.split(".", 1)
        expiry = int(expiry_text)
        now = int(time.time())
        if expiry <= now:
            return False
        if expiry > now + 8 * 60 * 60 + 60:
            return False
        expected = hmac.new(
            secret.encode("utf-8"), expiry_text.encode("ascii"), hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)
    except (ValueError, TypeError):
        return False


@app.middleware("http")
async def require_admin(request: Request, call_next):
    if not _verify_session(request.cookies.get("admin_auth")):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    return await call_next(request)


def _connection():
    connection = get_connection()
    connection.execute(
        """CREATE TABLE IF NOT EXISTS dataset_source_files (
            dataset_id INTEGER PRIMARY KEY,
            file_bytes BLOB NOT NULL,
            file_size INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            content_type TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS dataset_validation_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id INTEGER NOT NULL,
            rows_count INTEGER NOT NULL DEFAULT 0,
            columns_count INTEGER NOT NULL DEFAULT 0,
            duplicate_rows INTEGER NOT NULL DEFAULT 0,
            error_count INTEGER NOT NULL DEFAULT 0,
            warning_count INTEGER NOT NULL DEFAULT 0,
            validation_status TEXT NOT NULL,
            report_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS dataset_publish_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id INTEGER NOT NULL,
            published_by TEXT NOT NULL DEFAULT 'admin',
            published_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
        )"""
    )
    connection.commit()
    return connection


def _json_report(row: Any) -> dict[str, Any] | None:
    if not row:
        return None
    try:
        report = json.loads(row[7]) if row[7] else None
    except (ValueError, TypeError):
        report = None
    return {
        "id": row[0],
        "rows": row[1],
        "columns": row[2],
        "duplicate_rows": row[3],
        "errors": row[4],
        "warnings": row[5],
        "status": row[6],
        "report": report,
        "created_at": row[8],
    }


def _preview(file_path: Path) -> list[dict[str, Any]]:
    raw = load_dataset(file_path)
    table, _ = extract_table(raw)
    table = table.head(15)
    result: list[dict[str, Any]] = []
    for _, row in table.iterrows():
        item: dict[str, Any] = {}
        for column, value in row.items():
            item[str(column)] = None if pd.isna(value) else str(value)
        result.append(item)
    return result


def _temporary_file(filename: str, data: bytes) -> Path:
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Only CSV, XLSX, and XLS files are supported.")
    handle = tempfile.NamedTemporaryFile(prefix="pcell-", suffix=extension, delete=False)
    try:
        handle.write(data)
        return Path(handle.name)
    finally:
        handle.close()


@app.get("/")
def get_action(action: str, academic_year_id: int | None = None, dataset_id: int | None = None):
    connection = _connection()
    try:
        if action == "years":
            rows = connection.execute(
                "SELECT id, year_label, start_year, end_year, status, created_at "
                "FROM academic_years ORDER BY start_year DESC"
            ).fetchall()
            return {"count": len(rows), "academic_years": [
                {"id": r[0], "year_label": r[1], "start_year": r[2], "end_year": r[3], "status": r[4], "created_at": r[5]}
                for r in rows
            ]}

        if action == "datasets":
            sql = """SELECT d.id, d.academic_year_id, ay.year_label, d.dataset_type,
                     d.version, d.source_filename, d.row_count, d.status, d.uploaded_at,
                     d.published_at, d.uploaded_by,
                     (SELECT COUNT(*) FROM opportunities o WHERE o.dataset_id=d.id),
                     (SELECT COUNT(*) FROM dataset_source_files f WHERE f.dataset_id=d.id)
                     FROM datasets d JOIN academic_years ay ON ay.id=d.academic_year_id"""
            args: tuple[Any, ...] = ()
            if academic_year_id is not None:
                sql += " WHERE d.academic_year_id = ?"
                args = (academic_year_id,)
            sql += " ORDER BY ay.start_year DESC, d.version DESC, d.id DESC"
            rows = connection.execute(sql, args).fetchall()
            datasets = [{
                "id": r[0], "academic_year_id": r[1], "academic_year": r[2],
                "dataset_type": r[3], "version": r[4], "source_filename": r[5],
                "row_count": r[6], "status": r[7], "uploaded_at": r[8],
                "published_at": r[9], "uploaded_by": r[10],
                "imported_opportunities": r[11], "imported": r[11] > 0,
                "source_available": r[12] > 0,
            } for r in rows]
            return {"count": len(datasets), "datasets": datasets}

        if action == "dataset" and dataset_id is not None:
            dataset = connection.execute(
                """SELECT d.id, d.academic_year_id, ay.year_label, d.dataset_type,
                   d.version, d.source_filename, d.row_count, d.status, d.uploaded_at,
                   d.published_at, d.uploaded_by,
                   (SELECT COUNT(*) FROM opportunities o WHERE o.dataset_id=d.id),
                   (SELECT COUNT(*) FROM dataset_source_files f WHERE f.dataset_id=d.id)
                   FROM datasets d JOIN academic_years ay ON ay.id=d.academic_year_id
                   WHERE d.id=?""", (dataset_id,)
            ).fetchone()
            if not dataset:
                raise HTTPException(404, "Dataset not found")
            validation = connection.execute(
                "SELECT id, rows_count, columns_count, duplicate_rows, error_count, "
                "warning_count, validation_status, report_json, created_at "
                "FROM dataset_validation_reports WHERE dataset_id=? ORDER BY id DESC LIMIT 1",
                (dataset_id,),
            ).fetchone()
            return {"dataset": {
                "id": dataset[0], "academic_year_id": dataset[1], "academic_year": dataset[2],
                "dataset_type": dataset[3], "version": dataset[4], "source_filename": dataset[5],
                "row_count": dataset[6], "status": dataset[7], "uploaded_at": dataset[8],
                "published_at": dataset[9], "uploaded_by": dataset[10],
                "imported": dataset[11] > 0, "imported_opportunities": dataset[11],
                "source_available": dataset[12] > 0,
            }, "validation": _json_report(validation)}

        raise HTTPException(400, "Unknown action or missing dataset_id")
    finally:
        connection.close()


@app.post("/")
async def post_action(request: Request):
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type:
        form = await request.form()
        action = str(form.get("action", ""))
        if action not in {"preview", "upload"}:
            raise HTTPException(400, "Unknown action")
        file = form.get("file")
        if not isinstance(file, UploadFile) and not hasattr(file, "read"):
            raise HTTPException(400, "Choose a CSV or Excel file")
        filename = Path(str(getattr(file, "filename", ""))).name
        extension = Path(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(400, "Only CSV, XLSX, and XLS files are supported.")
        file_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
        if not file_bytes:
            raise HTTPException(400, "Uploaded file is empty")
        if len(file_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "Maximum upload size is 4 MiB")
        temp_path = _temporary_file(filename, file_bytes)
        try:
            if action == "preview":
                return {"filename": filename, "rows": _preview(temp_path)}
            try:
                academic_year_id = int(str(form.get("academic_year_id", "")))
            except ValueError:
                raise HTTPException(400, "Choose an academic year")
            dataset_type = str(form.get("dataset_type", ""))
            uploaded_by = str(form.get("uploaded_by", "")).strip() or "admin"
            if dataset_type not in ALLOWED_DATASET_TYPES:
                raise HTTPException(400, "Invalid dataset type")
            return _upload_and_validate(academic_year_id, dataset_type, uploaded_by,
                                        filename, file_bytes, getattr(file, "content_type", None), temp_path)
        finally:
            temp_path.unlink(missing_ok=True)

    body = await request.json()
    action = str(body.get("action", ""))
    if action == "create-year":
        label = str(body.get("year_label", "")).strip()
        start_year, end_year = int(body.get("start_year", 0)), int(body.get("end_year", 0))
        if not label or end_year != start_year + 1:
            raise HTTPException(400, "Enter a year label and consecutive start/end years")
        connection = _connection()
        try:
            cursor = connection.execute(
                "INSERT INTO academic_years (year_label,start_year,end_year,status) VALUES (?,?,?,'draft')",
                (label, start_year, end_year),
            )
            connection.commit()
            return {"success": True, "academic_year": {"id": cursor.lastrowid, "year_label": label,
                    "start_year": start_year, "end_year": end_year, "status": "draft"}}
        except Exception as exc:
            connection.rollback()
            if "UNIQUE" in str(exc).upper():
                raise HTTPException(409, "Academic year already exists")
            raise
        finally:
            connection.close()

    dataset_id = body.get("dataset_id")
    if action == "import" and dataset_id is not None:
        return _import_dataset(int(dataset_id))
    if action == "publish" and dataset_id is not None:
        return _publish_dataset(int(dataset_id), str(body.get("published_by", "admin")))
    if action == "delete" and dataset_id is not None:
        return _delete_failed_dataset(int(dataset_id))
    raise HTTPException(400, "Unknown action or missing dataset_id")


def _upload_and_validate(academic_year_id: int, dataset_type: str, uploaded_by: str,
                         filename: str, file_bytes: bytes, content_type: str | None,
                         temp_path: Path) -> dict[str, Any]:
    connection = _connection()
    dataset_id = None
    try:
        year = connection.execute("SELECT year_label FROM academic_years WHERE id=?", (academic_year_id,)).fetchone()
        if not year:
            raise HTTPException(404, "Academic year not found")
        version = connection.execute(
            "SELECT COALESCE(MAX(version),0)+1 FROM datasets WHERE academic_year_id=? AND dataset_type=?",
            (academic_year_id, dataset_type),
        ).fetchone()[0]
        cursor = connection.execute(
            "INSERT INTO datasets (academic_year_id,dataset_type,version,source_filename,row_count,status,uploaded_by) "
            "VALUES (?,?,?,?,0,'processing',?)",
            (academic_year_id, dataset_type, version, filename, uploaded_by),
        )
        dataset_id = int(cursor.lastrowid)
        connection.execute(
            "INSERT INTO dataset_source_files (dataset_id,file_bytes,file_size,sha256,content_type) VALUES (?,?,?,?,?)",
            (dataset_id, file_bytes, len(file_bytes), hashlib.sha256(file_bytes).hexdigest(), content_type),
        )
        connection.commit()
    except HTTPException:
        connection.rollback()
        raise
    except Exception as exc:
        connection.rollback()
        raise HTTPException(500, f"Could not save source dataset: {exc}")
    finally:
        connection.close()

    try:
        result = run_dataset_pipeline(temp_path, academic_year_id, dataset_id, year[0], dataset_type)
        report = {
            "source_filename": result.source_filename, "raw_rows": result.raw_rows,
            "raw_columns": result.raw_columns, "header_row": result.header_row,
            "table_rows": result.table_rows, "table_columns": result.table_columns,
            "cleaned_rows": result.cleaned_rows, "canonical_counts": result.canonical_counts,
            "errors": result.errors, "warnings": result.warnings,
            "duplicate_analysis": result.domain_duplicates,
            "duplicate_classifications": result.duplicate_classifications,
            "student_analysis": result.student_analysis,
        }
        connection = _connection()
        try:
            connection.execute("UPDATE datasets SET row_count=?, status=? WHERE id=?",
                               (result.cleaned_rows, "failed" if result.errors else "validated", dataset_id))
            connection.execute(
                "INSERT INTO dataset_validation_reports (dataset_id,rows_count,columns_count,duplicate_rows,error_count,warning_count,validation_status,report_json) "
                "VALUES (?,?,?,0,?,?,?,?)",
                (dataset_id, result.cleaned_rows, result.table_columns, len(result.errors), len(result.warnings),
                 "failed" if result.errors else "passed", json.dumps(report, default=str)),
            )
            connection.commit()
        finally:
            connection.close()
        return {"success": not bool(result.errors),
                "message": "Dataset validated successfully" if not result.errors else "Validation completed with errors",
                "dataset": {"id": dataset_id, "academic_year_id": academic_year_id, "academic_year": year[0],
                            "dataset_type": dataset_type, "version": version, "filename": filename,
                            "status": "failed" if result.errors else "validated"},
                "validation": {"raw_rows": result.raw_rows, "cleaned_rows": result.cleaned_rows,
                               "students": result.canonical_counts.get("students", 0),
                               "companies": result.canonical_counts.get("companies", 0),
                               "courses": result.canonical_counts.get("courses", 0),
                               "opportunities": result.canonical_counts.get("opportunities", 0),
                               "errors": len(result.errors), "warnings": len(result.warnings),
                               "error_details": result.errors, "warning_details": result.warnings}}
    except HTTPException:
        raise
    except Exception as exc:
        connection = _connection()
        try:
            connection.execute("UPDATE datasets SET status='failed' WHERE id=?", (dataset_id,))
            connection.commit()
        finally:
            connection.close()
        raise HTTPException(500, f"Dataset processing failed: {exc}")


def _import_dataset(dataset_id: int) -> dict[str, Any]:
    connection = _connection()
    try:
        row = connection.execute(
            "SELECT d.academic_year_id, ay.year_label, d.dataset_type, d.status, d.published_at, "
            "f.file_bytes FROM datasets d JOIN academic_years ay ON ay.id=d.academic_year_id "
            "LEFT JOIN dataset_source_files f ON f.dataset_id=d.id WHERE d.id=?", (dataset_id,)
        ).fetchone()
    finally:
        connection.close()
    if not row:
        raise HTTPException(404, "Dataset not found")
    academic_year_id, year_label, dataset_type, status, published_at, file_bytes = row
    if status != "validated" or published_at is not None:
        raise HTTPException(400, "Only validated, unpublished datasets can be imported")
    connection = _connection()
    try:
        existing_count = connection.execute(
            "SELECT COUNT(*) FROM opportunities WHERE dataset_id=?", (dataset_id,)
        ).fetchone()[0]
    finally:
        connection.close()
    if existing_count:
        return {"success": True, "message": "Dataset is already imported", "dataset": {
            "id": dataset_id, "academic_year_id": academic_year_id, "academic_year": year_label,
            "dataset_type": dataset_type, "status": "validated", "imported": True},
            "import": {"students": 0, "companies": 0, "courses": 0, "opportunities": existing_count}}
    if not file_bytes:
        raise HTTPException(400, "Validated source file is unavailable")
    connection = _connection()
    try:
        filename = connection.execute("SELECT source_filename FROM datasets WHERE id=?", (dataset_id,)).fetchone()[0]
    finally:
        connection.close()
    temp_path = _temporary_file(str(filename), bytes(file_bytes))
    try:
        pipeline = run_dataset_pipeline(temp_path, academic_year_id, dataset_id, year_label, dataset_type)
        if pipeline.errors:
            raise HTTPException(400, {"message": "Dataset validation now fails", "errors": pipeline.errors})
        imported = import_canonical_data(pipeline.canonical_data, academic_year_id, dataset_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, f"Dataset import failed: {exc}")
    finally:
        temp_path.unlink(missing_ok=True)
    connection = _connection()
    try:
        connection.execute("DELETE FROM dataset_source_files WHERE dataset_id=?", (dataset_id,))
        connection.commit()
    finally:
        connection.close()
    return {"success": True, "message": "Dataset imported successfully",
            "dataset": {"id": dataset_id, "academic_year_id": academic_year_id,
                        "academic_year": year_label, "dataset_type": dataset_type,
                        "status": "validated", "imported": True}, "import": imported}


def _publish_dataset(dataset_id: int, published_by: str) -> dict[str, Any]:
    connection = _connection()
    try:
        dataset = connection.execute(
            "SELECT academic_year_id,dataset_type,status,published_at FROM datasets WHERE id=?", (dataset_id,)
        ).fetchone()
        if not dataset:
            raise HTTPException(404, "Dataset not found")
        year_id, dataset_type, status, published_at = dataset
        if status != "validated" or published_at:
            raise HTTPException(400, "Only validated, unpublished datasets can be published")
        opportunities = connection.execute("SELECT COUNT(*) FROM opportunities WHERE dataset_id=?", (dataset_id,)).fetchone()[0]
        if not opportunities:
            raise HTTPException(400, "Import the dataset before publishing")
        validation = connection.execute(
            "SELECT error_count,validation_status FROM dataset_validation_reports WHERE dataset_id=? ORDER BY id DESC LIMIT 1",
            (dataset_id,),
        ).fetchone()
        if not validation or validation[0] > 0 or validation[1] != "passed":
            raise HTTPException(400, "Dataset must have a passing validation report")
        connection.execute("UPDATE datasets SET status='published',published_at=CURRENT_TIMESTAMP WHERE id=?", (dataset_id,))
        connection.execute("INSERT INTO dataset_publish_history (dataset_id,published_by) VALUES (?,?)",
                            (dataset_id, published_by or "admin"))
        connection.commit()
        return {"success": True, "message": "Dataset published successfully", "dataset": {
            "id": dataset_id, "academic_year_id": year_id, "dataset_type": dataset_type,
            "status": "published", "imported_opportunities": opportunities}}
    except HTTPException:
        connection.rollback()
        raise
    finally:
        connection.close()


def _delete_failed_dataset(dataset_id: int) -> dict[str, Any]:
    connection = _connection()
    try:
        row = connection.execute("SELECT status,published_at FROM datasets WHERE id=?", (dataset_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Dataset not found")
        if row[0] != "failed" or row[1] is not None:
            raise HTTPException(400, "Only failed, unpublished datasets can be deleted")
        connection.execute("DELETE FROM dataset_validation_reports WHERE dataset_id=?", (dataset_id,))
        connection.execute("DELETE FROM dataset_publish_history WHERE dataset_id=?", (dataset_id,))
        connection.execute("DELETE FROM dataset_source_files WHERE dataset_id=?", (dataset_id,))
        connection.execute("DELETE FROM datasets WHERE id=?", (dataset_id,))
        connection.commit()
        return {"success": True, "message": "Failed dataset deleted", "dataset_id": dataset_id}
    except HTTPException:
        connection.rollback()
        raise
    finally:
        connection.close()
