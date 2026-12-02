
from pathlib import Path
import hashlib

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

DATASET = ROOT / "datasets/images/raw"

CATEGORIES = [
    "blocked_drain",
    "flooding",
    "pothole",
    "illegal_dumping",
    "streetlight_out"
]

EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp"
}

seen_hashes = {}

total_valid = 0
total_invalid = 0
total_duplicates = 0

print("--- DATASET INSPECTION ---")

for category in CATEGORIES:

    folder = DATASET / category

    valid = 0
    invalid = 0
    duplicates = 0

    for path in sorted(folder.rglob("*")):

        if not path.is_file():
            continue

        if path.suffix.lower() not in EXTENSIONS:
            continue

        try:

            with Image.open(path) as image:
                image.verify()

            with Image.open(path) as image:
                width, height = image.size

            if width < 224 or height < 224:

                print("Low resolution:", path.name)

                invalid += 1
                continue

            file_hash = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            if file_hash in seen_hashes:

                print("Duplicate:", path)
                print("Original:", seen_hashes[file_hash])

                duplicates += 1
                continue

            seen_hashes[file_hash] = path

            valid += 1

        except Exception as error:

            print("Invalid image:", path.name)
            print("Reason:", error)

            invalid += 1

    total_valid += valid
    total_invalid += invalid
    total_duplicates += duplicates

    print("\nCategory:", category)
    print("Valid images:", valid)
    print("Invalid images:", invalid)
    print("Duplicates:", duplicates)

print("\n--- DATASET SUMMARY ---")

print("Total valid images:", total_valid)
print("Total invalid images:", total_invalid)
print("Total duplicates:", total_duplicates)
print("Target images: 500")

print(
    f"Collection progress: "
    f"{total_valid / 500 * 100:.2f}%"
)
