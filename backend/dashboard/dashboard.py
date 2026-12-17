from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# PATH CONFIGURATION
# ============================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.turso import get_connection


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Placement Statistics & Insights",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DESIGN SYSTEM
# ============================================================

COLORS = {
    # Interface
    "background": "#F5F6FA",
    "surface": "#FFFFFF",
    "surface_alt": "#F0F2F8",

    # Brand
    "primary": "#4F46E5",
    "primary_light": "#EEF2FF",

    # Chart accents
    "cyan": "#0891B2",
    "violet": "#7C3AED",
    "emerald": "#059669",
    "amber": "#D97706",
    "rose": "#E11D48",
    "slate": "#64748B",

    # Text
    "text": "#111111",
    "text_secondary": "#222222",
    "text_muted": "#333333",

    # Borders
    "border": "#E1E5EE",
    "grid": "#EDF0F5",
}

CHART_COLORS = [
    "#4F46E5",
    "#0891B2",
    "#059669",
    "#7C3AED",
    "#D97706",
    "#64748B",
    "#E11D48",
]

OPPORTUNITY_COLORS = {
    "Placement": COLORS["primary"],
    "Internship": COLORS["cyan"],
}

PLOTLY_LAYOUT = {
    "template": "plotly_white",
    "colorway": CHART_COLORS,
    "paper_bgcolor": COLORS["surface"],
    "plot_bgcolor": COLORS["surface"],
    "font": {
        "family": "Arial, sans-serif",
        "color": COLORS["text"],
        "size": 12,
    },
    "title": {
        "font": {
            "size": 17,
            "color": COLORS["text"],
        },
        "x": 0.02,
        "xanchor": "left",
    },
    "margin": {
        "l": 20,
        "r": 20,
        "t": 65,
        "b": 25,
    },
    "xaxis": {
        "color": COLORS["text"],
        "gridcolor": COLORS["grid"],
        "zerolinecolor": COLORS["border"],
        "linecolor": COLORS["border"],
        "automargin": True,
    },
    "yaxis": {
        "color": COLORS["text"],
        "gridcolor": COLORS["grid"],
        "zerolinecolor": COLORS["border"],
        "linecolor": COLORS["border"],
        "automargin": True,
    },
}


# ============================================================
# GLOBAL CSS
# ============================================================

