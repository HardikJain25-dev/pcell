import re


COLUMN_ALIASES = {
    "s_no": {
        "s no",
        "s. no.",
        "serial no",
        "serial number",
        "sr no",
        "sr. no.",
    },

    "name": {
        "name",
        "student name",
        "student_name",
    },

    "email": {
        "email",
        "e-mail",
        "e-mail id",
        "email id",
        "email address",
    },

    "contact_no": {
        "contact",
        "contact no",
        "contact no.",
        "mobile",
        "mobile no",
        "phone",
        "phone number",
    },

    "roll_no": {
        "roll no",
        "roll no.",
        "roll number",
        "roll_number",
        "university roll no",
    },

    "gender": {
        "gender",
        "sex",
    },

    "category": {
        "category",
        "reservation category",
    },

    "course": {
        "course",
        "programme",
        "program",
        "degree",
    },

    "batch": {
        "batch",
        "academic batch",
        "session",
    },

    "profile": {
        "profile",
        "job profile",
        "designation",
        "role",
    },

    "company_name": {
        "company",
        "company name",
        "organization",
        "organisation",
        "employer",
    },

   "stipend_package": {
    "stipend",
    "package",
    "stipend/package",
    "stipend / package",
    "stipend pay package",
    "stipend / pay package",
    "stipend package",
    "pay package",
    "ctc",
    "salary",
},

    "date_of_selection": {
        "date of selection",
        "selection date",
        "date selected",
    },

    "ip_type": {
        "i/p",
        "ip",
        "internship/placement",
        "type",
    },
}


def clean_column_name(column: str) -> str:
    column = str(column).strip().lower()

    column = re.sub(r"[^a-z0-9]+", " ", column)

    return " ".join(column.split())


def map_column(column: str) -> str:

    cleaned = clean_column_name(column)

    for canonical, aliases in COLUMN_ALIASES.items():

        normalized_aliases = {
            clean_column_name(alias)
            for alias in aliases
        }

        if cleaned in normalized_aliases:
            return canonical

    return cleaned.replace(" ", "_")


def map_columns(columns):

    return [map_column(column) for column in columns]