from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean, median
from typing import Any


def _safe_number(value: Any) -> float | None:
    """Convert a value to a finite float."""
    if value is None:
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        return None

    if number != number:  # NaN
        return None

    if number in (float("inf"), float("-inf")):
        return None

    return number


def _financial_values(rows: list[dict]) -> list[float]:
    """
    Extract financial values.

    For a range, use the midpoint for average/median calculations.

    Example:
        5,000–10,000 -> 7,500
    """

    values = []

    for row in rows:
        minimum = _safe_number(row.get("financial_min"))
        maximum = _safe_number(row.get("financial_max"))

        if minimum is None and maximum is None:
            continue

        if minimum is None:
            value = maximum

        elif maximum is None:
            value = minimum

        else:
            value = (minimum + maximum) / 2

        if value is not None:
            values.append(value)

    return values


def _financial_summary(rows: list[dict]) -> dict:
    """
    Calculate financial statistics.

    Important:
    - Unpaid records (0) are counted separately.
    - Zero is NOT included in paid monetary statistics.
    - Missing financial information is excluded.
    """

    paid_values = []
    unpaid_count = 0
    missing_count = 0

    for row in rows:

        minimum = _safe_number(
            row.get("financial_min")
        )

        maximum = _safe_number(
            row.get("financial_max")
        )

        # No financial information
        if minimum is None and maximum is None:
            missing_count += 1
            continue

        # Unpaid
        if (
            minimum == 0
            and (
                maximum == 0
                or maximum is None
            )
        ):
            unpaid_count += 1
            continue

        # One-sided financial value
        if minimum is None:
            value = maximum

        elif maximum is None:
            value = minimum

        # Range
        else:
            value = (minimum + maximum) / 2

        if value is None:
            missing_count += 1
            continue

        if value > 0:
            paid_values.append(value)
        else:
            unpaid_count += 1

    if paid_values:
        financial_stats = {
            "count": len(paid_values),
            "minimum": min(paid_values),
            "maximum": max(paid_values),
            "average": round(
                mean(paid_values),
                2,
            ),
            "median": median(paid_values),
        }
    else:
        financial_stats = {
            "count": 0,
            "minimum": None,
            "maximum": None,
            "average": None,
            "median": None,
        }

    return {
        **financial_stats,
        "paid_count": len(paid_values),
        "unpaid_count": unpaid_count,
        "missing_count": missing_count,
    }

def _count_by(rows: list[dict], key: str) -> dict[str, int]:
    counter = Counter()

    for row in rows:
        value = row.get(key)

        if value is None or str(value).strip() == "":
            value = "Unknown"

        counter[str(value)] += 1

    return dict(counter)


def _unique_count(rows: list[dict], key: str) -> int:
    values = {
        str(row[key]).strip()
        for row in rows
        if row.get(key) is not None
        and str(row[key]).strip()
    }

    return len(values)


def calculate_overall_statistics(
    rows: list[dict],
) -> dict[str, Any]:
    """Calculate overall statistics."""

    internship_rows = [
        row
        for row in rows
        if row.get("opportunity_type") == "Internship"
    ]

    placement_rows = [
        row
        for row in rows
        if row.get("opportunity_type") == "Placement"
    ]

    explicit_rows = [
        row
        for row in rows
        if row.get("evidence_level") == "EXPLICIT"
    ]

    partial_rows = [
        row
        for row in rows
        if row.get("evidence_level") == "PARTIAL"
    ]

    financial_rows = [
        row
        for row in rows
        if (
            row.get("financial_min") is not None
            or row.get("financial_max") is not None
        )
    ]

    return {
        "total_opportunities": len(rows),

        "unique_students": _unique_count(
            rows,
            "student_id",
        ),

        "unique_companies": _unique_count(
            rows,
            "company_id",
        ),

        "unique_courses": _unique_count(
            rows,
            "course_id",
        ),

        "internships": len(internship_rows),

        "placements": len(placement_rows),

        "financial_records": len(financial_rows),

"financial_data_quality": {
    "with_financial_information": len(
        financial_rows
    ),
    "without_financial_information": (
        len(rows) - len(financial_rows)
    ),
},

        "evidence": {
            "explicit": len(explicit_rows),
            "partial": len(partial_rows),
            "financial_only": len(
                [
                    row
                    for row in rows
                    if row.get("evidence_level")
                    == "FINANCIAL_ONLY"
                ]
            ),
            "profile_only": len(
                [
                    row
                    for row in rows
                    if row.get("evidence_level")
                    == "PROFILE_ONLY"
                ]
            ),
        },

        "internship_financials": _financial_summary(
            internship_rows
        ),

        "placement_financials": _financial_summary(
            placement_rows
        ),

        "opportunities_by_type": _count_by(
            rows,
            "opportunity_type",
        ),

        "opportunities_by_evidence": _count_by(
            rows,
            "evidence_level",
        ),
    }


