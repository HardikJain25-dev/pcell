from pathlib import Path

from app.services.dataset_pipeline import (
    run_dataset_pipeline,
)


BASE_DIR = Path(
    __file__
).resolve().parents[1]


FILE_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "25-26_student_detail.csv"
)


def main():

    print("=" * 70)
    print("TESTING REUSABLE DATASET PIPELINE")
    print("=" * 70)

    result = run_dataset_pipeline(
        file_path=FILE_PATH,
        academic_year_id=1,
        dataset_id=999999,
        academic_year_label="2025-26",
        dataset_type="placement",
    )

    print("\nPIPELINE RESULT")

    print(
        f"Source: {result.source_filename}"
    )

    print(
        f"Raw rows: {result.raw_rows}"
    )

    print(
        f"Header row: {result.header_row}"
    )

    print(
        f"Cleaned rows: {result.cleaned_rows}"
    )

    print("\nCANONICAL COUNTS")

    for key, value in (
        result.canonical_counts.items()
    ):

        print(
            f"{key}: {value}"
        )

    print("\nERRORS")

    for error in result.errors:

        print(
            f"❌ {error}"
        )

    print("\nWARNINGS")

    for warning in result.warnings:

        print(
            f"⚠️ {warning}"
        )

    print("\n" + "=" * 70)

    if result.errors:

        print(
            "❌ PIPELINE FAILED"
        )

    else:

        print(
            "✅ PIPELINE PASSED"
        )

    print("=" * 70)


if __name__ == "__main__":
    main()