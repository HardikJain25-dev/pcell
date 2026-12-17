from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ImportPreview:
    students: int
    companies: int
    courses: int
    opportunities: int
    errors: list[str]
    warnings: list[str]


def _safe_len(value: Any) -> int:
    if value is None:
        return 0

    try:
        return len(value)
    except TypeError:
        return 0


def preview_canonical_data(
    canonical_data: dict[str, Any],
) -> ImportPreview:
    """
    Dry-run preview of canonical data.

    IMPORTANT:
    This function does NOT write anything to Turso.
    """

    errors: list[str] = []
    warnings: list[str] = []

    students = canonical_data.get("students", [])
    companies = canonical_data.get("companies", [])
    courses = canonical_data.get("courses", [])
    opportunities = canonical_data.get("opportunities", [])

    # Basic structure validation
    required_keys = [
        "students",
        "companies",
        "courses",
        "opportunities",
    ]

    for key in required_keys:
        if key not in canonical_data:
            errors.append(
                f"Missing canonical collection: {key}"
            )

    # Basic record validation
    for index, student in enumerate(students):
        if not student.get("roll_no"):
            warnings.append(
                f"Student record {index} has no roll number."
            )

    for index, company in enumerate(companies):
        if not company.get("match_key"):
            errors.append(
                f"Company record {index} has no match_key."
            )

    for index, opportunity in enumerate(opportunities):
        if not opportunity.get("academic_year_id"):
            errors.append(
                f"Opportunity record {index} has no academic_year_id."
            )

        if not opportunity.get("opportunity_type"):
            errors.append(
                f"Opportunity record {index} has no opportunity_type."
            )

    # Informational warnings
    if not students:
        warnings.append("No student records found.")

    if not companies:
        warnings.append("No company records found.")

    if not courses:
        warnings.append("No course records found.")

    if not opportunities:
        warnings.append("No opportunity records found.")

    return ImportPreview(
        students=_safe_len(students),
        companies=_safe_len(companies),
        courses=_safe_len(courses),
        opportunities=_safe_len(opportunities),
        errors=errors,
        warnings=warnings,
    )