def calculate_course_statistics(
    rows: list[dict],
) -> list[dict]:
    """Calculate statistics grouped by course."""

    groups = defaultdict(list)

    for row in rows:
        course = row.get("course_name")

        if not course:
            course = "Unknown"

        groups[str(course)].append(row)

    results = []

    for course, course_rows in groups.items():

        internships = [
            row
            for row in course_rows
            if row.get("opportunity_type") == "Internship"
        ]

        placements = [
            row
            for row in course_rows
            if row.get("opportunity_type") == "Placement"
        ]

        results.append(
            {
                "course": course,

                "total_opportunities": len(
                    course_rows
                ),

                "unique_students": _unique_count(
                    course_rows,
                    "student_id",
                ),

                "companies": _unique_count(
                    course_rows,
                    "company_id",
                ),

                "internships": len(internships),

                "placements": len(placements),

                "financials": _financial_summary(
                    course_rows
                ),
            }
        )

    return sorted(
        results,
        key=lambda item: item["total_opportunities"],
        reverse=True,
    )


def calculate_company_statistics(
    rows: list[dict],
) -> list[dict]:
    """Calculate statistics grouped by company."""

    groups = defaultdict(list)

    for row in rows:
        company = row.get("company_name")

        if not company:
            company = "Unknown"

        groups[str(company)].append(row)

    results = []

    for company, company_rows in groups.items():

        internships = [
            row
            for row in company_rows
            if row.get("opportunity_type") == "Internship"
        ]

        placements = [
            row
            for row in company_rows
            if row.get("opportunity_type") == "Placement"
        ]

        results.append(
            {
    "company": company,

    "company_known": company != "Unknown",

    "total_opportunities": len(
        company_rows
    ),

    "unique_students": _unique_count(
        company_rows,
        "student_id",
    ),

    "courses": _unique_count(
        company_rows,
        "course_id",
    ),

    "internships": len(internships),

    "placements": len(placements),

    "financials": _financial_summary(
        company_rows
    ),
}
        )

    return sorted(
        results,
        key=lambda item: item["total_opportunities"],
        reverse=True,
    )


def calculate_evidence_statistics(
    rows: list[dict],
) -> dict[str, Any]:
    """Return evidence-quality statistics."""

    counter = Counter(
        row.get("evidence_level", "UNKNOWN")
        for row in rows
    )

    total = len(rows)

    def percentage(value: int) -> float:
        if total == 0:
            return 0.0

        return round(
            (value / total) * 100,
            2,
        )

    return {
        "total": total,

        "explicit": {
            "count": counter.get("EXPLICIT", 0),
            "percentage": percentage(
                counter.get("EXPLICIT", 0)
            ),
        },

        "partial": {
            "count": counter.get("PARTIAL", 0),
            "percentage": percentage(
                counter.get("PARTIAL", 0)
            ),
        },

        "financial_only": {
            "count": counter.get("FINANCIAL_ONLY", 0),
            "percentage": percentage(
                counter.get("FINANCIAL_ONLY", 0)
            ),
        },

        "profile_only": {
            "count": counter.get("PROFILE_ONLY", 0),
            "percentage": percentage(
                counter.get("PROFILE_ONLY", 0)
            ),
        },

        "unknown": {
            "count": counter.get("UNKNOWN", 0),
            "percentage": percentage(
                counter.get("UNKNOWN", 0)
            ),
        },
    }


def calculate_statistics(
    rows: list[dict],
    academic_year: str | None = None,
) -> dict[str, Any]:
    """
    Main statistics-engine entry point.

    The same function can be used for:
        2022-23
        2024-25
        2025-26
        future academic years
    """

    return {
        "academic_year": academic_year,

        "overall": calculate_overall_statistics(
            rows
        ),

        "courses": calculate_course_statistics(
            rows
        ),

        "companies": calculate_company_statistics(
            rows
        ),

        "evidence": calculate_evidence_statistics(
            rows
        ),
    }