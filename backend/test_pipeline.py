from app.services.ingestion import load_csv, extract_table
from app.services.cleaner import clean_dataframe
from app.services.normalizer import normalize_columns
from app.services.validator import validate_dataframe
from app.services.value_normalizer import normalize_values
from app.services.profiler import profile_dataframe
from app.services.course_normalizer import normalize_courses
from app.services.financial_parser import parse_financial_value
from app.services.date_parser import normalize_date_column
# from app.services.duplicate_analyzer import analyze_student_duplicates
from app.services.canonical_transformer import (

    prepare_canonical_records,

)
from app.services.duplicate_analyzer import (
    analyze_student_records,
    find_domain_duplicates,
    classify_domain_duplicates,
)

from app.services.financial_normalizer import (
    normalize_financial_columns
)

from app.services.company_normalizer import (
    normalize_companies
)

from app.services.privacy import (
    remove_sensitive_columns,
    get_sensitive_columns,
)

FILE = "data/raw/FINAL INTERNSHIP DATA 2022-2023.xlsx - STUDENT DETAILS.csv"

dataset_type = "internship"

print("=" * 80)
print("PLACEMENT DATA PROCESSING PIPELINE")
print("=" * 80)


# --------------------------------------------------
# 1. LOAD RAW FILE
# --------------------------------------------------

raw_df = load_csv(FILE)

print("\nRAW DATA")
print(raw_df.head(10).to_string())


# --------------------------------------------------
# 2. DETECT + EXTRACT HEADER
# --------------------------------------------------

df, header_row = extract_table(raw_df)

print("\n" + "=" * 80)
print("HEADER DETECTION")
print("=" * 80)

print(f"Detected header row: {header_row}")

print("\nDetected columns:")
for column in df.columns:
    print(f" - {column}")


# --------------------------------------------------
# 3. CLEAN
# --------------------------------------------------

df = clean_dataframe(df)

print("\n" + "=" * 80)
print("CLEANED DATA")
print("=" * 80)

print(df.head(10).to_string())


# --------------------------------------------------
# 4. NORMALIZE COLUMN NAMES
# --------------------------------------------------

df = normalize_columns(df)
df = normalize_values(df)
df = normalize_courses(df)
df = normalize_financial_columns(df)
df = normalize_companies(df)

# --------------------------------------------------
# 4B. NORMALIZE DATES
# --------------------------------------------------

ACADEMIC_YEAR = "2022-23"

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

print("\n" + "=" * 80)
print("NORMALIZED COLUMNS")
print("=" * 80)

print(df.columns.tolist())


profile = profile_dataframe(df)

print("\n" + "=" * 80)
print("DATASET PROFILE")
print("=" * 80)

print(f"Rows: {profile['rows']}")
print(f"Columns: {profile['columns']}")

for column, details in profile["column_details"].items():

    print(f"\n[{column}]")

    print(f"  Non-null: {details['non_null']}")
    print(f"  Missing: {details['missing']}")
    print(f"  Unique: {details['unique']}")

    print("  Samples:")

    for value in details["sample_values"]:
        print(f"    - {value}")



print("\n" + "=" * 80)
print("DATE NORMALIZATION")
print("=" * 80)

date_columns = [
    "date_of_selection",
    "date_of_selection_normalized",
    "date_of_circulation_of_drive",
    "date_of_circulation_of_drive_normalized",
]

available_date_columns = [
    column
    for column in date_columns
    if column in df.columns
]

print(
    df[available_date_columns]
    .drop_duplicates()
    .to_string(index=False)
)

# --------------------------------------------------
# ALL NORMALIZED COURSES
# --------------------------------------------------

print("\n" + "=" * 80)
print("ALL NORMALIZED COURSES")
print("=" * 80)

courses = sorted(
    df["course"]
    .dropna()
    .unique()
)

for course in courses:
    print(course)



# --------------------------------------------------
# 4C. DUPLICATE STUDENT ANALYSIS
# --------------------------------------------------

# duplicate_records, duplicate_students = (
#     analyze_student_duplicates(df)
# )

# print("\n" + "=" * 80)
# print("STUDENT MULTIPLE-RECORD ANALYSIS")
# print("=" * 80)

# print(
#     f"Students with multiple records: "
#     f"{len(duplicate_students)}"
# )

# print(
#     f"Total records belonging to these students: "
#     f"{len(duplicate_records)}"
# )

# print("\nDetailed records:")

# print(
#     duplicate_records.to_string(index=False)
# )




# --------------------------------------------------
# 5. VALIDATION
# --------------------------------------------------

report = validate_dataframe(df,dataset_type=dataset_type)

print("\n" + "=" * 80)
print("VALIDATION REPORT")
print("=" * 80)

print(f"Rows: {report['rows_count']}")
print(f"Columns: {report['columns_count']}")
print(f"Exact duplicate rows: {report['duplicate_rows']}")