st.markdown(
    """
    <style>
        :root {
            --page-bg: #F5F6FA;
            --surface: #FFFFFF;
            --surface-alt: #F0F2F8;
            --primary: #4F46E5;
            --text: #111111;
            --text-secondary: #222222;
            --border: #E1E5EE;
        }

        /* Main application */

        .stApp {
            background: var(--page-bg);
            color: var(--text);
        }

        [data-testid="stHeader"] {
            background: rgba(245, 246, 250, 0.96);
        }

        .block-container {
            max-width: 1500px;
            padding-top: 2rem;
            padding-bottom: 4rem;
        }

        /* Text */

        .stApp h1,
        .stApp h2,
        .stApp h3,
        .stApp h4,
        .stApp h5,
        .stApp h6,
        .stApp p,
        .stApp label,
        .stApp li,
        .stApp a,
        .stApp small,
        .stApp [data-testid="stMarkdownContainer"] {
            color: #111111;
        }

        /* Hero */

        .hero {
            padding: 38px;
            border-radius: 20px;
            background: #EEF0FA;
            border: 1px solid #DDE2F0;
            margin-bottom: 30px;
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.04);
        }

        .hero-eyebrow {
            color: #111111 !important;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            margin-bottom: 12px;
        }

        .hero-title {
            color: #111111 !important;
            font-size: 42px;
            line-height: 1.15;
            font-weight: 850;
            letter-spacing: -0.045em;
            margin: 0;
        }

        .hero-subtitle {
            color: #222222 !important;
            margin-top: 14px;
            font-size: 15px;
            line-height: 1.8;
            max-width: 850px;
        }

        /* Section headings */

        .section-title {
            font-size: 27px;
            font-weight: 850;
            color: #111111 !important;
            margin-top: 35px;
            margin-bottom: 6px;
            letter-spacing: -0.035em;
        }

        .section-description {
            font-size: 14px;
            color: #222222 !important;
            line-height: 1.75;
            margin-bottom: 20px;
        }

        /* KPI cards */

        .kpi {
            min-height: 145px;
            padding: 23px;
            border-radius: 16px;
            border: 1px solid #E1E5EE;
            box-shadow: 0 5px 18px rgba(15, 23, 42, 0.035);
        }

        .kpi-blue {
            background: #EEF0FF;
        }

        .kpi-cyan {
            background: #E7F5F8;
        }

        .kpi-violet {
            background: #F0EBFF;
        }

        .kpi-emerald {
            background: #E7F5ED;
        }

        .kpi-label {
            color: #111111 !important;
            font-size: 11px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.09em;
        }

        .kpi-value {
            color: #111111 !important;
            font-size: 34px;
            font-weight: 850;
            margin-top: 13px;
            letter-spacing: -0.04em;
        }

        .kpi-description {
            color: #222222 !important;
            font-size: 12px;
            line-height: 1.6;
            margin-top: 6px;
        }

        /* Streamlit metric cards */

        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E1E5EE;
            border-radius: 13px;
            padding: 18px;
            box-shadow: 0 3px 12px rgba(15, 23, 42, 0.025);
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] *,
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] *,
        [data-testid="stMetricDelta"],
        [data-testid="stMetricDelta"] * {
            color: #111111 !important;
        }

        /* Sidebar */

        [data-testid="stSidebar"] {
            background: #FFFFFF;
            border-right: 1px solid #E1E5EE;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            color: #111111 !important;
        }

        /* Inputs */

        [data-testid="stSelectbox"] input,
        [data-testid="stMultiSelect"] input,
        [data-testid="stTextInput"] input,
        [data-testid="stDateInput"] input {
            color: #111111 !important;
        }

        [data-testid="stSelectbox"] > div > div,
        [data-testid="stMultiSelect"] > div > div {
            background: #FFFFFF;
            border-radius: 9px;
            border-color: #E1E5EE;
        }

        /* Tabs */

        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            border-bottom: 1px solid #E1E5EE;
        }

        .stTabs [data-baseweb="tab"],
        .stTabs [data-baseweb="tab"] p {
            color: #111111 !important;
        }

        .stTabs [aria-selected="true"] {
            border-bottom: 3px solid #4F46E5 !important;
            font-weight: 800;
        }

        /* Expanders */

        [data-testid="stExpander"] {
            background: #FFFFFF;
            border: 1px solid #E1E5EE;
            border-radius: 12px;
            overflow: hidden;
        }

        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {
            color: #111111 !important;
        }

        /* Tables */

        [data-testid="stDataFrame"] {
            border: 1px solid #E1E5EE;
            border-radius: 12px;
            overflow: hidden;
        }

        /* Buttons */

        .stButton > button,
        .stDownloadButton > button {
            background: #EEF0FF;
            color: #111111 !important;
            border: 1px solid #CCD2F5;
            border-radius: 9px;
            font-weight: 700;
            padding: 9px 16px;
            transition: background 0.2s ease;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            background: #DFE3FF;
            border-color: #AEB8F0;
            color: #111111 !important;
        }

        /* Alerts */

        [data-testid="stAlert"] p {
            color: #111111 !important;
        }

        /* Footer */

        .source-box {
            padding: 22px;
            border-radius: 15px;
            background: #FFFFFF;
            border: 1px solid #E1E5EE;
            color: #111111 !important;
            font-size: 13px;
            line-height: 1.9;
        }

        .source-box strong {
            color: #111111 !important;
        }

        .small-note {
            font-size: 12px;
            color: #222222 !important;
        }

        hr {
            border-color: #E1E5EE;
            margin-top: 30px;
            margin-bottom: 30px;
        }

        /* Responsive */

        @media (max-width: 768px) {
            .hero {
                padding: 24px;
            }

            .hero-title {
                font-size: 30px;
            }

            .kpi {
                padding: 18px;
                min-height: 125px;
            }

            .kpi-value {
                font-size: 28px;
            }

            .section-title {
                font-size: 23px;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE HELPERS
# ============================================================

def query_all(sql: str, params: tuple = ()) -> list:
    connection = get_connection()

    try:
        cursor = connection.execute(sql, params)
        return cursor.fetchall()
    finally:
        connection.close()


# ============================================================
# GENERAL HELPERS
# ============================================================

PLACEHOLDERS = {
    "",
    "-",
    "--",
    "not reported",
    "not available",
    "not mentioned",
    "not specified",
    "not provided",
    "n/a",
    "na",
    "n.a.",
    "none",
    "null",
    "unknown",
    "company not reported",
    "course not reported",
    "profile not reported",
    "academic year not reported",
}


def normalize_text(value) -> str:
    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    return str(value).strip()


def is_reported(value) -> bool:
    """Return False for missing values and known placeholder labels."""

    normalized = normalize_text(value).casefold()

    if normalized in PLACEHOLDERS:
        return False

    return True


def normalize_opportunity_type(value) -> str:
    value = normalize_text(value).lower()

    if value in {
        "placement",
        "placements",
        "job",
        "full-time",
        "full time",
    }:
        return "Placement"

    if value in {
        "internship",
        "internships",
        "intern",
        "interns",
    }:
        return "Internship"

    return value.title() if is_reported(value) else "Not reported"


def format_number(value) -> str:
    try:
        return f"{float(value):,.0f}"
    except (ValueError, TypeError):
        return "0"


def format_currency(value) -> str:
    try:
        return f"₹{float(value):,.0f}"
    except (ValueError, TypeError):
        return "—"


def unique_count(df: pd.DataFrame, column: str) -> int:
    if df.empty or column not in df.columns:
        return 0

    return int(df[column].dropna().nunique())


def render_kpi(
    label: str,
    value: str,
    description: str,
    css_class: str,
):
    st.markdown(
        f"""
        <div class="kpi {css_class}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-description">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_chart_layout(fig):
    fig.update_layout(**PLOTLY_LAYOUT)

    fig.update_xaxes(
        color="#111111",
        title_font_color="#111111",
        tickfont_color="#111111",
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["border"],
        linecolor=COLORS["border"],
    )

    fig.update_yaxes(
        color="#111111",
        title_font_color="#111111",
        tickfont_color="#111111",
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["border"],
        linecolor=COLORS["border"],
    )

    fig.update_annotations(font_color="#111111")

    fig.update_layout(
        legend={
            "font": {
                "color": "#111111",
                "size": 12,
            },
            "title": {
                "font": {
                    "color": "#111111",
                }
            },
        }
    )

    return fig


def render_section(title: str, description: str):
    st.markdown(
        f'<div class="section-title">{title}</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="section-description">{description}</div>',
        unsafe_allow_html=True,
    )


# ============================================================
# ACADEMIC YEARS
# ============================================================

@st.cache_data(ttl=60)
def get_years() -> pd.DataFrame:
    rows = query_all(
        """
        SELECT
            id,
            year_label,
            start_year,
            end_year,
            status
        FROM academic_years
        ORDER BY start_year DESC, id DESC
        """
    )

    return pd.DataFrame(
        rows,
        columns=[
            "id",
            "year_label",
            "start_year",
            "end_year",
            "status",
        ],
    )


# ============================================================
# LATEST PUBLISHED DATASETS
# ============================================================

@st.cache_data(ttl=60)
def get_published_datasets() -> pd.DataFrame:
    rows = query_all(
        """
        WITH normalized AS (
            SELECT
                d.id,
                d.academic_year_id,
                d.dataset_type,
                d.version,
                d.source_filename,
                d.row_count,
                d.status,
                d.published_at,

                CASE
                    WHEN LOWER(TRIM(COALESCE(d.dataset_type, '')))
                        IN ('placement', 'placements')
                        THEN 'placement'

                    WHEN LOWER(TRIM(COALESCE(d.dataset_type, '')))
                        IN ('internship', 'internships')
                        THEN 'internship'

                    ELSE LOWER(TRIM(COALESCE(d.dataset_type, '')))
                END AS normalized_type

            FROM datasets d

            WHERE LOWER(TRIM(COALESCE(d.status, '')))
                = 'published'
        ),

        ranked AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY academic_year_id, normalized_type
                    ORDER BY
                        version DESC,
                        published_at DESC,
                        id DESC
                ) AS version_rank
            FROM normalized
        )

        SELECT
            id,
            academic_year_id,
            dataset_type,
            version,
            source_filename,
            row_count,
            status,
            published_at
        FROM ranked
        WHERE version_rank = 1
        ORDER BY academic_year_id DESC, dataset_type
        """
    )

    return pd.DataFrame(
        rows,
        columns=[
            "id",
            "academic_year_id",
            "dataset_type",
            "version",
            "source_filename",
            "row_count",
            "status",
            "published_at",
        ],
    )


@st.cache_data(ttl=60)
def get_dataset_status_summary() -> pd.DataFrame:
    rows = query_all(
        """
        SELECT
            COALESCE(status, 'Not reported') AS status,
            COUNT(*) AS dataset_count
        FROM datasets
        GROUP BY COALESCE(status, 'Not reported')
        ORDER BY dataset_count DESC
        """
    )

    return pd.DataFrame(
        rows,
        columns=["status", "dataset_count"],
    )


# ============================================================
# OPPORTUNITY DATA
# ============================================================

@st.cache_data(ttl=60)
def get_published_opportunities() -> pd.DataFrame:
    datasets = get_published_datasets()

    if datasets.empty:
        return pd.DataFrame()

    dataset_ids = [
        int(value)
        for value in datasets["id"].dropna().tolist()
    ]

    if not dataset_ids:
        return pd.DataFrame()

    placeholders = ",".join("?" for _ in dataset_ids)

    sql = f"""
        SELECT
            o.id,
            o.student_id,
            o.company_id,
            o.academic_year_id,
            o.course_id,
            o.dataset_id,
            o.opportunity_type,
            o.profile,
            o.financial_min,
            o.financial_max,
            o.financial_currency,
            o.financial_period,
            o.selection_date,
            o.drive_date,
            o.evidence_level,
            o.verification_link,

            c.name AS company_name,
            co.name AS course_name,

            s.gender AS student_gender,
            s.category AS student_category

        FROM opportunities o

        LEFT JOIN companies c
            ON c.id = o.company_id

        LEFT JOIN courses co
            ON co.id = o.course_id

        LEFT JOIN students s
            ON s.id = o.student_id

        WHERE o.dataset_id IN ({placeholders})
    """

    rows = query_all(sql, tuple(dataset_ids))

    columns = [
        "id",
        "student_id",
        "company_id",
        "academic_year_id",
        "course_id",
        "dataset_id",
        "opportunity_type",
        "profile",
        "financial_min",
        "financial_max",
        "financial_currency",
        "financial_period",
        "selection_date",
        "drive_date",
        "evidence_level",
        "verification_link",
        "company_name",
        "course_name",
        "student_gender",
        "student_category",
    ]

    df = pd.DataFrame(rows, columns=columns)

    if df.empty:
        return df

    years = get_years()

    if not years.empty:
        year_columns = years[
            ["id", "year_label", "start_year", "end_year"]
        ].copy()

        year_columns = year_columns.rename(
            columns={
                "id": "joined_year_id",
                "year_label": "academic_year",
            }
        )

        df = df.merge(
            year_columns,
            left_on="academic_year_id",
            right_on="joined_year_id",
            how="left",
        )

        df = df.drop(columns=["joined_year_id"])

    else:
        df["academic_year"] = "Academic year not reported"
        df["start_year"] = None
        df["end_year"] = None

    df["academic_year"] = (
        df["academic_year"]
        .fillna("Academic year not reported")
        .astype(str)
        .str.strip()
    )

    df["opportunity_type"] = df["opportunity_type"].apply(
        normalize_opportunity_type
    )

    defaults = {
        "company_name": "Company not reported",
        "course_name": "Course not reported",
        "profile": "Profile not reported",
        "student_gender": "Not reported",
        "student_category": "Not reported",
    }

    for column, default in defaults.items():
        df[column] = (
            df[column]
            .fillna(default)
            .astype(str)
            .str.strip()
            .replace("", default)
        )

    for column in ["financial_min", "financial_max"]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    df["selection_date"] = pd.to_datetime(
        df["selection_date"],
        errors="coerce",
    )

    return df


# ============================================================
# ANALYTICS HELPERS
# ============================================================

def get_type_summary(df: pd.DataFrame) -> pd.DataFrame:
    columns = ["Opportunity type", "Opportunities"]

    if df.empty:
        return pd.DataFrame(columns=columns)

    clean_df = df[
        df["opportunity_type"].apply(is_reported)
    ]

    if clean_df.empty:
        return pd.DataFrame(columns=columns)

    return (
        clean_df.groupby("opportunity_type")
        .size()
        .reset_index(name="Opportunities")
        .rename(
            columns={"opportunity_type": "Opportunity type"}
        )
        .sort_values("Opportunities", ascending=False)
    )


def get_course_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "Course",
                "Opportunities",
                "Unique students",
                "Companies",
            ]
        )

    clean_df = df[
        df["course_name"].apply(is_reported)
    ]

    if clean_df.empty:
        return pd.DataFrame(
            columns=[
                "Course",
                "Opportunities",
                "Unique students",
                "Companies",
            ]
        )

    return (
        clean_df.groupby("course_name")
        .agg(
            Opportunities=("id", "count"),
            Unique_students=("student_id", "nunique"),
            Companies=("company_id", "nunique"),
        )
        .reset_index()
        .rename(
            columns={
                "course_name": "Course",
                "Unique_students": "Unique students",
            }
        )
        .sort_values("Opportunities", ascending=False)
    )


