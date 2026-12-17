from __future__ import annotations

import os
from typing import Any

import pandas as pd
import requests
import streamlit as st


# =========================================================
# CONFIGURATION
# =========================================================

# Set PLACEMENT_API_URL to your deployed API root when needed.
API_BASE_URL = os.getenv(
    "PLACEMENT_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

REQUEST_TIMEOUT = 120


st.set_page_config(
    page_title="Placement Cell | Dataset Admin",
    page_icon="📂",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# DESIGN SYSTEM
# =========================================================

st.markdown(
    """
    <style>
    /* =====================================================
       GLOBAL THEME
    ===================================================== */

    :root {
        color-scheme: light;
    }

    .stApp {
        background:
            radial-gradient(
                circle at 8% 0%,
                rgba(79, 70, 229, 0.08),
                transparent 28%
            ),
            radial-gradient(
                circle at 92% 8%,
                rgba(8, 145, 178, 0.07),
                transparent 25%
            ),
            #f5f6fa;

        color: #111827;
    }

    .block-container {
        max-width: 1450px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }

    /* =====================================================
       MAIN HEADINGS
    ===================================================== */

    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    .stApp h5,
    .stApp h6 {
        color: #111827 !important;
        opacity: 1 !important;
    }

    .stApp h1 {
        font-size: 2rem;
        font-weight: 750;
        letter-spacing: -0.035em;
    }

    .stApp h2 {
        font-size: 1.55rem;
        font-weight: 700;
        letter-spacing: -0.025em;
    }

    .stApp h3 {
        font-size: 1.15rem;
        font-weight: 650;
    }

    /* =====================================================
       BODY TEXT AND MARKDOWN
    ===================================================== */

    .stApp p,
    .stApp li,
    .stApp strong,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] strong {
        color: #1f2937;
    }

    .stApp label {
        color: #111827 !important;
        opacity: 1 !important;
    }

    /* Captions and helper text */

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    .muted {
        color: #64748b !important;
        opacity: 1 !important;
    }

    /* =====================================================
       HERO BANNER
    ===================================================== */

    .hero {
        padding: 30px 34px;
        margin-top: 20px;
        border-radius: 22px;

        background: linear-gradient(
            135deg,
            #111827 0%,
            #312e81 55%,
            #155e75 100%
        );

        color: #ffffff !important;
        margin-bottom: 24px;

        box-shadow:
            0 16px 40px rgba(17, 24, 39, 0.14);
    }

    .hero .eyebrow {
        color: #c7d2fe !important;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        opacity: 1;
    }

    .hero .hero-title {
        color: #ffffff !important;
        font-size: 36px;
        font-weight: 850;
        letter-spacing: -0.035em;
        line-height: 1.2;
        margin-top: 7px;
    }

    .hero .hero-sub {
        color: #e2e8f0 !important;
        font-size: 15px;
        line-height: 1.7;
        margin-top: 9px;
        opacity: 1;
    }

    /* =====================================================
       CONTENT PANELS
    ===================================================== */

    .panel {
        background: #ffffff;
        border: 1px solid #e1e5ee;
        border-radius: 18px;
        padding: 22px 24px;

        box-shadow:
            0 8px 24px rgba(15, 23, 42, 0.035);

        margin-bottom: 16px;
    }

    /* =====================================================
       SIDEBAR
    ===================================================== */

    [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e1e5ee;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #111827 !important;
        opacity: 1 !important;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #1f2937 !important;
        opacity: 1 !important;
    }

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #64748b !important;
    }

    /* Sidebar radio options */

    [data-testid="stSidebar"] [role="radiogroup"] label {
        color: #1f2937 !important;
    }

    /* =====================================================
       INPUTS AND SELECT BOXES
    ===================================================== */

    .stTextInput label,
    .stNumberInput label,
    .stSelectbox label,
    .stFileUploader label,
    .stCheckbox label,
    .stRadio label {
        color: #111827 !important;
        font-weight: 600;
        opacity: 1 !important;
    }

    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea {
        color: #111827 !important;
        background-color: #ffffff !important;
        border-color: #d1d5db !important;
        caret-color: #4f46e5;
    }

    .stTextInput input::placeholder,
    .stNumberInput input::placeholder,
    .stTextArea textarea::placeholder {
        color: #9ca3af !important;
        opacity: 1 !important;
    }

    /* Select box */

    [data-baseweb="select"] > div {
        background-color: #ffffff !important;
        border-color: #d1d5db !important;
    }

    [data-baseweb="select"] *,
    [role="listbox"] *,
    [role="option"] {
        color: #111827;
    }

    /* File uploader */

    [data-testid="stFileUploader"] {
        background: white;
        border-radius: 12px;
    }

    [data-testid="stFileUploader"] section {
        border-color: #cbd5e1;
        background: #ffffff;
    }

    [data-testid="stFileUploader"] section * {
        color: #374151;
    }

    /* =====================================================
       BUTTONS
    ===================================================== */

    .stButton button,
    .stFormSubmitButton button {
        border-radius: 10px;
        font-weight: 600;
        transition:
            background-color 0.2s ease,
            border-color 0.2s ease,
            box-shadow 0.2s ease;
    }

    .stButton button[kind="primary"],
    .stFormSubmitButton button[kind="primary"] {
        background: #4f46e5 !important;
        color: #ffffff !important;
        border: 1px solid #4f46e5 !important;
    }

    .stButton button[kind="primary"]:hover,
    .stFormSubmitButton button[kind="primary"]:hover {
        background: #4338ca !important;
        border-color: #4338ca !important;
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.18);
    }

    .stButton button[kind="secondary"],
    .stFormSubmitButton button[kind="secondary"] {
        background: #ffffff;
        color: #374151 !important;
        border: 1px solid #d1d5db;
    }

    /* =====================================================
       DATAFRAMES AND TABLES
    ===================================================== */

    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
        background: #ffffff;
        border: 1px solid #e1e5ee;
        border-radius: 12px;
        overflow: hidden;
    }

    /* =====================================================
       EXPANDERS
    ===================================================== */

    [data-testid="stExpander"] {
        background: #ffffff;
        border: 1px solid #e1e5ee;
        border-radius: 12px;
        overflow: hidden;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary p {
        color: #111827 !important;
    }

    /* =====================================================
       ALERTS
    ===================================================== */

    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    /* =====================================================
       CODE AND JSON OUTPUT
    ===================================================== */

    [data-testid="stJson"],
    [data-testid="stCode"] {
        border-radius: 10px;
    }

    /* =====================================================
       DIVIDERS
    ===================================================== */

    hr {
        border-color: #e1e5ee !important;
    }

    /* =====================================================
       RESPONSIVE LAYOUT
    ===================================================== */

    @media (max-width: 768px) {
        .block-container {
            padding: 1.25rem 1rem 3rem;
        }

        .hero {
            padding: 24px 20px;
            border-radius: 16px;
        }

        .hero .hero-title {
            font-size: 28px;
        }

        .hero .hero-sub {
            font-size: 14px;
        }

        .stApp h1 {
            font-size: 1.7rem;
        }

        .stApp h2 {
            font-size: 1.35rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# HERO
# =========================================================

st.markdown(
    """
    <div class="hero">
        <div class="eyebrow">
            SHYAM LAL COLLEGE · UNIVERSITY OF DELHI
        </div>
        <div class="hero-title">
            Dataset Administration
        </div>
        <div class="hero-sub">
            Upload, validate, import and publish placement-cell datasets
            through the existing backend API.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# API HELPERS
# =========================================================

def api_request(
    method: str,
    path: str,
    **kwargs: Any,
) -> Any:
    """Call the FastAPI service and provide useful API errors."""

    url = f"{API_BASE_URL}{path}"

    try:
        response = requests.request(
            method,
            url,
            timeout=REQUEST_TIMEOUT,
            **kwargs,
        )

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Could not reach the backend at {API_BASE_URL}. "
            "Check that FastAPI is running and PLACEMENT_API_URL "
            "is correct. "
            f"Details: {exc}"
        ) from exc

    if not response.ok:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text[:1500]

        raise RuntimeError(
            f"API returned HTTP {response.status_code}: {detail}"
        )

    if not response.content:
        return {}

    try:
        return response.json()
    except ValueError:
        return {"message": response.text}


def show_error(exc: Exception) -> None:
    st.error(str(exc))


def load_years() -> list[dict[str, Any]]:
    payload = api_request(
        "GET",
        "/api/admin/academic-years",
    )

    return payload.get("academic_years", [])


def load_datasets(
    year_id: int | None = None,
) -> list[dict[str, Any]]:
    params = (
        {"academic_year_id": year_id}
        if year_id is not None
        else None
    )

    payload = api_request(
        "GET",
        "/api/admin/datasets",
        params=params,
    )

    return payload.get("datasets", [])


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:
    st.markdown("### Admin workspace")

    st.caption(f"Backend API: `{API_BASE_URL}`")

    st.divider()

    page = st.radio(
        "Workspace",
        [
            "Upload dataset",
            "Manage datasets",
            "Academic years",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    if st.button(
        "↻ Refresh data",
        use_container_width=True,
    ):
        st.cache_data.clear()
        st.rerun()


# =========================================================
# UPLOAD DATASET
# =========================================================

if page == "Upload dataset":

    st.subheader("Upload a source dataset")

    st.markdown(
        """
        Upload the original CSV or Excel file. The backend
        performs validation and records the dataset version.

        Import and publish are separate actions so you can
        review validation before making data public.
        """
    )

    try:
        years = load_years()

    except Exception as exc:
        show_error(exc)
        st.stop()

    if not years:
        st.warning(
            "No academic years are configured yet. "
            "Create an academic year first."
        )
        st.stop()

    year_labels = {
        (
            f"{year['year_label']} · "
            f"{year['status']} "
            f"(ID {year['id']})"
        ): year
        for year in years
    }

    with st.form(
        "dataset_upload_form",
        clear_on_submit=False,
    ):

        chosen_label = st.selectbox(
            "Academic year",
            list(year_labels.keys()),
        )

        dataset_type = st.selectbox(
            "Dataset type",
            [
                "placement",
                "internship",
                "student_detail",
                "combined",
            ],
            format_func=lambda value: {
                "placement": "Placement — student outcomes",
                "internship": "Internship — student outcomes",
                "student_detail": "Student details",
                "combined": "Combined student dataset",
            }[value],
            help=(
                "These are the dataset types currently "
                "accepted by the backend API."
            ),
        )

        uploaded_file = st.file_uploader(
            "Choose CSV or Excel file",
            type=["csv", "xlsx", "xls"],
            help=(
                "Accepted formats: .csv, .xlsx and .xls"
            ),
        )

        uploaded_by = st.text_input(
            "Uploaded by (optional)",
            placeholder="e.g. Placement Cell Admin",
        )

        submitted = st.form_submit_button(
            "Upload and validate",
            type="primary",
            use_container_width=True,
        )

    # -----------------------------------------------------
    # LOCAL FILE PREVIEW
    # -----------------------------------------------------

    if uploaded_file is not None:

        st.markdown("#### Local file preview")

        st.caption(
            f"File: {uploaded_file.name} · "
            f"Size: {uploaded_file.size:,} bytes"
        )

        try:
            uploaded_file.seek(0)

            if uploaded_file.name.lower().endswith(".csv"):

                preview_df = pd.read_csv(
                    uploaded_file,
                    dtype=str,
                    nrows=15,
                    encoding_errors="replace",
                )

            else:
                preview_df = pd.read_excel(
                    uploaded_file,
                    dtype=str,
                    nrows=15,
                )

            st.dataframe(
                preview_df,
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                "Preview only: first 15 rows. "
                "The backend performs its own validation."
            )

        except Exception as exc:
            st.warning(
                "Could not render a local preview: "
                f"{exc}. You can still submit the file "
                "for backend validation."
            )

        finally:
            uploaded_file.seek(0)

    # -----------------------------------------------------
    # UPLOAD AND VALIDATE
    # -----------------------------------------------------

    if submitted:

        if uploaded_file is None:

            st.warning("Choose a file before uploading.")

        else:

            selected_year = year_labels[chosen_label]

            try:
                with st.spinner(
                    "Uploading file and running backend validation…"
                ):

                    uploaded_file.seek(0)

                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            (
                                uploaded_file.type
                                or "application/octet-stream"
                            ),
                        )
                    }

                    params = {
                        "academic_year_id": selected_year["id"],
                        "dataset_type": dataset_type,
                    }

                    if uploaded_by.strip():
                        st.info(
                            "The current API does not accept "
                            "an uploaded_by field; it will use "
                            "its backend default."
                        )

                    result = api_request(
                        "POST",
                        "/api/admin/datasets/upload",
                        params=params,
                        files=files,
                    )

                st.success(
                    result.get(
                        "message",
                        "Upload processed.",
                    )
                )

                dataset = result.get("dataset")

                if dataset:
                    st.json(dataset)

                with st.expander(
                    "Full validation response",
                    expanded=True,
                ):
                    st.json(result)

                st.info(
                    "Next: open Manage datasets to inspect "
                    "the validation report, then import and "
                    "publish if permitted."
                )

            except Exception as exc:
                show_error(exc)


# =========================================================
# MANAGE DATASETS
# =========================================================

elif page == "Manage datasets":

    st.subheader("Dataset registry")

    st.caption(
        "Review status, validation reports, and "
        "import/publish actions. Actions are sent to "
        "the backend API."
    )

    try:
        years = load_years()

        year_filter_options: dict[str, int | None] = {
            "All academic years": None
        }

        year_filter_options.update(
            {
                year["year_label"]: year["id"]
                for year in years
            }
        )

        chosen_filter = st.selectbox(
            "Filter academic year",
            list(year_filter_options.keys()),
        )

        datasets = load_datasets(
            year_filter_options[chosen_filter]
        )

    except Exception as exc:
        show_error(exc)
        st.stop()

    if not datasets:

        st.info("No datasets found for this filter.")

    else:

        # -------------------------------------------------
        # DATASET TABLE
        # -------------------------------------------------

        display_rows = []

        for item in datasets:
            display_rows.append(
                {
                    "ID": item.get("id"),
                    "Academic year": item.get("academic_year"),
                    "Type": item.get("dataset_type"),
                    "Version": item.get("version"),
                    "File": item.get("source_filename"),
                    "Rows": item.get("row_count"),
                    "Status": item.get("status"),
                    "Imported": (
                        "Yes"
                        if item.get("imported")
                        else "No"
                    ),
                    "Imported opportunities": (
                        item.get("imported_opportunities", 0)
                    ),
                    "Uploaded": item.get("uploaded_at"),
                    "Published": item.get("published_at"),
                }
            )

        st.dataframe(
            pd.DataFrame(display_rows),
            use_container_width=True,
            hide_index=True,
        )

        # -------------------------------------------------
        # DATASET ACTIONS
        # -------------------------------------------------

        st.markdown("#### Dataset actions")

        ids = [
            item["id"]
            for item in datasets
        ]

        selected_id = st.selectbox(
            "Select dataset",
            ids,
            format_func=lambda value: next(
                (
                    f"#{item['id']} · "
                    f"{item.get('academic_year')} · "
                    f"{item.get('dataset_type')} · "
                    f"{item.get('source_filename')} · "
                    f"{item.get('status')}"
                )
                for item in datasets
                if item["id"] == value
            ),
        )

        selected = next(
            item
            for item in datasets
            if item["id"] == selected_id
        )

        # -------------------------------------------------
        # DETAILS AND VALIDATION REPORT
        # -------------------------------------------------

        try:
            details = api_request(
                "GET",
                f"/api/admin/datasets/{selected_id}",
            )

            with st.expander(
                "Dataset details and validation report",
                expanded=True,
            ):
                st.json(details)

        except Exception as exc:
            st.warning(
                "Could not load detailed validation report: "
                f"{exc}"
            )

        # -------------------------------------------------
        # IMPORT, PUBLISH, DELETE
        # -------------------------------------------------

        col1, col2, col3 = st.columns(3)

        with col1:

            if st.button(
                "Import selected dataset",
                type="primary",
                use_container_width=True,
            ):

                try:
                    with st.spinner(
                        "Importing validated data into Turso…"
                    ):

                        result = api_request(
                            "POST",
                            (
                                f"/api/admin/datasets/"
                                f"{selected_id}/import"
                            ),
                        )

                    st.success(
                        result.get(
                            "message",
                            "Import completed.",
                        )
                    )

                    st.json(result)

                    st.cache_data.clear()
                    st.rerun()

                except Exception as exc:
                    show_error(exc)

        with col2:

            if st.button(
                "Publish selected dataset",
                use_container_width=True,
            ):

                try:
                    with st.spinner("Publishing dataset…"):

                        result = api_request(
                            "POST",
                            (
                                f"/api/admin/datasets/"
                                f"{selected_id}/publish"
                            ),
                        )

                    st.success(
                        result.get(
                            "message",
                            "Publish completed.",
                        )
                    )

                    st.json(result)

                    st.cache_data.clear()
                    st.rerun()

                except Exception as exc:
                    show_error(exc)

        with col3:

            if st.button(
                "Delete failed dataset",
                use_container_width=True,
            ):

                st.session_state[
                    "confirm_delete_dataset_id"
                ] = selected_id

        # -------------------------------------------------
        # DELETE CONFIRMATION
        # -------------------------------------------------

        if (
            st.session_state.get(
                "confirm_delete_dataset_id"
            )
            == selected_id
        ):

            st.warning(
                "Deletion is only allowed by the API "
                "for failed, unpublished datasets."
            )

            confirm = st.checkbox(
                f"Confirm deletion of dataset #{selected_id}",
                key=f"confirm_delete_{selected_id}",
            )

            if st.button(
                "Confirm delete",
                type="secondary",
                disabled=not confirm,
            ):

                try:
                    result = api_request(
                        "DELETE",
                        (
                            f"/api/admin/datasets/"
                            f"{selected_id}"
                        ),
                    )

                    st.success(
                        result.get(
                            "message",
                            "Dataset deleted.",
                        )
                    )

                    st.session_state.pop(
                        "confirm_delete_dataset_id",
                        None,
                    )

                    st.cache_data.clear()
                    st.rerun()

                except Exception as exc:
                    show_error(exc)


# =========================================================
# ACADEMIC YEARS
# =========================================================

else:

    st.subheader("Academic year management")

    try:
        years = load_years()

        if years:

            st.dataframe(
                pd.DataFrame(years),
                use_container_width=True,
                hide_index=True,
            )

        else:
            st.info("No academic years configured.")

    except Exception as exc:
        show_error(exc)
        st.stop()

    # -----------------------------------------------------
    # CREATE ACADEMIC YEAR
    # -----------------------------------------------------

    st.markdown("#### Add academic year")

    with st.form("create_academic_year_form"):

        label = st.text_input(
            "Year label",
            placeholder="2026-27",
        )

        c1, c2 = st.columns(2)

        with c1:
            start_year = st.number_input(
                "Start year",
                min_value=2000,
                max_value=2200,
                value=2026,
                step=1,
            )

        with c2:
            end_year = st.number_input(
                "End year",
                min_value=2001,
                max_value=2201,
                value=2027,
                step=1,
            )

        create = st.form_submit_button(
            "Create academic year",
            type="primary",
        )

    if create:

        if not label.strip():

            st.warning("Enter a year label.")

        elif int(end_year) != int(start_year) + 1:

            st.warning(
                "End year must be exactly one greater "
                "than start year."
            )

        else:

            try:
                result = api_request(
                    "POST",
                    "/api/admin/academic-years",
                    params={
                        "year_label": label.strip(),
                        "start_year": int(start_year),
                        "end_year": int(end_year),
                    },
                )

                st.success("Academic year created.")

                st.json(result)

                st.cache_data.clear()
                st.rerun()

            except Exception as exc:
                show_error(exc)


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "Internal admin utility · Uses the existing FastAPI "
    "endpoints. Keep the API private or add authentication "
    "before exposing it publicly."
)