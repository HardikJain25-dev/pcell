import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection
from app.services.ingestion import load_csv, extract_table
from app.services.cleaner import clean_dataframe
from app.services.column_mapper import map_columns
from app.services.normalizer import normalize_columns
from app.services.value_normalizer import normalize_values
from app.services.course_normalizer import normalize_courses
from app.services.company_normalizer import normalize_companies
from app.services.financial_normalizer import normalize_financial_columns
from app.services.date_parser import normalize_date_column
from app.services.canonical_transformer import prepare_canonical_records
from app.services.turso_importer import import_canonical_data


CSV_PATH = Path("data/raw/25-26_student_detail.csv")
DATASET_ID = 2
ACADEMIC_YEAR_ID = 1


def build_canonical_data():

    raw_df = load_csv(CSV_PATH)

    df, header_row = extract_table(raw_df)

    df = clean_dataframe(df)

    df.columns = map_columns(df.columns)

    df = normalize_columns(df)

    df = normalize_values(df)

    df = normalize_courses(df)

    df = normalize_companies(df)

    df = normalize_financial_columns(df)

    if "date_of_selection" in df.columns:
        df = normalize_date_column(
            df,
            "date_of_selection",
            "2025-26",
        )

    canonical_data = prepare_canonical_records(
        df,
        academic_year_id=ACADEMIC_YEAR_ID,
        dataset_id=DATASET_ID,
    )

    return canonical_data


def cleanup_dataset():

    connection = get_connection()

    try:
        print("Cleaning existing dataset 2...")

        # Delete opportunities belonging to this dataset
        connection.execute(
            """
            DELETE FROM opportunities
            WHERE dataset_id = ?
            """,
            (DATASET_ID,),
        )

        # Remove companies that are no longer referenced
        connection.execute(
            """
            DELETE FROM companies
            WHERE id NOT IN (
                SELECT DISTINCT company_id
                FROM opportunities
                WHERE company_id IS NOT NULL
            )
            """
        )

        # Remove courses that are no longer referenced
        connection.execute(
            """
            DELETE FROM courses
            WHERE id NOT IN (
                SELECT DISTINCT course_id
                FROM opportunities
                WHERE course_id IS NOT NULL
            )
            """
        )

        # Remove students that are no longer referenced
        connection.execute(
            """
            DELETE FROM students
            WHERE id NOT IN (
                SELECT DISTINCT student_id
                FROM opportunities
                WHERE student_id IS NOT NULL
            )
            """
        )

        connection.execute(
            """
            UPDATE datasets
            SET row_count = 0,
                status = 'processing',
                published_at = NULL
            WHERE id = ?
            """,
            (DATASET_ID,),
        )

        connection.commit()

        print("Existing dataset cleaned.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def main():

    print("=" * 70)
    print("REIMPORTING 2025-26 DATASET")
    print("=" * 70)

    canonical_data = build_canonical_data()

    print()
    print("CANONICAL DATA")
    print("-" * 70)
    print(f"Students:      {len(canonical_data['students'])}")
    print(f"Companies:     {len(canonical_data['companies'])}")
    print(f"Courses:       {len(canonical_data['courses'])}")
    print(f"Opportunities: {len(canonical_data['opportunities'])}")

    if len(canonical_data["companies"]) != 16:
        raise ValueError(
            f"Expected 16 companies, "
            f"found {len(canonical_data['companies'])}"
        )

    if len(canonical_data["opportunities"]) != 201:
        raise ValueError(
            f"Expected 201 opportunities, "
            f"found {len(canonical_data['opportunities'])}"
        )

    cleanup_dataset()

    print()
    print("IMPORTING CORRECTED DATA...")
    print("-" * 70)

    result = import_canonical_data(
        canonical_data,
        academic_year_id=ACADEMIC_YEAR_ID,
        dataset_id=DATASET_ID,
    )

    connection = get_connection()

    try:
        connection.execute(
            """
            UPDATE datasets
            SET row_count = ?,
                status = 'validated'
            WHERE id = ?
            """,
            (result["opportunities"], DATASET_ID),
        )

        connection.commit()

    finally:
        connection.close()

    print()
    print("IMPORT COMPLETE")
    print("-" * 70)
    print(f"Students:      {result['students']}")
    print(f"Companies:     {result['companies']}")
    print(f"Courses:       {result['courses']}")
    print(f"Opportunities: {result['opportunities']}")

    print()
    print("✅ REIMPORT SUCCESSFUL")


if __name__ == "__main__":
    main()