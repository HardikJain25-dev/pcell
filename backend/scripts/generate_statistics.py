from __future__ import annotations

from app.repositories.statistics_data import (
    get_opportunity_rows,
)

from app.services.statistics import (
    calculate_statistics,
)

from app.services.statistics_repository import (
    clear_dataset_statistics,
    save_statistics_batch,
)


ACADEMIC_YEARS = [
    {
        "id": 3,
        "label": "2022-23",
    },
    {
        "id": 2,
        "label": "2024-25",
    },
    {
        "id": 1,
        "label": "2025-26",
    },
]


def add_metric(
    metrics: list,
    key: str,
    value,
    source_dataset_id: int | None,
):
    """
    Add a numeric metric if it exists.
    """

    if value is None:
        return

    metrics.append(
        {
            "metric_key": key,
            "metric_value": value,
            "scope_type": "overall",
            "scope_id": None,
            "source_dataset_id": source_dataset_id,
        }
    )


def generate_year_statistics(
    academic_year_id: int,
    academic_year_label: str,
):

    rows = get_opportunity_rows(
        academic_year_id=academic_year_id
    )

    if not rows:
        print(
            f"No opportunities found for "
            f"{academic_year_label}"
        )
        return 0

    stats = calculate_statistics(
        rows,
        academic_year=academic_year_label,
    )

    overall = stats["overall"]

    # Determine source dataset IDs.
    dataset_ids = {
        row["dataset_id"]
        for row in rows
        if row.get("dataset_id") is not None
    }

    source_dataset_id = None

    if len(dataset_ids) == 1:
        source_dataset_id = next(
            iter(dataset_ids)
        )

    metrics = []

    # =========================================================
    # OVERALL COUNTS
    # =========================================================

    add_metric(
        metrics,
        "total_opportunities",
        overall["total_opportunities"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "unique_students",
        overall["unique_students"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "unique_companies",
        overall["unique_companies"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "unique_courses",
        overall["unique_courses"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internships",
        overall["internships"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placements",
        overall["placements"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "financial_records",
        overall["financial_records"],
        source_dataset_id,
    )

    # =========================================================
    # EVIDENCE
    # =========================================================

    evidence = overall["evidence"]

    add_metric(
        metrics,
        "evidence_explicit",
        evidence["explicit"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "evidence_partial",
        evidence["partial"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "evidence_financial_only",
        evidence["financial_only"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "evidence_profile_only",
        evidence["profile_only"],
        source_dataset_id,
    )

    # =========================================================
    # INTERNSHIP FINANCIALS
    # =========================================================

    internship_financials = (
        overall["internship_financials"]
    )

    add_metric(
        metrics,
        "internship_paid_count",
        internship_financials["paid_count"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internship_unpaid_count",
        internship_financials["unpaid_count"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internship_financial_count",
        internship_financials["count"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internship_minimum",
        internship_financials["minimum"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internship_maximum",
        internship_financials["maximum"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internship_average",
        internship_financials["average"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "internship_median",
        internship_financials["median"],
        source_dataset_id,
    )

    # =========================================================
    # PLACEMENT FINANCIALS
    # =========================================================

    placement_financials = (
        overall["placement_financials"]
    )

    add_metric(
        metrics,
        "placement_paid_count",
        placement_financials["paid_count"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placement_unpaid_count",
        placement_financials["unpaid_count"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placement_financial_count",
        placement_financials["count"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placement_minimum",
        placement_financials["minimum"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placement_maximum",
        placement_financials["maximum"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placement_average",
        placement_financials["average"],
        source_dataset_id,
    )

    add_metric(
        metrics,
        "placement_median",
        placement_financials["median"],
        source_dataset_id,
    )

    # =========================================================
    # REPLACE EXISTING GENERATED METRICS
    # =========================================================

    clear_dataset_statistics(
        academic_year_id=academic_year_id,
        dataset_id=source_dataset_id,
    )

    inserted = save_statistics_batch(
        academic_year_id=academic_year_id,
        statistics=metrics,
    )

    print(
        f"{academic_year_label}: "
        f"{inserted} statistics saved"
    )

    return inserted


def main():

    print()
    print("=" * 70)
    print("GENERATING PLACEMENT STATISTICS")
    print("=" * 70)

    total = 0

    for year in ACADEMIC_YEARS:

        total += generate_year_statistics(
            academic_year_id=year["id"],
            academic_year_label=year["label"],
        )

    print()
    print("=" * 70)
    print(
        f"TOTAL STATISTICS SAVED: {total}"
    )
    print("=" * 70)


if __name__ == "__main__":
    main()