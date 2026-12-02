
import json
from pathlib import Path

from photo_ai.visual_evidence import VisualEvidenceExtractor

ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "datasets/images/samples"

extractor = VisualEvidenceExtractor(
    threshold=0.65
)

categories = [
    "blocked_drain",
    "flooding",
    "pothole",
    "illegal_dumping",
    "streetlight_out"
]

all_results = []

for category in categories:

    image_path = SAMPLES / f"{category}.jpg"

    if not image_path.exists():
        print(f"Skipping missing image: {image_path.name}")
        continue

    print("\n" + "=" * 50)
    print("Image:", image_path.name)
    print("Complaint category:", category)

    result = extractor.analyze(
        image_path,
        category
    )

    all_results.append({
        "image": image_path.name,
        **result
    })

    print("\nVisual evidence:")

    for item in result["observations"]:

        print(
            f"{item['label']}: "
            f"{item['score'] * 100:.2f}% "
            f"({item['state']})"
        )

output_path = ROOT / "photo_ai/visual_evidence_results.json"

output_path.write_text(
    json.dumps(all_results, indent=4),
    encoding="utf-8"
)

print("\nResults saved to:", output_path)
