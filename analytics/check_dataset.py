import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

FILE_PATH = (
    BASE_DIR
    / "datasets"
    / "nyc"
    / "raw"
    / "nyc_311_raw.csv"
)

df = pd.read_csv(FILE_PATH)

print("\n========== DATASET INFORMATION ==========")

# Dataset size
print("\nDataset size:")
print(df.shape)

# Column names
print("\nColumns:")
print(df.columns.tolist())

# Data types
print("\nData types:")
print(df.dtypes)

# Missing values
print("\nMissing values:")
print(df.isnull().sum())

# Duplicate records
print("\nDuplicate records:")
print(df.duplicated().sum())

# Duplicate complaint IDs
print("\nDuplicate complaint IDs:")
print(df["unique_key"].duplicated().sum())

# Borough distribution
print("\nBorough distribution:")
print(df["borough"].value_counts())

# Top complaint categories
print("\nTop complaint categories:")
print(df["complaint_type"].value_counts().head(10))