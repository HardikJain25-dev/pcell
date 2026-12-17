import pandas as pd


def profile_dataframe(df: pd.DataFrame) -> dict:
    profile = {
        "rows": len(df),
        "columns": len(df.columns),
        "column_details": {},
    }

    for column in df.columns:

        series = df[column]

        non_null = series.dropna()

        profile["column_details"][column] = {
            "dtype": str(series.dtype),
            "total": len(series),
            "non_null": int(series.notna().sum()),
            "missing": int(series.isna().sum()),
            "unique": int(series.nunique(dropna=True)),
            "sample_values": [
                str(value)
                for value in non_null.drop_duplicates().head(10)
            ],
        }

    return profile