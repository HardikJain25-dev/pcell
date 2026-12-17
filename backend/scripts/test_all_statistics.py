from app.repositories.statistics_data import (
    get_opportunity_rows,
)

from app.services.statistics import (
    calculate_statistics,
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


def print_line():
    print("-" * 80)


def main():

    all_stats = []

    # =========================================================
    # CALCULATE ALL YEARS
    # =========================================================

    for year in ACADEMIC_YEARS:

        rows = get_opportunity_rows(
            academic_year_id=year["id"]
        )

        stats = calculate_statistics(
            rows,
            academic_year=year["label"],
        )

        all_stats.append(stats)

    # =========================================================
    # YEAR-WISE SUMMARY
    # =========================================================

    print()
    print("=" * 80)
    print("PLACEMENT CELL — MULTI-YEAR STATISTICS")
    print("=" * 80)

    print()

    print(
        f"{'Year':<12}"
        f"{'Opportunities':<16}"
        f"{'Students':<12}"
        f"{'Companies':<12}"
        f"{'Courses':<10}"
        f"{'Internships':<14}"
        f"{'Placements':<12}"
    )

    print_line()

    for stats in all_stats:

        overall = stats["overall"]

        print(
            f"{stats['academic_year']:<12}"
            f"{overall['total_opportunities']:<16}"
            f"{overall['unique_students']:<12}"
            f"{overall['unique_companies']:<12}"
            f"{overall['unique_courses']:<10}"
            f"{overall['internships']:<14}"
            f"{overall['placements']:<12}"
        )

    # =========================================================
    # FINANCIAL SUMMARY
    # =========================================================

    print()
    print("=" * 80)
    print("FINANCIAL SUMMARY")
    print("=" * 80)

    for stats in all_stats:

        overall = stats["overall"]

        print()
        print(stats["academic_year"])

        print_line()

        print(
            "Internship:",
            overall["internship_financials"],
        )

        print(
            "Placement:",
            overall["placement_financials"],
        )

    # =========================================================
    # EVIDENCE SUMMARY
    # =========================================================

    print()
    print("=" * 80)
    print("EVIDENCE QUALITY")
    print("=" * 80)

    for stats in all_stats:

        print()
        print(stats["academic_year"])

        print_line()

        evidence = stats["evidence"]

        # calculate_evidence_statistics() returns:
        #
        # {
        #     "total": 63,
        #     "explicit": {
        #         "count": 17,
        #         "percentage": 26.98
        #     },
        #     ...
        # }
        #
        # So "total" is an integer and must be handled
        # separately.

        print(
            f"{'Total':<15}"
            f"{evidence['total']:>5}"
        )

        print()

        for key in [
            "explicit",
            "partial",
            "financial_only",
            "profile_only",
            "unknown",
        ]:

            value = evidence.get(
                key,
                {
                    "count": 0,
                    "percentage": 0.0,
                },
            )

            print(
                f"{key:<15}"
                f"{value['count']:>5}"
                f" ({value['percentage']:>6.2f}%)"
            )

    # =========================================================
    # COURSE SUMMARY
    # =========================================================

    print()
    print("=" * 80)
    print("COURSE SUMMARY")
    print("=" * 80)

    for stats in all_stats:

        print()
        print(stats["academic_year"])

        print_line()

        for course in stats["courses"]:

            print(
                f"{course['course']:<45}"
                f"{course['total_opportunities']:>5}"
            )

    # =========================================================
    # COMPANY SUMMARY
    # =========================================================

    print()
    print("=" * 80)
    print("COMPANY SUMMARY")
    print("=" * 80)

    for stats in all_stats:

        print()
        print(stats["academic_year"])

        print_line()

        for company in stats["companies"]:

            print(
                f"{company['company']:<45}"
                f"{company['total_opportunities']:>5}"
            )


if __name__ == "__main__":
    main()