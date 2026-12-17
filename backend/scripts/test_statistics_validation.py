import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.turso import get_connection


ACADEMIC_YEAR_ID = 1
DATASET_ID = 2


def run_validation():
    connection = get_connection()
    errors = []
    warnings = []

    try:
        # ---------------------------------------------------------
        # 1. Total opportunities
        # ---------------------------------------------------------
        total = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if total != 201:
            errors.append(f"Expected 201 opportunities, found {total}")

        # ---------------------------------------------------------
        # 2. Placement + Internship
        # ---------------------------------------------------------
        rows = connection.execute(
            """
            SELECT opportunity_type, COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
            GROUP BY opportunity_type
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchall()

        opportunity_types = dict(rows)

        placements = opportunity_types.get("Placement", 0)
        internships = opportunity_types.get("Internship", 0)

        if placements != 74:
            errors.append(f"Expected 74 placements, found {placements}")

        if internships != 127:
            errors.append(f"Expected 127 internships, found {internships}")

        if placements + internships != total:
            errors.append(
                f"Placement + internship total mismatch: "
                f"{placements} + {internships} != {total}"
            )

        # ---------------------------------------------------------
        # 3. Unique students
        # ---------------------------------------------------------
        students = connection.execute(
            """
            SELECT COUNT(DISTINCT student_id)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND student_id IS NOT NULL
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if students != 146:
            errors.append(f"Expected 146 unique students, found {students}")

        # ---------------------------------------------------------
        # 4. Companies
        # ---------------------------------------------------------
        companies = connection.execute(
            """
            SELECT COUNT(DISTINCT company_id)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND company_id IS NOT NULL
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if companies != 16:
            errors.append(f"Expected 16 companies, found {companies}")

        # ---------------------------------------------------------
        # 5. Courses
        # ---------------------------------------------------------
        courses = connection.execute(
            """
            SELECT COUNT(DISTINCT course_id)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND course_id IS NOT NULL
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if courses != 11:
            errors.append(f"Expected 11 courses, found {courses}")

        # ---------------------------------------------------------
        # 6. Missing course
        # ---------------------------------------------------------
        missing_course = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND course_id IS NULL
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if missing_course != 1:
            errors.append(
                f"Expected 1 opportunity with missing course, "
                f"found {missing_course}"
            )

        # ---------------------------------------------------------
        # 7. Missing student identity
        # ---------------------------------------------------------
        missing_student = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND student_id IS NULL
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if missing_student != 1:
            errors.append(
                f"Expected 1 opportunity with missing student, "
                f"found {missing_student}"
            )

        # ---------------------------------------------------------
        # 8. Duplicate opportunities
        # ---------------------------------------------------------
        duplicate_rows = connection.execute(
            """
            SELECT
                student_id,
                company_id,
                opportunity_type,
                selection_date,
                COUNT(*) AS record_count
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
            GROUP BY
                student_id,
                company_id,
                opportunity_type,
                selection_date
            HAVING COUNT(*) > 1
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchall()

        if duplicate_rows:
            warnings.append(
                f"Found {len(duplicate_rows)} possible duplicate groups"
            )

        # ---------------------------------------------------------
        # 9. Negative financial values
        # ---------------------------------------------------------
        negative_values = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND (
                    financial_min < 0
                    OR financial_max < 0
                  )
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if negative_values != 0:
            errors.append(
                f"Found {negative_values} negative financial values"
            )

        # ---------------------------------------------------------
        # 10. Invalid opportunity types
        # ---------------------------------------------------------
        invalid_types = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND opportunity_type NOT IN ('Placement', 'Internship')
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if invalid_types != 0:
            errors.append(
                f"Found {invalid_types} invalid opportunity types"
            )

        # ---------------------------------------------------------
        # 11. Financial distribution
        # ---------------------------------------------------------
        financial_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM opportunities
            WHERE academic_year_id = ?
              AND dataset_id = ?
              AND financial_max IS NOT NULL
            """,
            (ACADEMIC_YEAR_ID, DATASET_ID),
        ).fetchone()[0]

        if financial_count != 201:
            errors.append(
                f"Expected 201 financial records, found {financial_count}"
            )

        # ---------------------------------------------------------
        # RESULTS
        # ---------------------------------------------------------
        print("\n2025-26 STATISTICS VALIDATION")
        print("=" * 70)

        print(f"Total opportunities:     {total}")
        print(f"Placements:              {placements}")
        print(f"Internships:             {internships}")
        print(f"Unique students:         {students}")
        print(f"Unique companies:        {companies}")
        print(f"Unique courses:          {courses}")
        print(f"Missing course:          {missing_course}")
        print(f"Missing student:         {missing_student}")
        print(f"Financial records:       {financial_count}")
        print(f"Invalid financial vals:  {negative_values}")
        print(f"Invalid opportunity types: {invalid_types}")

        print("\nERRORS")
        print("-" * 70)

        if errors:
            for error in errors:
                print(f"❌ {error}")
        else:
            print("None")

        print("\nWARNINGS")
        print("-" * 70)

        if warnings:
            for warning in warnings:
                print(f"⚠️ {warning}")
        else:
            print("None")

        print("\nFINAL STATUS")
        print("-" * 70)

        if errors:
            print("❌ VALIDATION FAILED")
            return False

        print("✅ VALIDATION PASSED")
        return True

    finally:
        connection.close()


if __name__ == "__main__":
    success = run_validation()
    sys.exit(0 if success else 1)