def get_company_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "Company",
                "Opportunities",
                "Unique_students",
            ]
        )

    clean_df = df[
        df["company_name"].apply(is_reported)
    ]

    if clean_df.empty:
        return pd.DataFrame(
            columns=[
                "Company",
                "Opportunities",
                "Unique_students",
            ]
        )

    return (
        clean_df.groupby("company_name")
        .agg(
            Opportunities=("id", "count"),
            Unique_students=("student_id", "nunique"),
        )
        .reset_index()
        .rename(
            columns={
                "company_name": "Company",
                "Unique_students": "Unique students",
            }
        )
        .sort_values("Opportunities", ascending=False)
    )


def get_profile_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["Profile", "Opportunities"]
        )

    clean_df = df[
        df["profile"].apply(is_reported)
    ]

    if clean_df.empty:
        return pd.DataFrame(
            columns=["Profile", "Opportunities"]
        )

    return (
        clean_df.groupby("profile")
        .size()
        .reset_index(name="Opportunities")
        .rename(columns={"profile": "Profile"})
        .sort_values("Opportunities", ascending=False)
    )


def infer_domain(profile: str) -> str:
    text = normalize_text(profile).lower()

    if not is_reported(text):
        return "Not reported"

    rules = {
        "Technology & Software": [
            "software",
            "developer",
            "programmer",
            "technology",
            "technical",
            "web developer",
            "data engineer",
            "frontend",
            "backend",
            "full stack",
            "full-stack",
            "information technology",
        ],
        "Data & Analytics": [
            "data analyst",
            "data science",
            "data scientist",
            "analytics",
            "business intelligence",
            "machine learning",
            "artificial intelligence",
        ],
        "Finance & Accounting": [
            "finance",
            "financial",
            "accountant",
            "accounting",
            "investment",
            "audit",
            "taxation",
        ],
        "Sales & Marketing": [
            "sales",
            "marketing",
            "digital marketing",
            "brand",
            "business development",
            "social media",
        ],
        "Human Resources": [
            "human resource",
            "recruitment",
            "talent acquisition",
        ],
        "Consulting & Operations": [
            "consultant",
            "consulting",
            "operations",
            "strategy",
            "management trainee",
        ],
        "Design & Creative": [
            "designer",
            "design",
            "graphic",
            "creative",
            "video editor",
            "content creator",
            "photography",
        ],
    }

    for domain, keywords in rules.items():
        if any(keyword in text for keyword in keywords):
            return domain

    return "Other / Unclassified"


