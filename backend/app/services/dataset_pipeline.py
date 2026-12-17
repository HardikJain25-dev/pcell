from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from app.services.date_parser import normalize_date_column
from app.services.ingestion import (load_dataset,extract_table)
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

from app.services.canonical_transformer import (
    prepare_canonical_records,
)

from app.services.dataset_importer import (
    preview_canonical_data,
)


# =========================================================
# PIPELINE RESULT
# =========================================================

@dataclass
class DatasetPipelineResult:

    academic_year_id: int

    dataset_id: int

    source_filename: str

    raw_rows: int

    raw_columns: int

    header_row: int

    table_rows: int

    table_columns: int

    cleaned_rows: int

    validation: Any

    domain_duplicates: Any

    duplicate_classifications: Any

    student_analysis: Any

    canonical_counts: dict[str, int]

    errors: list[str]

    warnings: list[str]

    canonical_data: dict[str, Any]

    preview: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:

        return asdict(self)


# =========================================================
# MAIN PIPELINE
# =========================================================

def run_dataset_pipeline(
    file_path: str | Path,
    academic_year_id: int,
    dataset_id: int,
    academic_year_label: str ,
    dataset_type: str,
) -> DatasetPipelineResult:
    """
    Run the complete dataset processing pipeline.

    IMPORTANT:
    This function DOES NOT write anything to Turso.

    It only:

    1. Loads the dataset
    2. Detects the header
    3. Cleans the dataframe
    4. Maps columns
    5. Normalizes values
    6. Validates data
    7. Performs duplicate analysis
    8. Creates canonical records
    9. Generates an import preview

    Database import/publishing is handled separately.
    """

    file_path = Path(file_path)

    if not file_path.exists():

        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    # =====================================================
    # 1. LOAD
    # =====================================================

    raw_df = load_dataset(file_path)

    raw_rows = len(raw_df)

    raw_columns = len(
        raw_df.columns
    )

    # =====================================================
    # 2. DETECT HEADER / EXTRACT TABLE
    # =====================================================

    df, header_row = extract_table(
        raw_df
    )

    table_rows = len(df)

    table_columns = len(
        df.columns
    )

    # =====================================================
    # 3. CLEAN
    # =====================================================

    df = clean_dataframe(
        df
    )

    cleaned_rows = len(df)

    # =====================================================
    # 4. MAP COLUMNS
    # =====================================================

    df.columns = map_columns(
        df.columns
    )

    # =====================================================
    # 5. NORMALIZE COLUMN STRUCTURE
    # =====================================================

    df = normalize_columns(
        df
    )

    # =====================================================
    # 6. NORMALIZE VALUES
    # =====================================================

    df = normalize_values(
        df
    )

    df = normalize_courses(
        df
    )

    df = normalize_companies(
        df
    )

    df = normalize_financial_columns(
        df
    )

    # =====================================================
    # 7. NORMALIZE DATES
    # =====================================================

    if "date_of_selection" in df.columns:
        df = normalize_date_column(
        df,
        "date_of_selection",
        academic_year_label,
    )

    # =====================================================
    # 8. VALIDATION
    # =====================================================

    validation = validate_dataframe(
        df,
        dataset_type=dataset_type,
    )

    # =====================================================
    # 9. DUPLICATE ANALYSIS
    # =====================================================

    domain_duplicates = (
        find_domain_duplicates(df)
    )

    duplicate_classifications = (
        classify_domain_duplicates(df)
    )

    student_analysis = (
        analyze_student_records(df)
    )

    # =====================================================
    # 10. CANONICAL TRANSFORMATION
    # =====================================================

    canonical_data = (
        prepare_canonical_records(
            df,
            academic_year_id=academic_year_id,
            dataset_id=dataset_id,
            dataset_type=dataset_type,
        )
    )

    # =====================================================
    # 11. IMPORT PREVIEW
    # =====================================================

    preview = preview_canonical_data(
        canonical_data
    )

    # =====================================================
    # 12. COLLECT ERRORS / WARNINGS
    # =====================================================

    errors = list(
        preview.errors
    )

    warnings = list(
        preview.warnings
    )

    # Validation errors
    if isinstance(
        validation,
        dict,
    ):

        validation_errors = (
            validation.get("errors", [])
        )

        validation_warnings = (
            validation.get("warnings", [])
        )

        if isinstance(
            validation_errors,
            list,
        ):

            errors.extend(
                str(error)
                for error in validation_errors
            )

        if isinstance(
            validation_warnings,
            list,
        ):

            warnings.extend(
                str(warning)
                for warning in validation_warnings
            )

    # Remove duplicate messages
    errors = list(
        dict.fromkeys(errors)
    )

    warnings = list(
        dict.fromkeys(warnings)
    )

    # =====================================================
    # 13. CANONICAL COUNTS
    # =====================================================

    canonical_counts = {}

    for key in [
        "students",
        "companies",
        "courses",
        "opportunities",
    ]:

        records = canonical_data.get(
            key,
            [],
        )

        canonical_counts[key] = len(
            records
        )

    # =====================================================
    # RETURN
    # =====================================================

    return DatasetPipelineResult(

        academic_year_id=academic_year_id,

        dataset_id=dataset_id,

        source_filename=file_path.name,

        raw_rows=raw_rows,

        raw_columns=raw_columns,

        header_row=header_row,

        table_rows=table_rows,

        table_columns=table_columns,

        cleaned_rows=cleaned_rows,

        validation=validation,

        domain_duplicates=domain_duplicates,

        duplicate_classifications=(
            duplicate_classifications
        ),

        student_analysis=student_analysis,

        canonical_counts=canonical_counts,

        errors=errors,

        warnings=warnings,

        canonical_data=canonical_data,

        preview={
            "students": preview.students,
            "companies": preview.companies,
            "courses": preview.courses,
            "opportunities": preview.opportunities,
            "errors": preview.errors,
            "warnings": preview.warnings,
        },
    )