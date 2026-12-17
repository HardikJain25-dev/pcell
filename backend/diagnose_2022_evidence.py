import pandas as pd

FILE = "data/raw/FINAL INTERNSHIP DATA 2022-2023.xlsx - STUDENT DETAILS.csv"

df = pd.read_csv(FILE, header=2)
df.columns = df.columns.str.strip()

evidence_mask = (
    df["COMPANY NAME"].notna()
    | df["STIPEND / PAY PACKAGE"].notna()
    | df["DATE OF SELECTION"].notna()
    | df["VERIFICATION LINK"].notna()
)

cols = [
    "S. NO",
    "NAME",
    "E-MAIL ID",
    "COURSE",
    "BATCH",
    "PROFILE",
    "COMPANY NAME",
    "NAME AND CONTACT DETAILS OF EMPLOYER",
    "STIPEND / PAY PACKAGE",
    "DATE OF CIRCULATION OF DRIVE",
    "DATE OF SELECTION",
    "VERIFICATION LINK",
]

cols = [c for c in cols if c in df.columns]

evidence = df.loc[evidence_mask, cols].copy()

print("\n2022-23 OPPORTUNITY EVIDENCE")
print("=" * 140)

pd.set_option("display.max_rows", 100)
pd.set_option("display.max_colwidth", 60)
pd.set_option("display.width", 220)

print(evidence.to_string(index=True))

print("\n\nSTIPEND VALUES")
print("=" * 80)

print(
    df.loc[
        df["STIPEND / PAY PACKAGE"].notna(),
        "STIPEND / PAY PACKAGE"
    ]
    .value_counts(dropna=False)
    .to_string()
)

print("\n\nCOMPANY VALUES")
print("=" * 80)

print(
    df.loc[
        df["COMPANY NAME"].notna(),
        "COMPANY NAME"
    ]
    .value_counts(dropna=False)
    .to_string()
)
