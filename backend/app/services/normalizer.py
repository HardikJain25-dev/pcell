from app.services.column_mapper import map_columns


def normalize_columns(df):

    df = df.copy()

    df.columns = map_columns(df.columns)

    return df