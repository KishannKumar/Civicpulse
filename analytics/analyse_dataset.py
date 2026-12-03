
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

file_path = ROOT / "datasets/nyc/processed/nyc_311_clean.csv"

df = pd.read_csv(file_path)

# Convert dates
df["created_date"] = pd.to_datetime(
    df["created_date"], errors="coerce", utc=True
)

df["closed_date"] = pd.to_datetime(
    df["closed_date"], errors="coerce", utc=True
)

# 1. Date verification
print("\nDATE VERIFICATION")
print("Earliest date:", df["created_date"].min())
print("Latest date:", df["created_date"].max())
print("Missing dates:", df["created_date"].isna().sum())
print("First 10 dates:")
print(df["created_date"].head(10))

# 2. Top complaint categories
print("\nTOP COMPLAINT CATEGORIES")
print(df["complaint_type"].value_counts().head(10))

# 3. Location patterns
print("\nTOP ZIP CODES")
print(df["incident_zip"].value_counts().head(10))

# 4. Monthly complaint frequency
df["month"] = df["created_date"].dt.date

daily_frequency = df["month"].value_counts().sort_index()

print("\nDAILY COMPLAINT FREQUENCY:")
print(daily_frequency)

print("Total daily complaints:", daily_frequency.sum())

# 5. Resolution time
closed = df.dropna(
    subset=["closed_date", "created_date"]
).copy()

closed["resolution_days"] = (
    closed["closed_date"] - closed["created_date"]
).dt.total_seconds() / 86400

closed = closed[closed["resolution_days"] >= 0]

print("\nRESOLUTION TIME")
print("Average:", round(closed["resolution_days"].mean(), 2), "days")
print("Median:", round(closed["resolution_days"].median(), 2), "days")

# 6. Unresolved complaints
print("\nUNRESOLVED COMPLAINTS")
print(df["closed_date"].isna().sum())
print("\nRESOLVED COMPLAINTS")
print(df["closed_date"].notna().sum())
