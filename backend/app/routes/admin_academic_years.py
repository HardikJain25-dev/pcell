from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.db.turso import get_connection


router = APIRouter(
    prefix="/api/admin/academic-years",
    tags=["Admin - Academic Years"],
)


@router.get("")
def get_academic_years():
    connection = get_connection()

    try:
        rows = connection.execute(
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
        ).fetchall()

        return {
            "count": len(rows),
            "academic_years": [
                {
                    "id": row[0],
                    "year_label": row[1],
                    "start_year": row[2],
                    "end_year": row[3],
                    "status": row[4],
                    "created_at": row[5],
                }
                for row in rows
            ],
        }

    finally:
        connection.close()


@router.post("")
def create_academic_year(
    year_label: str,
    start_year: int,
    end_year: int,
):
    if end_year != start_year + 1:
        raise HTTPException(
            status_code=400,
            detail="end_year must be exactly start_year + 1",
        )

    connection = get_connection()

    try:
        existing = connection.execute(
            """
            SELECT id
            FROM academic_years
            WHERE year_label = ?
            """,
            (year_label,),
        ).fetchone()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Academic year already exists",
            )

        cursor = connection.execute(
            """
            INSERT INTO academic_years (
                year_label,
                start_year,
                end_year,
                status
            )
            VALUES (?, ?, ?, 'draft')
            """,
            (
                year_label,
                start_year,
                end_year,
            ),
        )

        connection.commit()

        return {
            "success": True,
            "academic_year": {
                "id": cursor.lastrowid,
                "year_label": year_label,
                "start_year": start_year,
                "end_year": end_year,
                "status": "draft",
            },
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception as exc:
        connection.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to create academic year: {exc}",
        )

    finally:
        connection.close()
