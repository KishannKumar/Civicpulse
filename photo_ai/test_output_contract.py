
import json
from pathlib import Path

from .classifier import analyse_complaint
from .output_adapter import validate_output


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "datasets/images/samples"


def main():

    cases = [
        {
            "name": "Image and text",
            "image": SAMPLES / "pothole.jpg",
            "description": "A deep pothole on the road."
        },
        {
            "name": "Text only",
            "image": None,
            "description": "There is a terrible sewage smell."
        },
        {
            "name": "Image only",
            "image": SAMPLES / "blocked_drain.jpg",
            "description": ""
        },
        {
            "name": "Unrelated description",
            "image": None,
            "description": "I bought a laptop yesterday."
        }
    ]

    results = []

    for case in cases:

        result = analyse_complaint(
            image_path=case["image"],
            description=case["description"]
        )

        assert validate_output(result)

        # Check strict JSON compatibility.
        json.dumps(result, allow_nan=False)

        payload = result["root_cause_evidence"]

        if case["image"] is None:
            assert payload is None

        if payload is not None:

            assert "observations" in payload
            assert "category_predictions" in payload

        print("\nTest:", case["name"])
        print("Category:", result["category"])
        print("Accepted:", result["accepted"])
        print("Review:", result["review_required"])
        print("Output contract: PASS")

        results.append({
            "test": case["name"],
            **result
        })

    output = ROOT / "photo_ai/contract_demo.json"

    output.write_text(
        json.dumps(
            results,
            indent=4,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print("\nAll 4 output contract tests passed.")
    print("Results saved:", output)


if __name__ == "__main__":
    main()

