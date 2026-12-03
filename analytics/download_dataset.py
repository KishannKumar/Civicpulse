import requests
import pandas as pd
from pathlib import Path

# Project root folder
BASE_DIR = Path(__file__).resolve().parents[1]

# Save location
OUTPUT_DIR = BASE_DIR / "datasets" / "nyc" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "nyc_311_raw.csv"

# NYC Open Data API
URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"

# Columns to download
columns = [
    "unique_key",
    "created_date",
    "closed_date",
    "complaint_type",
    "descriptor",
    "borough",
    "incident_zip",
    "latitude",
    "longitude",
    "status",
    "resolution_description",
    "council_district"
]

params = {
    "$select": ",".join(columns),
    "$where": (
        "borough = 'BROOKLYN' "
        "AND latitude IS NOT NULL "
        "AND longitude IS NOT NULL"
    ),
    "$order": "created_date DESC",
    "$limit": 2000
}

print("Downloading NYC 311 dataset...")

response = requests.get(
    URL,
    params=params,
    timeout=60
)

response.raise_for_status()

data = response.json()

df = pd.DataFrame(data)

df.to_csv(OUTPUT_FILE, index=False)

print("Download completed!")
print("Total records:", len(df))
print("Saved to:", OUTPUT_FILE)