def get_domain_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["Inferred domain", "Opportunities"]
        )

    clean_df = df[
        df["profile"].apply(is_reported)
    ].copy()

    if clean_df.empty:
        return pd.DataFrame(
            columns=["Inferred domain", "Opportunities"]
        )

    clean_df["Inferred domain"] = clean_df["profile"].apply(
        infer_domain
    )

    # Hide both missing profiles and profiles that do not match
    # any of the current domain rules.
    clean_df = clean_df[
        clean_df["Inferred domain"].apply(is_reported)
        & (
            clean_df["Inferred domain"]
            != "Other / Unclassified"
        )
    ]

    if clean_df.empty:
        return pd.DataFrame(
            columns=["Inferred domain", "Opportunities"]
        )

    return (
        clean_df.groupby("Inferred domain")
        .size()
        .reset_index(name="Opportunities")
        .sort_values("Opportunities", ascending=False)
    )


def get_financial_summary(
    df: pd.DataFrame,
    opportunity_type: str,
) -> dict:
    subset = df[
        (df["opportunity_type"] == opportunity_type)
        & df["financial_max"].notna()
    ]

    if subset.empty:
        return {
            "count": 0,
            "average": None,
            "median": None,
            "highest": None,
        }

    values = subset["financial_max"]

    return {
        "count": int(values.count()),
        "average": float(values.mean()),
        "median": float(values.median()),
        "highest": float(values.max()),
    }


