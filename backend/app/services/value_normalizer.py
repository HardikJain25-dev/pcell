import pandas as pd


def normalize_gender(value):

    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    mapping = {
        "male": "Male",
        "m": "Male",
        "female": "Female",
        "f": "Female",
    }

    return mapping.get(value, str(value).strip())


def normalize_category(value):

    if pd.isna(value):
        return None

    value = str(value).strip()

    mapping = {
        "unreserved": "Unreserved",
        "general": "Unreserved",
        "gen": "Unreserved",
        "obc": "OBC",
        "sc": "SC",
        "st": "ST",
        "ews": "EWS",
    }

    return mapping.get(value.lower(), value)


def normalize_ip_type(value):

    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    if "intern" in value:
        return "Internship"

    if "placement" in value:
        return "Placement"

    return str(value).strip()


def normalize_values(df):

    df = df.copy()

    if "gender" in df.columns:
        df["gender"] = df["gender"].map(normalize_gender)

    if "category" in df.columns:
        df["category"] = df["category"].map(normalize_category)

    if "ip_type" in df.columns:
        df["ip_type"] = df["ip_type"].map(normalize_ip_type)

    return df