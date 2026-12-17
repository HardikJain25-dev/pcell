PRAGMA foreign_keys = ON;

-- =========================================================
-- ACADEMIC YEARS
-- =========================================================

CREATE TABLE IF NOT EXISTS academic_years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    year_label TEXT NOT NULL UNIQUE,

    start_year INTEGER NOT NULL,

    end_year INTEGER NOT NULL,

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (
            status IN (
                'draft',
                'processing',
                'published',
                'archived'
            )
        ),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- COURSES
-- =========================================================

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    course_group TEXT,

    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- COMPANIES
-- =========================================================

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL,

    match_key TEXT NOT NULL UNIQUE,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- DATASETS
-- =========================================================

CREATE TABLE IF NOT EXISTS datasets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    academic_year_id INTEGER NOT NULL,

    dataset_type TEXT NOT NULL,

    version INTEGER NOT NULL DEFAULT 1,

    source_filename TEXT NOT NULL,

    row_count INTEGER NOT NULL DEFAULT 0,

    status TEXT NOT NULL DEFAULT 'processing'
        CHECK (
            status IN (
                'processing',
                'validated',
                'published',
                'failed',
                'archived'
            )
        ),

    uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    published_at TEXT,

    uploaded_by TEXT,

    FOREIGN KEY (
        academic_year_id
    )
    REFERENCES academic_years(id),

    UNIQUE (
        academic_year_id,
        dataset_type,
        version
    )
);


-- =========================================================
-- ADMIN SOURCE FILES AND VALIDATION AUDIT
-- =========================================================

CREATE TABLE IF NOT EXISTS dataset_source_files (
    dataset_id INTEGER PRIMARY KEY,
    file_bytes BLOB NOT NULL,
    file_size INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    content_type TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dataset_validation_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    rows_count INTEGER NOT NULL DEFAULT 0,
    columns_count INTEGER NOT NULL DEFAULT 0,
    duplicate_rows INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    warning_count INTEGER NOT NULL DEFAULT 0,
    validation_status TEXT NOT NULL,
    report_json TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dataset_publish_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id INTEGER NOT NULL,
    published_by TEXT NOT NULL DEFAULT 'admin',
    published_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
);


-- =========================================================
-- STUDENTS
-- PRIVATE TABLE
-- =========================================================

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    roll_no TEXT NOT NULL UNIQUE,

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
);


-- =========================================================
-- OPPORTUNITIES
-- PRIVATE SOURCE-OF-TRUTH TABLE
-- =========================================================

CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    student_id INTEGER,

    company_id INTEGER,

    academic_year_id INTEGER NOT NULL,

    course_id INTEGER,

    dataset_id INTEGER,

    opportunity_type TEXT NOT NULL
        CHECK (
            opportunity_type IN (
                'Internship',
                'Placement'
            )
        ),

    profile TEXT,

    financial_min REAL,

    financial_max REAL,

    financial_currency TEXT DEFAULT 'INR',

    financial_period TEXT,

    selection_date TEXT,

    drive_date TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (
        student_id
    )
    REFERENCES students(id),

    FOREIGN KEY (
        company_id
    )
    REFERENCES companies(id),

    FOREIGN KEY (
        academic_year_id
    )
    REFERENCES academic_years(id),

    FOREIGN KEY (
        course_id
    )
    REFERENCES courses(id),

    FOREIGN KEY (
        dataset_id
    )
    REFERENCES datasets(id)
);


-- =========================================================
-- INDEXES
-- =========================================================

CREATE INDEX IF NOT EXISTS idx_students_course
ON students(course_id);


CREATE INDEX IF NOT EXISTS idx_opportunities_student
ON opportunities(student_id);


CREATE INDEX IF NOT EXISTS idx_opportunities_company
ON opportunities(company_id);


CREATE INDEX IF NOT EXISTS idx_opportunities_year
ON opportunities(academic_year_id);


CREATE INDEX IF NOT EXISTS idx_opportunities_course
ON opportunities(course_id);


CREATE INDEX IF NOT EXISTS idx_opportunities_type
ON opportunities(opportunity_type);


CREATE INDEX IF NOT EXISTS idx_opportunities_dataset
ON opportunities(dataset_id);


CREATE INDEX IF NOT EXISTS idx_datasets_year
ON datasets(academic_year_id);