def get_year_label_order(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return []

    years = (
        df[["academic_year", "start_year"]]
        .drop_duplicates()
        .copy()
    )

    years = years[
        years["academic_year"].apply(is_reported)
    ]

    years["sort_year"] = pd.to_numeric(
        years["start_year"],
        errors="coerce",
    )

    years = years.sort_values(
        ["sort_year", "academic_year"],
        na_position="last",
    )

    return years["academic_year"].astype(str).tolist()


# ============================================================
# CHARTS
# ============================================================

def render_opportunity_chart(df: pd.DataFrame):
    summary = get_type_summary(df)

    if summary.empty:
        st.info("No reported opportunity types are available.")
        return

    fig = px.bar(
        summary,
        x="Opportunity type",
        y="Opportunities",
        color="Opportunity type",
        text="Opportunities",
        color_discrete_map=OPPORTUNITY_COLORS,
        template="plotly_white",
    )

    apply_chart_layout(fig)

    fig.update_traces(
        textfont_color="#111111",
        textposition="outside",
        cliponaxis=False,
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="",
        yaxis_title="Number of records",
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )


def render_financial_distribution(
    df: pd.DataFrame,
    opportunity_type: str,
):
    subset = df[
        (df["opportunity_type"] == opportunity_type)
        & df["financial_max"].notna()
    ].copy()

    if subset.empty:
        st.info(
            f"No financial values are recorded for "
            f"{opportunity_type.lower()}s."
        )
        return

    fig = px.histogram(
        subset,
        x="financial_max",
        nbins=20,
        color_discrete_sequence=[
            OPPORTUNITY_COLORS.get(
                opportunity_type,
                COLORS["primary"],
            )
        ],
        title=f"{opportunity_type}: recorded financial values",
        template="plotly_white",
    )

    apply_chart_layout(fig)

    fig.update_layout(
        xaxis_title="Recorded financial value",
        yaxis_title="Number of records",
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )


def render_financial_metrics(
    df: pd.DataFrame,
    opportunity_type: str,
):
    summary = get_financial_summary(df, opportunity_type)

    if summary["count"] == 0:
        st.info(
            f"No recorded financial values are available for "
            f"{opportunity_type.lower()}s."
        )
        return

    cols = st.columns(4)

    metrics = [
        ("Average recorded value", summary["average"]),
        ("Median recorded value", summary["median"]),
        ("Highest recorded value", summary["highest"]),
        ("Records with values", summary["count"]),
    ]

    for col, (label, value) in zip(cols, metrics):
        with col:
            if label == "Records with values":
                st.metric(label, format_number(value))
            else:
                st.metric(label, format_currency(value))


def render_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    limit: int | None = 20,
):
    if df.empty:
        st.info("No data available for this chart.")
        return

    chart_df = df.head(limit) if limit else df

    fig = px.bar(
        chart_df,
        x=x,
        y=y,
        title=title,
        color_discrete_sequence=[COLORS["primary"]],
        template="plotly_white",
    )

    apply_chart_layout(fig)

    fig.update_layout(
        xaxis_title="",
        yaxis_title=y,
    )

    fig.update_traces(
        marker_line_width=0,
        textfont_color="#111111",
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )


# ============================================================
# HEADER
# ============================================================

