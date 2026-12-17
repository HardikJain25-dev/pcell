from pathlib import Path

from app.services.date_parser import normalize_date_column
from app.services.ingestion import load_csv, extract_table
from app.services.cleaner import clean_dataframe
from app.services.column_mapper import map_columns
from app.services.normalizer import normalize_columns
from app.services.value_normalizer import normalize_values
from app.services.course_normalizer import normalize_courses
from app.services.company_normalizer import normalize_companies
from app.services.financial_normalizer import normalize_financial_columns
from app.services.validator import validate_dataframe
from app.services.duplicate_analyzer import (
    find_domain_duplicates,
    classify_domain_duplicates,
    analyze_student_records,
)
from app.services.canonical_transformer import prepare_canonical_records
from app.services.dataset_importer import preview_canonical_data


BASE_DIR = Path(__file__).resolve().parents[1]

FILE_PATH = BASE_DIR / "data" / "raw" / "25-26_student_detail.csv"

ACADEMIC_YEAR_ID = 1

# This is only a DRY RUN.
# No database records will be created by this script.
DATASET_ID = 999999


def main():

    print("=" * 70)
    print("2025-26 PLACEMENT DATA — DRY RUN")
    print("=" * 70)

    print(f"\nFile: {FILE_PATH}")

    # ---------------------------------------------------------
    # 1. LOAD
    # ---------------------------------------------------------

    print("\n[1/10] Loading CSV...")

    raw_df = load_csv(FILE_PATH)

    print(f"Raw rows: {len(raw_df)}")
    print(f"Raw columns: {len(raw_df.columns)}")

    df, header_row = extract_table(raw_df)

    print(f"Detected header row: {header_row}")
    print(f"Table rows: {len(df)}")
    print(f"Table columns: {len(df.columns)}")

    # ---------------------------------------------------------
    # 2. CLEAN
    # ---------------------------------------------------------

    print("\n[2/10] Cleaning dataframe...")

    df = clean_dataframe(df)

    print(f"Rows after cleaning: {len(df)}")
    print(f"Columns after cleaning: {len(df.columns)}")

    # ---------------------------------------------------------
    # 3. MAP COLUMNS
    # ---------------------------------------------------------

    print("\n[3/10] Mapping columns...")

    df.columns = map_columns(df.columns)

    print("Columns:")
    for column in df.columns:
        print(f"  - {column}")

    # ---------------------------------------------------------
    # 4. NORMALIZE COLUMN STRUCTURE
    # ---------------------------------------------------------

    print("\n[4/10] Normalizing columns...")

    df = normalize_columns(df)

    # ---------------------------------------------------------
    # 5. NORMALIZE VALUES
    # ---------------------------------------------------------

    print("\n[5/10] Normalizing values...")

    df = normalize_values(df)
    df = normalize_courses(df)
    df = normalize_companies(df)
    df = normalize_financial_columns(df)

    print("\nDEBUG — ROW COUNTS AFTER NORMALIZATION")
    print("Rows:", len(df))

    print("\nDEBUG — COMPLETELY EMPTY ROWS:")
    empty_mask = df.isna().all(axis=1)

    print(
        df.loc[
        empty_mask
    ].to_string(index=True)
    )

    print(
    "\nNumber of completely empty rows:",
    empty_mask.sum()
    )

    # Normalize selection date
    if "date_of_selection" in df.columns:
        df = normalize_date_column(
        df,
        "date_of_selection",
        "2025-26",
    )

    # ---------------------------------------------------------
    # 6. VALIDATION
    # ---------------------------------------------------------

    print("\n[6/10] Running validation...")

    validation = validate_dataframe(df)

    print("\nValidation summary:")

    if isinstance(validation, dict):
        for key, value in validation.items():
            print(f"  {key}: {value}")
    else:
        print(validation)

    # ---------------------------------------------------------
    # 7. DUPLICATE ANALYSIS
    # ---------------------------------------------------------

    print("\n[7/10] Running duplicate analysis...")

    domain_duplicates = find_domain_duplicates(df)

    print(f"Potential domain duplicates: {len(domain_duplicates)}")

    classifications = classify_domain_duplicates(df)

    print("\nDuplicate classification:")
    print(classifications)

    student_analysis = analyze_student_records(df)

    print("\nStudent record analysis:")
    print(student_analysis)

    # ---------------------------------------------------------
    # 8. CANONICAL TRANSFORMATION
    # ---------------------------------------------------------

    print("\n[8/10] Creating canonical records...")


    print("\nDEBUG — RECORDS WITH MISSING IP TYPE")

    missing_ip = df[
    df["ip_type"].isna()
     ]

    print(
    missing_ip[
        [
            "s_no",
            "roll_no",
            "name",
            "company_name",
            "course",
            "profile",
            "stipend_package",
            "ip_type",
        ]
    ].to_string(index=False)
     )

    print(
    "\nMissing ip_type count:",
    len(missing_ip)
     )

    canonical = prepare_canonical_records(
        df,
        academic_year_id=ACADEMIC_YEAR_ID,
        dataset_id=DATASET_ID,
    )

    print("\nCanonical record counts:")

    for key in [
        "students",
        "companies",
        "courses",
        "opportunities",
    ]:
        records = canonical.get(key, [])
        print(f"  {key}: {len(records)}")

    # ---------------------------------------------------------
    # 9. DRY-RUN IMPORT PREVIEW
    # ---------------------------------------------------------

    print("\n[9/10] Running database import preview...")

    preview = preview_canonical_data(canonical)

    print("\n" + "=" * 70)
    print("IMPORT PREVIEW")
    print("=" * 70)

    print(f"Students:       {preview.students}")
    print(f"Companies:      {preview.companies}")
    print(f"Courses:        {preview.courses}")
    print(f"Opportunities:  {preview.opportunities}")

    print(f"\nErrors:         {len(preview.errors)}")
    print(f"Warnings:       {len(preview.warnings)}")

    if preview.errors:
        print("\nERRORS:")
        for error in preview.errors:
            print(f"  ❌ {error}")

    if preview.warnings:
        print("\nWARNINGS:")
        for warning in preview.warnings:
            print(f"  ⚠️  {warning}")

    # ---------------------------------------------------------
    # 10. FINAL STATUS
    # ---------------------------------------------------------

    print("\n" + "=" * 70)

    if preview.errors:
        print("❌ DRY RUN FAILED")
        print("No database writes were performed.")

    else:
        print("✅ DRY RUN PASSED")
        print("No database writes were performed.")

    print("=" * 70)


if __name__ == "__main__":
    main()