print("\nERRORS")
print("-" * 80)

if report["errors"]:
    for error in report["errors"]:
        print(f"ERROR: {error}")
else:
    print("No errors found.")


print("\nWARNINGS")
print("-" * 80)

if report["warnings"]:
    for warning in report["warnings"]:
        print(f"WARNING: {warning}")
else:
    print("No warnings found.")


print("\nINFO")
print("-" * 80)

for message in report["info"]:
    print(f"INFO: {message}")


# --------------------------------------------------
# FINANCIAL VALUES BY OPPORTUNITY TYPE
# --------------------------------------------------


print("\n" + "=" * 80)
print("FINANCIAL VALUES")
print("=" * 80)

if "ip_type" in df.columns:

    print(
        df.groupby(
            ["ip_type", "stipend_package"]
        )
        .size()
        .reset_index(name="records")
        .to_string(index=False)
    )

else:

    print(
        f"Dataset type: {dataset_type}"
    )

    if "stipend_package" in df.columns:

        print(
            df.groupby(
                ["stipend_package"]
            )
            .size()
            .reset_index(name="records")
            .to_string(index=False)
        )

    else:

        print(
            "No financial value column available."
        )



# --------------------------------------------------
# MULTIPLE OPPORTUNITY ANALYSIS
# --------------------------------------------------

print("\n" + "=" * 80)
print("MULTIPLE OPPORTUNITY ANALYSIS")
print("=" * 80)

duplicate_students = analyze_student_records(df)

if duplicate_students.empty:

    if "roll_no" not in df.columns:
        print(
            "Roll number is not available in this dataset."
        )
        print(
            "Multiple-opportunity analysis by roll number "
            "is therefore unavailable."
        )
    else:
        print(
            "No students with multiple records identified."
        )

else:

    print(
        f"Students with multiple records: "
        f"{len(duplicate_students)}"
    )

    print(
        f"Total records belonging to these students: "
        f"{int(duplicate_students['record_count'].sum())}"
    )

    print("\nStudent record counts:")

    print(
        duplicate_students
        .to_string(index=False)
    )

# --------------------------------------------------
# 7. DOMAIN DUPLICATE ANALYSIS
# --------------------------------------------------

print("\n" + "=" * 80)
print("DOMAIN DUPLICATE ANALYSIS")
print("=" * 80)

domain_duplicates = find_domain_duplicates(df)

print(
    f"Potential domain duplicate records: "
    f"{len(domain_duplicates)}"
)


if len(domain_duplicates) > 0:

    columns = [
        "roll_no",
        "name",
        "company_name",
        "ip_type",
        "stipend_package",
        "date_of_selection",
    ]

    available_columns = [
        column
        for column in columns
        if column in domain_duplicates.columns
    ]

    print(
        domain_duplicates[
            available_columns
        ].to_string(index=False)
    )


classification_report = (
    classify_domain_duplicates(df)
)

print("\nClassification:")

if classification_report.empty:

    print("No domain duplicates found.")

else:

    print(
        classification_report[
            [
                "classification",
                "records",
            ]
        ]
        .groupby("classification")
        .agg(
            groups=("records", "count"),
            records=("records", "sum"),
        )
        .to_string()
    )

# --------------------------------------------------
# 8. COMPANY NORMALIZATION
# --------------------------------------------------

print("\n" + "=" * 80)
print("COMPANY NORMALIZATION")
print("=" * 80)

company_summary = (
    df[
        [
            "company_name",
            "company_match_key"
        ]
    ]
    .drop_duplicates()
    .sort_values("company_match_key")
)

print(
    company_summary.to_string(
        index=False
    )
)

# --------------------------------------------------
# 9. FINANCIAL NORMALIZATION
# --------------------------------------------------


print("\n" + "=" * 80)
print("FINANCIAL NORMALIZATION")
print("=" * 80)

financial_summary = (
    df[
        [
            "stipend_package",
            "financial_min",
            "financial_max",
            "financial_currency",
            "financial_period"
        ]
    ]
    .drop_duplicates()
    .sort_values("financial_min")
)

print(
    financial_summary.to_string(
        index=False
    )
)



print("\n")

print("=" * 80)

print("CANONICAL TRANSFORMATION")

print("=" * 80)

canonical = prepare_canonical_records(

    df,

    academic_year_id=3,

    dataset_id=12,

    dataset_type="internship",

)

print("Students:", len(canonical["students"]))

print("Companies:", len(canonical["companies"]))

print("Courses:", len(canonical["courses"]))

print("Opportunities:", len(canonical["opportunities"]))

print("\nOPPORTUNITY EVIDENCE LEVELS")

print("=" * 80)

from collections import Counter

evidence_counts = Counter(

    opportunity.get("evidence_level")

    for opportunity in canonical["opportunities"]

)

for evidence, count in evidence_counts.items():

    print(f"{evidence}: {count}")