st.markdown(
    """
    <div class="hero">
        <div class="hero-eyebrow">
            Shyam Lal College · University of Delhi
        </div>

        <div class="hero-title">
            Placement Statistics &amp; Insights
        </div>

        <div class="hero-subtitle">
            Explore placement and internship trends, employer participation,
            course-wise outcomes, job profiles, and recorded financial
            values across academic years.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# LOAD BASE DATA
# ============================================================

with st.spinner("Loading dashboard data..."):
    years_df = get_years()
    datasets_df = get_published_datasets()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("## Dashboard")
    st.caption("Shyam Lal College · Placement Cell")
    st.divider()

    st.markdown("### Data coverage")

    st.metric(
        "Academic years",
        format_number(len(years_df)),
    )

    st.metric(
        "Published datasets",
        format_number(len(datasets_df)),
    )

    st.divider()

    st.caption(
        "The dashboard combines published datasets across academic years. "
        "Placement and internship dataset versions are selected separately."
    )

    if st.button("Refresh dashboard", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ============================================================
# EMPTY STATES
# ============================================================

if years_df.empty:
    st.error("No academic years were found in the database.")

    st.info(
        "Check whether academic years have been created in the admin panel "
        "and saved to the connected Turso database."
    )

    st.stop()


if datasets_df.empty:
    st.warning(
        "Academic years exist, but no published datasets were found."
    )

    st.markdown("### Academic years")

    st.dataframe(
        years_df,
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Dataset statuses")

    try:
        status_df = get_dataset_status_summary()

        if status_df.empty:
            st.info("No dataset records were found.")
        else:
            st.dataframe(
                status_df,
                use_container_width=True,
                hide_index=True,
            )

    except Exception as exc:
        st.error("Could not retrieve dataset statuses.")
        st.exception(exc)

    st.stop()


# ============================================================
# LOAD OPPORTUNITIES
# ============================================================

try:
    with st.spinner("Preparing placement and internship statistics..."):
        opportunities_df = get_published_opportunities()

except Exception as exc:
    st.error("Unable to load opportunity records.")
    st.exception(exc)
    st.stop()


if opportunities_df.empty:
    st.warning(
        "Published datasets exist, but no matching opportunity records "
        "were found."
    )

    st.markdown("### Published datasets")

    st.dataframe(
        datasets_df,
        use_container_width=True,
        hide_index=True,
    )

    st.stop()


# ============================================================
# FILTERS
# ============================================================

render_section(
    "Explore the data",
    "Choose academic years, opportunity types, and courses. "
    "All available years are selected by default.",
)

filter_col1, filter_col2, filter_col3 = st.columns(3)

available_years = get_year_label_order(opportunities_df)

with filter_col1:
    selected_years = st.multiselect(
        "Academic years",
        options=available_years,
        default=available_years,
    )

with filter_col2:
    available_types = sorted(
        value
        for value in opportunities_df["opportunity_type"].dropna().unique()
        if is_reported(value)
    )

    selected_types = st.multiselect(
        "Opportunity types",
        options=available_types,
        default=available_types,
    )

with filter_col3:
    available_courses = sorted(
        value
        for value in opportunities_df["course_name"].dropna().unique()
        if is_reported(value)
    )

    selected_courses = st.multiselect(
        "Courses",
        options=available_courses,
        default=available_courses,
    )


# The course filter uses reported courses only. Consequently, records
# with missing course information are excluded from this filtered view.
filtered_df = opportunities_df[
    opportunities_df["academic_year"].isin(selected_years)
    & opportunities_df["opportunity_type"].isin(selected_types)
    & opportunities_df["course_name"].isin(selected_courses)
].copy()


if filtered_df.empty:
    st.warning(
        "No records match the selected filters. "
        "Choose more academic years, opportunity types, or courses."
    )
    st.stop()


# ============================================================
# ALL-YEARS OVERVIEW
# ============================================================

render_section(
    "All-years overview",
    "Combined statistics for the academic years and categories selected above.",
)

kpi_cols = st.columns(4)

kpis = [
    (
        "Opportunities",
        format_number(len(filtered_df)),
        "Records in the current view",
        "kpi-blue",
    ),
    (
        "Students",
        format_number(unique_count(filtered_df, "student_id")),
        "Unique student identifiers",
        "kpi-cyan",
    ),
    (
        "Companies",
        format_number(unique_count(filtered_df, "company_id")),
        "Unique company identifiers",
        "kpi-violet",
    ),
    (
        "Courses",
        format_number(unique_count(filtered_df, "course_id")),
        "Unique course identifiers",
        "kpi-emerald",
    ),
]

for col, kpi in zip(kpi_cols, kpis):
    with col:
        render_kpi(*kpi)


# ============================================================
# PLACEMENT AND INTERNSHIP TOTALS
# ============================================================

render_section(
    "Placement and internship totals",
    "Placement and internship records are displayed separately.",
)

placement_df = filtered_df[
    filtered_df["opportunity_type"] == "Placement"
].copy()

internship_df = filtered_df[
    filtered_df["opportunity_type"] == "Internship"
].copy()

placement_col, internship_col = st.columns(2)

with placement_col:
    st.markdown("### Placements")

    st.metric(
        "Recorded placement opportunities",
        format_number(len(placement_df)),
    )

    st.metric(
        "Companies",
        format_number(unique_count(placement_df, "company_id")),
    )

    st.metric(
        "Students represented",
        format_number(unique_count(placement_df, "student_id")),
    )

with internship_col:
    st.markdown("### Internships")

    st.metric(
        "Recorded internship opportunities",
        format_number(len(internship_df)),
    )

    st.metric(
        "Companies",
        format_number(unique_count(internship_df, "company_id")),
    )

    st.metric(
        "Students represented",
        format_number(unique_count(internship_df, "student_id")),
    )


# ============================================================
# OPPORTUNITY LANDSCAPE
# ============================================================

render_section(
    "Opportunity landscape",
    "Compare the distribution of placement and internship records.",
)

landscape_left, landscape_right = st.columns([1.3, 1])

with landscape_left:
    render_opportunity_chart(filtered_df)

with landscape_right:
    st.dataframe(
        get_type_summary(filtered_df),
        use_container_width=True,
        hide_index=True,
    )


# ============================================================
# FINANCIAL ANALYTICS
# ============================================================

render_section(
    "Financial overview",
    "Financial summaries use the recorded maximum value. Verify currency "
    "and financial period before interpreting these as annual packages "
    "or monthly stipends.",
)

financial_tab1, financial_tab2 = st.tabs(
    ["Placement values", "Internship values"]
)

with financial_tab1:
    render_financial_metrics(filtered_df, "Placement")
    render_financial_distribution(filtered_df, "Placement")

with financial_tab2:
    render_financial_metrics(filtered_df, "Internship")
    render_financial_distribution(filtered_df, "Internship")


# ============================================================
# HISTORICAL TRENDS
# ============================================================

render_section(
    "Historical trends",
    "Compare recorded opportunities across academic years.",
)

trend_df = (
    filtered_df.groupby(
        ["academic_year", "opportunity_type"],
        dropna=False,
    )
    .size()
    .reset_index(name="Opportunities")
)

if not trend_df.empty:
    trend_fig = px.line(
        trend_df,
        x="academic_year",
        y="Opportunities",
        color="opportunity_type",
        markers=True,
        category_orders={
            "academic_year": get_year_label_order(filtered_df)
        },
        color_discrete_map=OPPORTUNITY_COLORS,
        template="plotly_white",
    )

    apply_chart_layout(trend_fig)

    trend_fig.update_layout(
        xaxis_title="Academic year",
        yaxis_title="Number of records",
        legend_title="Opportunity type",
    )

    st.plotly_chart(
        trend_fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )

    with st.expander("View historical trend data"):
        st.dataframe(
            trend_df.rename(
                columns={
                    "academic_year": "Academic year",
                    "opportunity_type": "Opportunity type",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# COURSE ANALYTICS
# ============================================================

render_section(
    "Course-wise analytics",
    "Compare opportunity records across courses. These counts do not "
    "represent placement rates unless eligible-student denominators "
    "are available.",
)

course_summary = get_course_summary(filtered_df)

if not course_summary.empty:
    course_left, course_right = st.columns([1.3, 1])

    with course_left:
        render_bar_chart(
            course_summary,
            "Course",
            "Opportunities",
            "Courses by recorded opportunities",
        )

    with course_right:
        st.dataframe(
            course_summary,
            use_container_width=True,
            hide_index=True,
            height=450,
        )
else:
    st.info("No reported course information is available.")


# ============================================================
# COMPANY ANALYTICS
# ============================================================

render_section(
    "Employer participation",
    "Explore employers associated with the opportunity records.",
)

company_summary = get_company_summary(filtered_df)

if not company_summary.empty:
    company_left, company_right = st.columns([1.3, 1])

    with company_left:
        render_bar_chart(
            company_summary,
            "Company",
            "Opportunities",
            "Companies by recorded opportunities",
        )

    with company_right:
        st.dataframe(
            company_summary.head(50),
            use_container_width=True,
            hide_index=True,
            height=450,
        )
else:
    st.info("No reported company information is available.")


# ============================================================
# PROFILE ANALYTICS
# ============================================================

render_section(
    "Job and internship profiles",
    "Explore the reported role or profile associated with each record.",
)

profile_summary = get_profile_summary(filtered_df)

if not profile_summary.empty:
    profile_left, profile_right = st.columns([1.3, 1])

    with profile_left:
        render_bar_chart(
            profile_summary,
            "Profile",
            "Opportunities",
            "Most frequently reported profiles",
        )

    with profile_right:
        st.dataframe(
            profile_summary.head(50),
            use_container_width=True,
            hide_index=True,
            height=450,
        )
else:
    st.info("No reported job or internship profiles are available.")


# ============================================================
# INFERRED INDUSTRY DOMAINS
# ============================================================

render_section(
    "Inferred industry domains",
    "Domains are provisionally estimated from profile text using keyword "
    "rules. They are not verified industry classifications.",
)

domain_summary = get_domain_summary(filtered_df)

if not domain_summary.empty:
    domain_left, domain_right = st.columns([1.3, 1])

    with domain_left:
        render_bar_chart(
            domain_summary,
            "Inferred domain",
            "Opportunities",
            "Opportunities by inferred domain",
            limit=None,
        )

    with domain_right:
        st.dataframe(
            domain_summary,
            use_container_width=True,
            hide_index=True,
        )
else:
    st.info(
        "No profiles matched the current industry-domain classification rules."
    )


# ============================================================
# GENDER AND CATEGORY
# ============================================================

render_section(
    "Participation profile",
    "These distributions describe attributes attached to opportunity "
    "records. They are not necessarily representative of the entire "
    "college population.",
)

gender_df = filtered_df[
    filtered_df["student_gender"].apply(is_reported)
].copy()

category_df = filtered_df[
    filtered_df["student_category"].apply(is_reported)
].copy()

gender_summary = (
    gender_df.groupby("student_gender")
    .size()
    .reset_index(name="Opportunities")
    .rename(columns={"student_gender": "Gender"})
    .sort_values("Opportunities", ascending=False)
)

category_summary = (
    category_df.groupby("student_category")
    .size()
    .reset_index(name="Opportunities")
    .rename(columns={"student_category": "Category"})
    .sort_values("Opportunities", ascending=False)
)

gender_col, category_col = st.columns(2)

with gender_col:
    st.markdown("#### Gender distribution")

    if not gender_summary.empty:
        gender_fig = px.pie(
            gender_summary,
            names="Gender",
            values="Opportunities",
            hole=0.55,
            color_discrete_sequence=CHART_COLORS,
            template="plotly_white",
        )

        apply_chart_layout(gender_fig)

        gender_fig.update_traces(
            textfont_color="#111111",
            marker_line_color="#FFFFFF",
            marker_line_width=2,
        )

        st.plotly_chart(
            gender_fig,
            use_container_width=True,
            config={"displayModeBar": False},
        )
    else:
        st.info("No reported gender values are available.")

with category_col:
    st.markdown("#### Category distribution")

    if not category_summary.empty:
        category_fig = px.pie(
            category_summary,
            names="Category",
            values="Opportunities",
            hole=0.55,
            color_discrete_sequence=CHART_COLORS,
            template="plotly_white",
        )

        apply_chart_layout(category_fig)

        category_fig.update_traces(
            textfont_color="#111111",
            marker_line_color="#FFFFFF",
            marker_line_width=2,
        )

        st.plotly_chart(
            category_fig,
            use_container_width=True,
            config={"displayModeBar": False},
        )
    else:
        st.info("No reported category values are available.")


# ============================================================
# YEAR-WISE REPORTS
# ============================================================

render_section(
    "Academic-year reports",
    "Open a report to explore statistics for an individual academic year.",
)

for year_label in reversed(get_year_label_order(filtered_df)):
    year_df = filtered_df[
        filtered_df["academic_year"] == year_label
    ].copy()

    with st.expander(
        f"{year_label} · {len(year_df):,} opportunity records",
        expanded=False,
    ):
        year_kpis = st.columns(4)

        values = [
            ("Opportunities", format_number(len(year_df))),
            ("Students", format_number(unique_count(year_df, "student_id"))),
            ("Companies", format_number(unique_count(year_df, "company_id"))),
            ("Courses", format_number(unique_count(year_df, "course_id"))),
        ]

        for col, (label, value) in zip(year_kpis, values):
            with col:
                st.metric(label, value)

        st.markdown("#### Opportunity types")
        render_opportunity_chart(year_df)

        st.markdown("#### Course-wise opportunities")

        year_course_summary = get_course_summary(year_df)

        if not year_course_summary.empty:
            render_bar_chart(
                year_course_summary,
                "Course",
                "Opportunities",
                f"Courses in {year_label}",
            )
        else:
            st.info("No reported course information is available.")

        with st.expander("Financial summary"):
            st.markdown("##### Placements")
            render_financial_metrics(year_df, "Placement")

            st.markdown("##### Internships")
            render_financial_metrics(year_df, "Internship")

            st.caption(
                "Interpret financial values using the source currency "
                "and financial-period definitions."
            )

        with st.expander("Company details"):
            year_company_summary = get_company_summary(year_df)

            if not year_company_summary.empty:
                st.dataframe(
                    year_company_summary,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No reported company information is available.")

        with st.expander("Course details"):
            if not year_course_summary.empty:
                st.dataframe(
                    year_course_summary,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No reported course information is available.")


# ============================================================
# PUBLISHED DATASET REGISTER
# ============================================================

render_section(
    "Published dataset register",
    "These are the datasets contributing to the dashboard.",
)

dataset_register = datasets_df.merge(
    years_df[["id", "year_label"]],
    left_on="academic_year_id",
    right_on="id",
    how="left",
    suffixes=("", "_year"),
)

if not dataset_register.empty:
    display_columns = [
        "year_label",
        "dataset_type",
        "version",
        "source_filename",
        "row_count",
        "status",
        "published_at",
    ]

    display_columns = [
        column
        for column in display_columns
        if column in dataset_register.columns
    ]

    display_df = dataset_register[display_columns].rename(
        columns={
            "year_label": "Academic year",
            "dataset_type": "Dataset type",
            "version": "Version",
            "source_filename": "Source file",
            "row_count": "Imported row count",
            "status": "Status",
            "published_at": "Published at",
        }
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
    )


# ============================================================
# CSV EXPORT
# ============================================================

render_section(
    "Export current view",
    "Download the records included by the current dashboard filters.",
)

export_columns = [
    "academic_year",
    "opportunity_type",
    "course_name",
    "company_name",
    "profile",
    "financial_min",
    "financial_max",
    "financial_currency",
    "financial_period",
    "selection_date",
]

export_columns = [
    column
    for column in export_columns
    if column in filtered_df.columns
]

export_df = filtered_df[export_columns].copy()

export_df = export_df.rename(
    columns={
        "academic_year": "Academic year",
        "opportunity_type": "Opportunity type",
        "course_name": "Course",
        "company_name": "Company",
        "profile": "Profile",
        "financial_min": "Minimum financial value",
        "financial_max": "Maximum financial value",
        "financial_currency": "Currency",
        "financial_period": "Financial period",
        "selection_date": "Selection date",
    }
)

st.download_button(
    label="Download filtered data as CSV",
    data=export_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="placement_statistics_export.csv",
    mime="text/csv",
)


# ============================================================
# METHODOLOGY
# ============================================================

render_section(
    "Methodology and data notes",
    "How statistics are calculated and how to interpret the results.",
)

with st.expander("Read methodology"):
    st.markdown(
        """
        **Data inclusion**

        Only published datasets are included in public analytics.

        **Dataset version selection**

        The latest published version is selected independently for each
        academic year and dataset type. Older versions are excluded.

        **Opportunity counts**

        Counts represent records in the selected datasets and do not
        necessarily represent unique students placed.

        **Student counts**

        Student counts use distinct non-null student identifiers.

        **Company counts**

        Company counts use distinct non-null company identifiers.

        **Financial statistics**

        Financial summaries use `financial_max`. The dashboard does not
        assume all values represent annual CTC or monthly stipends.
        Currency and financial period should be verified before comparison.

        **Course and profile statistics**

        These summaries use the course and profile information recorded
        in the underlying data. Placeholder labels are excluded from
        the relevant charts and summary tables.

        **Industry domains**

        Domain classifications are inferred from profile text and are
        provisional. Unclassified profiles are excluded from the domain chart.

        **Gender and category**

        These distributions use records with reported gender and category
        values. They should not be interpreted as college-wide demographics.

        **Data completeness**

        Missing information, duplicate records, inconsistent labels, and
        differences in collection practices can affect the results.

        **Filter interpretation**

        Overall KPIs reflect the current filter selections. Selecting only
        reported courses excludes records without a reported course from
        the current filtered view.
        """
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div class="source-box">
        <strong>Placement Statistics &amp; Insights</strong><br>
        Shyam Lal College · University of Delhi<br><br>

        Analytics are generated from published datasets in the connected
        Turso database. Results depend on the completeness, consistency,
        and validation of the underlying source data.
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption(
    "Placement Cell analytics dashboard · "
    "Data refresh interval: 60 seconds"
)