import pandas as pd

from app.services.canonical_transformer import (
    prepare_canonical_records
)


def test_prepare_canonical_records():

    df = pd.DataFrame(
        [
            {
                "roll_no": "TEST001",
                "name": "Private Student",
                "gender": "Male",
                "category": "Unreserved",
                "course": "B.Com (Hons)",
                "company_name": "Example Corp",
                "company_match_key": "examplecorp",
                "ip_type": "Placement",
                "profile": "Analyst",
                "financial_min": 500000,
                "financial_max": 500000,
                "financial_currency": "INR",
                "financial_period": "annual",
                "date_of_selection_normalized": pd.Timestamp(
                    "2026-02-19"
                ),
                "date_of_circulation_of_drive_normalized": pd.Timestamp(
                    "2026-02-01"
                ),
            },
            {
                "roll_no": "TEST001",
                "name": "Private Student",
                "gender": "Male",
                "category": "Unreserved",
                "course": "B.Com (Hons)",
                "company_name": "Example Corp",
                "company_match_key": "examplecorp",
                "ip_type": "Internship",
                "profile": "Intern",
                "financial_min": 15000,
                "financial_max": 15000,
                "financial_currency": "INR",
                "financial_period": None,
                "date_of_selection_normalized": pd.Timestamp(
                    "2026-01-15"
                ),
                "date_of_circulation_of_drive_normalized": pd.Timestamp(
                    "2026-01-01"
                ),
            },
        ]
    )

    result = prepare_canonical_records(
        df,
        academic_year_id=1,
        dataset_id=1,
    )

    # One student
    assert len(result["students"]) == 1

    # One company
    assert len(result["companies"]) == 1

    # One course
    assert len(result["courses"]) == 1

    # Two opportunities
    assert len(result["opportunities"]) == 2

    # Both opportunities belong to same student
    assert (
        result["opportunities"][0]["student_id"]
        ==
        result["opportunities"][1]["student_id"]
    )

    # Both opportunities belong to same company
    assert (
        result["opportunities"][0]["company_id"]
        ==
        result["opportunities"][1]["company_id"]
    )

    # Both opportunities belong to same course
    assert (
        result["opportunities"][0]["course_id"]
        ==
        result["opportunities"][1]["course_id"]
    )


def test_missing_required_columns():

    df = pd.DataFrame(
        [
            {
                "roll_no": "TEST001",
                "name": "Private Student",
            }
        ]
    )

    try:

        prepare_canonical_records(
            df,
            academic_year_id=1,
            dataset_id=1,
        )

    except ValueError as exc:

        assert "Missing required columns" in str(exc)

    else:

        raise AssertionError(
            "Expected ValueError for missing required columns"
        )