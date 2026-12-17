from app.services.ingestion import load_csv, extract_table
from app.services.cleaner import clean_dataframe
from app.services.normalizer import normalize_columns
from app.services.validator import validate_dataframe
from app.services.value_normalizer import normalize_values
from app.services.course_normalizer import normalize_courses
from app.services.date_parser import normalize_date_column
from app.services.financial_normalizer import normalize_financial_columns
from app.services.company_normalizer import normalize_companies
from app.services.canonical_transformer import prepare_canonical_records
from app.services.turso_importer import import_canonical_data


FILE = "data/raw/FINAL INTERNSHIP DATA 2022-2023.xlsx - STUDENT DETAILS.csv"

ACADEMIC_YEAR = "2022-23"
ACADEMIC_YEAR_ID = 3
DATASET_ID = 13
DATASET_TYPE = "internship"


def main():

    print("=" * 70)
    print("2022-23 INTERNSHIP → TURSO IMPORT")
    print("=" * 70)

    # --------------------------------------------------
    # 1. LOAD
    # --------------------------------------------------

    print("\n[1/8] Loading source...")

    raw_df = load_csv(FILE)

    print(f"Raw rows: {len(raw_df)}")

    # --------------------------------------------------
    # 2. EXTRACT TABLE
    # --------------------------------------------------

    print("\n[2/8] Detecting table...")

    df, header_row = extract_table(raw_df)

    print(f"Header row: {header_row}")

    # --------------------------------------------------
    # 3. CLEAN
    # --------------------------------------------------

    print("\n[3/8] Cleaning...")

    df = clean_dataframe(df)

    # --------------------------------------------------
    # 4. NORMALIZE
    # --------------------------------------------------

    print("\n[4/8] Normalizing...")

    df = normalize_columns(df)
    df = normalize_values(df)
    df = normalize_courses(df)
    df = normalize_financial_columns(df)
    df = normalize_companies(df)

    df = normalize_date_column(
        df,
        "date_of_selection",
        ACADEMIC_YEAR
    )

    df = normalize_date_column(
        df,
        "date_of_circulation_of_drive",
        ACADEMIC_YEAR
    )

    print(f"Cleaned rows: {len(df)}")
    print(
        f"Normalized courses: "
        f"{df['course'].dropna().nunique()}"
    )
    print(
        f"Normalized companies: "
        f"{df['company_name'].dropna().nunique()}"
    )

    # --------------------------------------------------
    # 5. VALIDATE
    # --------------------------------------------------

    print("\n[5/8] Validating...")

    report = validate_dataframe(
        df,
        dataset_type=DATASET_TYPE
    )

    # Safely inspect validation result
    errors = getattr(report, "errors", [])

    if errors:
        print("\nVALIDATION FAILED")

        for error in errors:
            print(f"ERROR: {error}")

        raise ValueError(
            "Dataset validation failed. "
            "Turso import aborted."
        )

    print("Validation: PASSED")

    # --------------------------------------------------
    # 6. CANONICAL TRANSFORMATION
    # --------------------------------------------------

    print("\n[6/8] Creating canonical records...")

    canonical = prepare_canonical_records(
        df,
        academic_year_id=ACADEMIC_YEAR_ID,
        dataset_id=DATASET_ID,
        dataset_type=DATASET_TYPE
    )

    students = canonical.get("students", [])
    companies = canonical.get("companies", [])
    courses = canonical.get("courses", [])
    opportunities = canonical.get("opportunities", [])

    print(f"Students: {len(students)}")
    print(f"Companies: {len(companies)}")
    print(f"Courses: {len(courses)}")
    print(f"Opportunities: {len(opportunities)}")

    # --------------------------------------------------
    # 7. EVIDENCE SUMMARY
    # --------------------------------------------------

    print("\n[7/8] Evidence summary...")

    evidence_counts = {}

    for opportunity in opportunities:

        level = opportunity.get(
            "evidence_level",
            "UNKNOWN"
        )

        evidence_counts[level] = (
            evidence_counts.get(level, 0) + 1
        )

    for level in sorted(evidence_counts):
        print(
            f"{level}: "
            f"{evidence_counts[level]}"
        )

    # --------------------------------------------------
    # 8. TURSO IMPORT
    # --------------------------------------------------

    print("\n[8/8] Importing into Turso...")

    result = import_canonical_data(
        canonical_data=canonical,
        academic_year_id=ACADEMIC_YEAR_ID,
        dataset_id=DATASET_ID,
    )

    print("\n" + "=" * 70)
    print("IMPORT SUCCESSFUL")
    print("=" * 70)

    print(f"Students:      {result['students']}")
    print(f"Companies:     {result['companies']}")
    print(f"Courses:       {result['courses']}")
    print(f"Opportunities: {result['opportunities']}")


if __name__ == "__main__":
    main()