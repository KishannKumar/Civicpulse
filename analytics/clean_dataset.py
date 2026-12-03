import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_FILE = (
    BASE_DIR
    / "datasets"
    / "nyc"
    / "raw"
    / "nyc_311_raw.csv"
)

OUTPUT_DIR = BASE_DIR / "datasets" / "nyc" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "nyc_311_clean.csv"

# Read original dataset
df = pd.read_csv(RAW_FILE)

print("Original records:", len(df))

# Remove duplicate complaint IDs
df = df.drop_duplicates(subset="unique_key")

# Convert coordinates to numbers
df["latitude"] = pd.to_numeric(
    df["latitude"], errors="coerce"
)

df["longitude"] = pd.to_numeric(
    df["longitude"], errors="coerce"
)

# Remove records without coordinates
df = df.dropna(subset=["latitude", "longitude"])

# Keep coordinates within broad NYC bounds
df = df[
    df["latitude"].between(40.4, 41.0)
    & df["longitude"].between(-74.3, -73.6)
]

# Convert dates
df["created_date"] = pd.to_datetime(
    df["created_date"], errors="coerce", utc=True
)

df["closed_date"] = pd.to_datetime(
    df["closed_date"], errors="coerce", utc=True
)

# Remove records without valid creation dates
df = df.dropna(subset=["created_date"])

# Keep Brooklyn complaints
df = df[
    df["borough"].str.upper() == "BROOKLYN"
]

# Remove empty complaint types
df = df.dropna(subset=["complaint_type"])

df = df[
    df["complaint_type"].astype(str).str.strip() != ""
]

# Save cleaned dataset
df.to_csv(OUTPUT_FILE, index=False)

print("\nCleaning completed!")
print("Clean records:", len(df))
print("Saved to:", OUTPUT_FILE)