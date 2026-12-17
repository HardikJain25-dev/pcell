from fastapi import APIRouter, HTTPException
from app.services.public_statistics import (
    get_public_statistics,
    get_public_statistics_by_year,
)
from app.services.statistics_api_repository import (
    get_available_years,
    get_statistics,
)

router = APIRouter(
    prefix="/api/statistics",
    tags=["Statistics"],
)

@router.get("/public/{year_label}")
def public_statistics(year_label: str):

    try:
        return get_public_statistics_by_year(year_label=year_label)

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

@router.get("/years")
def available_years():
    return {
        "years": get_available_years()
    }


@router.get("/{academic_year_id}")
def statistics(academic_year_id: int):

    metrics = get_statistics(
        academic_year_id=academic_year_id
    )

    if not metrics:
        raise HTTPException(
            status_code=404,
            detail="No statistics found for this academic year.",
        )

    return {
        "academic_year_id": academic_year_id,
        "metrics": metrics,
    }