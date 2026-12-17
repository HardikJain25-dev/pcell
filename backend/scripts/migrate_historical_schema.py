from app.db.turso import get_connection


def main():
    conn = get_connection()

    try:
        print("Starting historical schema migration...")

        # ---------------------------------------------------------
        # 1. Check existing data
        # ---------------------------------------------------------

        before_students = conn.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        before_opportunities = conn.execute(
            "SELECT COUNT(*) FROM opportunities"
        ).fetchone()[0]

        print(f"Existing students: {before_students}")
        print(f"Existing opportunities: {before_opportunities}")

        # ---------------------------------------------------------
        # 2. Rebuild students table
        #
        # Main change:
        # roll_no is now nullable.
        #
        # Existing IDs are explicitly preserved.
        # ---------------------------------------------------------

        print("\nRebuilding students table...")

        conn.execute("PRAGMA foreign_keys = OFF")

        conn.execute("""
            CREATE TABLE students_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                roll_no TEXT UNIQUE,

                name TEXT,

                email TEXT,

                contact_no TEXT,

                gender TEXT,

                category TEXT,

                course_id INTEGER,

                batch TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (
                    course_id
                )
                REFERENCES courses(id)
                ON DELETE SET NULL
            )
        """)

        conn.execute("""
            INSERT INTO students_new (
                id,
                roll_no,
                name,
                email,
                contact_no,
                gender,
                category,
                course_id,
                batch,
                created_at
            )
            SELECT
                id,
                roll_no,
                name,
                email,
                contact_no,
                gender,
                category,
                course_id,
                batch,
                created_at
            FROM students
        """)

        conn.execute("DROP TABLE students")

        conn.execute("""
            ALTER TABLE students_new
            RENAME TO students
        """)

        # ---------------------------------------------------------
        # 3. Recreate student indexes
        # ---------------------------------------------------------

        conn.execute("""
            CREATE INDEX idx_students_category
            ON students(category)
        """)

        conn.execute("""
            CREATE INDEX idx_students_course
            ON students(course_id)
        """)

        conn.execute("""
            CREATE INDEX idx_students_gender
            ON students(gender)
        """)

        # ---------------------------------------------------------
        # 4. Create recruitment drives
        # ---------------------------------------------------------

        print("Creating recruitment_drives table...")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS recruitment_drives (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                academic_year_id INTEGER NOT NULL,

                dataset_id INTEGER,

                company_id INTEGER,

                opportunity_type TEXT
                    CHECK (
                        opportunity_type IS NULL
                        OR opportunity_type IN (
                            'Internship',
                            'Placement'
                        )
                    ),

                drive_date TEXT,

                result_date TEXT,

                appeared INTEGER,

                selected INTEGER,

                response_link TEXT,

                poster_link TEXT,

                verification_link TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (
                    academic_year_id
                )
                REFERENCES academic_years(id)
                ON DELETE RESTRICT,

                FOREIGN KEY (
                    dataset_id
                )
                REFERENCES datasets(id)
                ON DELETE SET NULL,

                FOREIGN KEY (
                    company_id
                )
                REFERENCES companies(id)
                ON DELETE SET NULL,

                CHECK (
                    appeared IS NULL OR appeared >= 0
                ),

                CHECK (
                    selected IS NULL OR selected >= 0
                ),

                CHECK (
                    selected IS NULL
                    OR appeared IS NULL
                    OR selected <= appeared
                )
            )
        """)

        # ---------------------------------------------------------
        # 5. Create registrations
        # ---------------------------------------------------------

        print("Creating registrations table...")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                academic_year_id INTEGER NOT NULL,

                dataset_id INTEGER,

                student_id INTEGER,

                company_id INTEGER,

                course_id INTEGER,

                registration_type TEXT,

                registration_date TEXT,

                status TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (
                    academic_year_id
                )
                REFERENCES academic_years(id)
                ON DELETE RESTRICT,

                FOREIGN KEY (
                    dataset_id
                )
                REFERENCES datasets(id)
                ON DELETE SET NULL,

                FOREIGN KEY (
                    student_id
                )
                REFERENCES students(id)
                ON DELETE SET NULL,

                FOREIGN KEY (
                    company_id
                )
                REFERENCES companies(id)
                ON DELETE SET NULL,

                FOREIGN KEY (
                    course_id
                )
                REFERENCES courses(id)
                ON DELETE SET NULL
            )
        """)

        # ---------------------------------------------------------
        # 6. Create indexes
        # ---------------------------------------------------------

        print("Creating indexes...")

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_recruitment_drives_year
            ON recruitment_drives(academic_year_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_recruitment_drives_company
            ON recruitment_drives(company_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_recruitment_drives_dataset
            ON recruitment_drives(dataset_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_registrations_year
            ON registrations(academic_year_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_registrations_student
            ON registrations(student_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_registrations_company
            ON registrations(company_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_registrations_dataset
            ON registrations(dataset_id)
        """)

        # ---------------------------------------------------------
        # 7. Commit
        # ---------------------------------------------------------

        conn.commit()

        # ---------------------------------------------------------
        # 8. Re-enable foreign keys
        # ---------------------------------------------------------

        conn.execute("PRAGMA foreign_keys = ON")

        # ---------------------------------------------------------
        # 9. Verify
        # ---------------------------------------------------------

        after_students = conn.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        after_opportunities = conn.execute(
            "SELECT COUNT(*) FROM opportunities"
        ).fetchone()[0]

        print("\n" + "=" * 60)
        print("MIGRATION COMPLETE")
        print("=" * 60)

        print(f"Students before:       {before_students}")
        print(f"Students after:        {after_students}")

        print(f"Opportunities before:  {before_opportunities}")
        print(f"Opportunities after:   {after_opportunities}")

        print("\nNew tables:")

        for table in ["recruitment_drives", "registrations"]:
            exists = conn.execute("""
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'table'
                AND name = ?
            """, (table,)).fetchone()[0]

            print(f"{table}: {'OK' if exists else 'MISSING'}")

        # Check that existing roll numbers remain intact
        non_null_rolls = conn.execute("""
            SELECT COUNT(*)
            FROM students
            WHERE roll_no IS NOT NULL
        """).fetchone()[0]

        null_rolls = conn.execute("""
            SELECT COUNT(*)
            FROM students
            WHERE roll_no IS NULL
        """).fetchone()[0]

        print("\nRoll number coverage:")
        print(f"With roll number:    {non_null_rolls}")
        print(f"Without roll number: {null_rolls}")

        if before_students != after_students:
            raise RuntimeError(
                "Student count changed during migration!"
            )

        if before_opportunities != after_opportunities:
            raise RuntimeError(
                "Opportunity count changed during migration!"
            )

        print("\nExisting data counts preserved successfully.")

    except Exception:
        conn.rollback()
        conn.execute("PRAGMA foreign_keys = ON")
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
