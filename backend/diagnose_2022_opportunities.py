import pandas as pd

FILE = "data/raw/FINAL INTERNSHIP DATA 2022-2023.xlsx - STUDENT DETAILS.csv"

df = pd.read_csv(FILE, header=2)

# Strip whitespace from column names
df.columns = df.columns.str.strip()

important = [
    "S. NO",
    "NAME",
    "E-MAIL ID",
    "CONTACT NO.",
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

important = [c for c in important if c in df.columns]

mask = (
    df["COMPANY NAME"].notna()
    | df["STIPEND / PAY PACKAGE"].notna()
    | df["DATE OF SELECTION"].notna()
    | df["VERIFICATION LINK"].notna()
)

result = df.loc[mask, important].copy()

print("\nROWS WITH OPPORTUNITY-RELATED INFORMATION")
print("=" * 120)

print(f"Total rows: {len(result)}")

print(result.to_string(index=True))

print("\n\nFIELD COMBINATIONS")
print("=" * 80)

print(
    pd.DataFrame({
        "company": df["COMPANY NAME"].notna(),
        "stipend": df["STIPEND / PAY PACKAGE"].notna(),
        "selection_date": df["DATE OF SELECTION"].notna(),
        "verification": df["VERIFICATION LINK"].notna(),
    })
    .value_counts()
    .to_string()
)
