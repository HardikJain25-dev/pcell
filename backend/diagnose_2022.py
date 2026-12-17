import pandas as pd

FILE = "data/raw/FINAL INTERNSHIP DATA 2022-2023.xlsx - STUDENT DETAILS.csv"

df = pd.read_csv(FILE, header=2)

print("\nCOLUMNS")
print("=" * 80)

for i, col in enumerate(df.columns):
    print(i, repr(col))

print("\nNON-NULL COUNTS")
print("=" * 80)

for col in df.columns:
    count = df[col].notna().sum()
    print(f"{col:50} {count}")

print("\nCOMPANY ROWS")
print("=" * 80)

company_col = "COMPANY NAME"

for i in df[df[company_col].notna()].index:

    start = max(0, i - 2)
    end = min(len(df) - 1, i + 5)

    print(f"\n--- Company starts around dataframe row {i} ---")

    cols = [
        "S. NO.",
        "NAME",
        "E-MAIL ID",
        "CONTACT NO.",
        "COURSE",
        "BATCH",
        "PROFILE",
        "COMPANY NAME",
        "NAME AND CONTACT DETAILS OF EMPLOYER",
        "STIPEND/PACKAGE",
        "DATE OF CIRCULATION OF DRIVE",
        "DATE OF SELECTION",
    ]

    available_cols = [c for c in cols if c in df.columns]

    print(
        df.loc[
            start:end,
            available_cols
        ].to_string(index=True)
    )
