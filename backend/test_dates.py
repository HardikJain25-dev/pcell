from app.services.date_parser import parse_date


ACADEMIC_YEAR = "2025-26"


test_dates = [
    "19th february",
    "19th Feburary",
    "18th feb",
    "19th Feb",
    "12th February",
    "5th March",
    "2nd March",
    "23rd February",
    "26th february",
    "18 April",
    "13th February",
]


for value in test_dates:

    result = parse_date(
        value,
        academic_year=ACADEMIC_YEAR
    )

    print(f"{value:20} → {result}")