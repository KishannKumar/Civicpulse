
import csv
import hashlib
from pathlib import Path

from PIL import Image
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "datasets/images/raw"
OUTPUT = ROOT / "datasets/images/processed"

CATEGORIES = [
    "blocked_drain",
    "flooding",
    "pothole",
    "illegal_dumping",
    "streetlight_out"
]

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

OUTPUT.mkdir(parents=True, exist_ok=True)

records = []
seen_hashes = set()

for category in CATEGORIES:

    folder = RAW / category
    images = []

    for path in sorted(folder.rglob("*")):

        if not path.is_file():
            continue

        if path.suffix.lower() not in EXTENSIONS:
            continue

        try:
            with Image.open(path) as img:
                img.verify()

            with Image.open(path) as img:
                if min(img.size) < 224:
                    continue

            digest = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            if digest in seen_hashes:
                continue

            seen_hashes.add(digest)
            images.append(path)

        except Exception as error:
            print("Skipping:", path, error)

    if len(images) < 10:
        raise ValueError(
            f"{category} needs at least 10 valid images"
        )

    train, remaining = train_test_split(
        images,
        test_size=0.30,
        random_state=42
    )

    validation, test = train_test_split(
        remaining,
        test_size=0.50,
        random_state=42
    )

    for split, files in [
        ("train", train),
        ("validation", validation),
        ("test", test)
    ]:
        for path in files:
            records.append({
                "image_path": path.relative_to(
                    ROOT
                ).as_posix(),
                "category": category,
                "split": split
            })

    print(f"\nCategory: {category}")
    print("Training:", len(train))
    print("Validation:", len(validation))
    print("Testing:", len(test))

manifest = OUTPUT / "dataset_manifest.csv"

with manifest.open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "image_path",
            "category",
            "split"
        ]
    )

    writer.writeheader()
    writer.writerows(records)

print("\n--- DATASET PREPARATION COMPLETE ---")

for split in ["train", "validation", "test"]:

    count = sum(
        row["split"] == split
        for row in records
    )

    print(split.capitalize(), ":", count)

print("Total images:", len(records))
print("Manifest saved:", manifest)
