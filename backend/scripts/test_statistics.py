from app.repositories.statistics_data import (
    get_opportunity_rows,
)

from app.services.statistics import (
    calculate_statistics,
)


def print_section(title: str):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def main():

    # ---------------------------------------------------------
    # 2022-23
    # ---------------------------------------------------------

    rows_2022 = get_opportunity_rows(
        academic_year_id=3
    )

    stats_2022 = calculate_statistics(
        rows_2022,
        academic_year="2022-23",
    )

    print_section("2022-23")

    print(
        "Total opportunities:",
        stats_2022["overall"][
            "total_opportunities"
        ],
    )

    print(
        "Students:",
        stats_2022["overall"][
            "unique_students"
        ],
    )

    print(
        "Companies:",
        stats_2022["overall"][
            "unique_companies"
        ],
    )

    print(
        "Courses:",
        stats_2022["overall"][
            "unique_courses"
        ],
    )

    print(
        "Internships:",
        stats_2022["overall"][
            "internships"
        ],
    )

    print(
        "Placements:",
        stats_2022["overall"][
            "placements"
        ],
    )

    print(
        "Evidence:",
        stats_2022["overall"][
            "evidence"
        ],
    )

    print(
        "Internship financials:",
        stats_2022["overall"][
            "internship_financials"
        ],
    )

    # ---------------------------------------------------------
    # Course statistics
    # ---------------------------------------------------------

    print_section(
        "2022-23 COURSE STATISTICS"
    )

    for item in stats_2022["courses"]:
        print(
            item["course"],
            "→",
            item["total_opportunities"],
        )

    # ---------------------------------------------------------
    # Company statistics
    # ---------------------------------------------------------

    print_section(
        "2022-23 COMPANY STATISTICS"
    )

    for item in stats_2022["companies"]:
        print(
            item["company"],
            "→",
            item["total_opportunities"],
        )


if __name__ == "__main__":
    main()