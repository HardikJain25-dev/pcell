from pathlib import Path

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

from app.services.validator import validate_dataframe

from app.services.duplicate_analyzer import (
    find_domain_duplicates,
    classify_domain_duplicates,
    analyze_student_records,
)

from app.services.canonical_transformer import (
    prepare_canonical_records,
)

from app.services.dataset_importer import (
    preview_canonical_data,
)

from app.services.turso_importer import (
    import_canonical_data,
)

BASE_DIR = Path(__file__).resolve().parents[1]

CSV_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "25-26_student_detail.csv"
)

ACADEMIC_YEAR_ID = 1


def build_canonical_data():

    print("=" * 70)
    print("BUILDING 2025-26 CANONICAL DATA")
    print("=" * 70)

    # ---------------------------------------------------------
    # 1. LOAD
    # ---------------------------------------------------------

    print("\n[1/9] Loading CSV...")

    raw_df = load_csv(CSV_PATH)

    print(f"Raw rows: {len(raw_df)}")
    print(f"Raw columns: {len(raw_df.columns)}")

    df, header_row = extract_table(raw_df)

    print(f"Detected header row: {header_row}")
    print(f"Table rows: {len(df)}")
    print(f"Table columns: {len(df.columns)}")

    # ---------------------------------------------------------
    # 2. CLEAN
    # ---------------------------------------------------------

    print("\n[2/9] Cleaning...")

    df = clean_dataframe(df)

    print(f"Rows after cleaning: {len(df)}")

    # ---------------------------------------------------------
    # 3. MAP COLUMNS
    # ---------------------------------------------------------

    print("\n[3/9] Mapping columns...")

    df.columns = map_columns(df.columns)

    # ---------------------------------------------------------
    # 4. NORMALIZE COLUMN STRUCTURE
    # ---------------------------------------------------------

    print("\n[4/9] Normalizing columns...")

    df = normalize_columns(df)

    # ---------------------------------------------------------
    # 5. NORMALIZE VALUES
    # ---------------------------------------------------------

    print("\n[5/9] Normalizing values...")

    df = normalize_values(df)
    df = normalize_courses(df)
    df = normalize_companies(df)
    df = normalize_financial_columns(df)

    # EXACT SAME DATE NORMALIZATION AS DRY RUN

    if "date_of_selection" in df.columns:
        df = normalize_date_column(
            df,
            "date_of_selection",
            "2025-26",
        )

    print(f"Normalized rows: {len(df)}")

    # ---------------------------------------------------------
    # 6. VALIDATION
    # ---------------------------------------------------------

    print("\n[6/9] Validating...")

    validation = validate_dataframe(df)

    if isinstance(validation, dict):
        errors = validation.get("errors", [])
    else:
        errors = []

    print(f"Validation errors: {len(errors)}")

    if errors:
        for error in errors:
            print("ERROR:", error)

        raise ValueError(
            "Validation failed. Import aborted."
        )

    # ---------------------------------------------------------
    # 7. DUPLICATE ANALYSIS
    # ---------------------------------------------------------

    print("\n[7/9] Running duplicate analysis...")

    domain_duplicates = find_domain_duplicates(df)

    print(
        f"Potential domain duplicates: "
        f"{len(domain_duplicates)}"
    )

    classifications = classify_domain_duplicates(df)

    print(
        f"Duplicate classifications: "
        f"{len(classifications)}"
    )

    student_analysis = analyze_student_records(df)

    print(
        f"Students with multiple records: "
        f"{len(student_analysis)}"
    )

    # ---------------------------------------------------------
    # 8. CANONICAL TRANSFORMATION
    # ---------------------------------------------------------

    print("\n[8/9] Creating canonical records...")

    # Temporary dataset ID.
    # It will be replaced with the real Turso dataset ID
    # before the actual opportunity insert.

    TEMP_DATASET_ID = -1

    canonical_data = prepare_canonical_records(
        df,
        academic_year_id=ACADEMIC_YEAR_ID,
        dataset_id=TEMP_DATASET_ID,
    )

    preview = preview_canonical_data(
        canonical_data
    )

    print("\nCanonical records:")
    print("Students:", preview.students)
    print("Companies:", preview.companies)
    print("Courses:", preview.courses)
    print("Opportunities:", preview.opportunities)

    print("Errors:", len(preview.errors))
    print("Warnings:", len(preview.warnings))

    if preview.errors:
        for error in preview.errors:
            print("ERROR:", error)

        raise ValueError(
            "Canonical validation failed. "
            "Import aborted."
        )

    return canonical_data


def create_dataset():

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO datasets (
                academic_year_id,
                dataset_type,
                version,
                source_filename,
                row_count,
                status,
                uploaded_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ACADEMIC_YEAR_ID,
                "placement",
                1,
                CSV_PATH.name,
                0,
                "processing",
                "admin",
            ),
        )

        dataset_id = cursor.lastrowid

        connection.commit()

        return dataset_id

    finally:
        connection.close()


def update_dataset(
    dataset_id: int,
    row_count: int,
    status: str,
):

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE datasets
            SET
                row_count = ?,
                status = ?
            WHERE id = ?
            """,
            (
                row_count,
                status,
                dataset_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()


def main():

    print("\n")
    print("=" * 70)
    print("2025-26 PLACEMENT DATA — PRODUCTION IMPORT")
    print("=" * 70)

    # ---------------------------------------------------------
    # BUILD FIRST
    # ---------------------------------------------------------

    canonical_data = build_canonical_data()

    opportunity_count = len(
        canonical_data["opportunities"]
    )

    # ---------------------------------------------------------
    # CREATE DATASET
    # ---------------------------------------------------------

    print("\n[9/9] Creating dataset record...")

    dataset_id = create_dataset()

    print(
        f"Dataset created successfully: {dataset_id}"
    )

    # ---------------------------------------------------------
    # FIX DATASET ID
    # ---------------------------------------------------------

    for opportunity in canonical_data["opportunities"]:
        opportunity["dataset_id"] = dataset_id

    # ---------------------------------------------------------
    # IMPORT
    # ---------------------------------------------------------

    print("\nImporting canonical data into Turso...")

    try:

        result = import_canonical_data(
            canonical_data=canonical_data,
            academic_year_id=ACADEMIC_YEAR_ID,
            dataset_id=dataset_id,
        )

    except Exception as error:

        print("\n❌ IMPORT FAILED")
        print(error)

        # Dataset was created separately,
        # so mark it as failed.

        update_dataset(
            dataset_id,
            opportunity_count,
            "failed",
        )

        raise

    # ---------------------------------------------------------
    # UPDATE DATASET
    # ---------------------------------------------------------

    update_dataset(
        dataset_id,
        opportunity_count,
        "validated",
    )

    # ---------------------------------------------------------
    # RESULT
    # ---------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("✅ IMPORT SUCCESSFUL")
    print("=" * 70)

    print("Dataset ID:", dataset_id)
    print("Students:", result["students"])
    print("Companies:", result["companies"])
    print("Courses:", result["courses"])
    print("Opportunities:", result["opportunities"])

    print("\nDataset status: validated")


if __name__ == "__main__":
    main()