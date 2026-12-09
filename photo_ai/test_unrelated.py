
from pathlib import Path

from .classifier import analyse_complaint


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "datasets/images/samples"

images = [
    "unrelated_cat.jpg",
    "unrelated_food.jpg",
    "normal_road.jpg"
]

for filename in images:

    path = SAMPLES / filename

    if not path.exists():
        print("Missing:", filename)
        continue

    result = analyse_complaint(
        image_path=path
    )

    print("\nImage:", filename)
    print("Prediction:", result["category"])

    print(
        "Matching score:",
        result["image_prediction"]["matching_score"]
    )

    print(
        "Review required:",
        result["review_required"]
    )

descriptions = [
    "I bought a new laptop yesterday.",
    "The food at this restaurant is delicious.",
    "Everything is working normally."
]

for description in descriptions:

    result = analyse_complaint(
        description=description
    )

    print("\nDescription:", description)
    print("Prediction:", result["category"])

    print(
        "Matching score:",
        result["text_prediction"]["matching_score"]
    )

    print(
        "Review required:",
        result["review_required"]
    )
