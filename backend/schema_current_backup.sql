CREATE INDEX idx_academic_years_status
ON academic_years(status);

CREATE INDEX idx_companies_match_key
ON companies(match_key);

CREATE INDEX idx_courses_active
ON courses(active);

CREATE INDEX idx_datasets_status
ON datasets(status);

CREATE INDEX idx_datasets_type
ON datasets(dataset_type);

CREATE INDEX idx_datasets_year
ON datasets(academic_year_id);

CREATE INDEX idx_insights_status
ON insights(status);

CREATE INDEX idx_insights_year
ON insights(academic_year_id);

CREATE INDEX idx_opportunities_company
ON opportunities(company_id);

CREATE INDEX idx_opportunities_course
ON opportunities(course_id);

CREATE INDEX idx_opportunities_selection_date
ON opportunities(selection_date);

CREATE INDEX idx_opportunities_student
ON opportunities(student_id);

CREATE INDEX idx_opportunities_type
ON opportunities(opportunity_type);

CREATE INDEX idx_opportunities_year
ON opportunities(academic_year_id);

CREATE INDEX idx_publish_history_dataset
ON dataset_publish_history(dataset_id);

CREATE INDEX idx_statistics_metric
ON statistics(metric_key);

CREATE INDEX idx_statistics_year
ON statistics(academic_year_id);

CREATE INDEX idx_students_category
ON students(category);

CREATE INDEX idx_students_course
ON students(course_id);

CREATE INDEX idx_students_gender
ON students(gender);

CREATE INDEX idx_validation_dataset
ON dataset_validation_reports(dataset_id);

CREATE TABLE academic_years (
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

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (end_year = start_year + 1)
);

CREATE TABLE companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL,

    match_key TEXT NOT NULL UNIQUE,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    course_group TEXT,

    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dataset_publish_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    dataset_id INTEGER NOT NULL,

    published_by TEXT,

    published_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (
        dataset_id
    )
    REFERENCES datasets(id)
    ON DELETE CASCADE
);

CREATE TABLE dataset_validation_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    dataset_id INTEGER NOT NULL,

    rows_count INTEGER NOT NULL DEFAULT 0,

    columns_count INTEGER NOT NULL DEFAULT 0,

    duplicate_rows INTEGER NOT NULL DEFAULT 0,

    error_count INTEGER NOT NULL DEFAULT 0,

    warning_count INTEGER NOT NULL DEFAULT 0,

    validation_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            validation_status IN (
                'pending',
                'passed',
                'warning',
                'failed'
            )
        ),

    report_json TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (
        dataset_id
    )
    REFERENCES datasets(id)
    ON DELETE CASCADE
);

CREATE TABLE datasets (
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

    uploaded_by TEXT, stored_file_path TEXT,

    FOREIGN KEY (
        academic_year_id
    )
    REFERENCES academic_years(id)
    ON DELETE RESTRICT,

    UNIQUE (
        academic_year_id,
        dataset_type,
        version
    )
);

CREATE TABLE insights (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    academic_year_id INTEGER NOT NULL,

    title TEXT NOT NULL,

    content TEXT NOT NULL,

    insight_type TEXT NOT NULL DEFAULT 'general'
        CHECK (
            insight_type IN (
                'general',
                'placement',
                'internship',
                'course',
                'company',
                'trend'
            )
        ),

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (
            status IN (
                'draft',
                'published',
                'archived'
            )
        ),

    created_by TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    published_at TEXT,

    FOREIGN KEY (
        academic_year_id
    )
    REFERENCES academic_years(id)
    ON DELETE CASCADE
);

CREATE TABLE opportunities (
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
    REFERENCES students(id)
    ON DELETE SET NULL,

    FOREIGN KEY (
        company_id
    )
    REFERENCES companies(id)
    ON DELETE SET NULL,

    FOREIGN KEY (
        academic_year_id
    )
    REFERENCES academic_years(id)
    ON DELETE RESTRICT,

    FOREIGN KEY (
        course_id
    )
    REFERENCES courses(id)
    ON DELETE SET NULL,

    FOREIGN KEY (
        dataset_id
    )
    REFERENCES datasets(id)
    ON DELETE SET NULL,

    CHECK (
        financial_min IS NULL
        OR financial_min >= 0
    ),

    CHECK (
        financial_max IS NULL
        OR financial_max >= 0
    ),

    CHECK (
        financial_max IS NULL
        OR financial_min IS NULL
        OR financial_max >= financial_min
    )
);

CREATE TABLE sqlite_sequence(name,seq);

CREATE TABLE statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    academic_year_id INTEGER NOT NULL,

    metric_key TEXT NOT NULL,

    metric_value REAL,

    metric_text TEXT,

    scope_type TEXT NOT NULL DEFAULT 'overall'
        CHECK (
            scope_type IN (
                'overall',
                'course',
                'company',
                'gender',
                'category',
                'opportunity_type'
            )
        ),

    scope_id INTEGER,

    source_dataset_id INTEGER,

    calculated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (
        academic_year_id
    )
    REFERENCES academic_years(id)
    ON DELETE CASCADE,

    FOREIGN KEY (
        source_dataset_id
    )
    REFERENCES datasets(id)
    ON DELETE SET NULL
);

CREATE TABLE students (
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
    ON DELETE SET NULL
);

