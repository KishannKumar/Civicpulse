
import json
from pathlib import Path

from .multimodal_classifier import MultimodalClassifier


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "datasets/images/samples"


def main():

    classifier = MultimodalClassifier()

    test_cases = [

        {
            "name": "Blocked drain",
            "image": "blocked_drain.jpg",
            "description":
                "Plastic rubbish is blocking the drain.",
            "expected": "blocked_drain"
        },

        {
            "name": "Flooding",
            "image": "flooding.jpg",
            "description":
                "The entire street is submerged in water.",
            "expected": "flooding"
        },

        {
            "name": "Pothole",
            "image": "pothole.jpg",
            "description":
                "There are deep water-filled holes in the road.",
            "expected": "pothole"
        },

        {
            "name": "Illegal dumping",
            "image": "illegal_dumping.jpg",
            "description":
                "Someone dumped household rubbish beside the road.",
            "expected": "illegal_dumping"
        },

        {
            "name": "Broken streetlight",
            "image": "streetlight_out.jpg",
            "description":
                "The streetlight fixture is broken.",
            "expected": "streetlight_out"
        },

        {
            "name": "Bad odour without photograph",
            "image": None,
            "description":
                "There is a terrible rotten smell near my house.",
            "expected": "bad_odour"
        },

        {
            "name": "Image only",
            "image": "pothole.jpg",
            "description": "",
            "expected": "pothole"
        },

        {
            "name": "Conflicting inputs",
            "image": "pothole.jpg",
            "description":
                "Someone dumped rubbish beside the road.",
            "expected": None,
            "expected_review": True
        }
    ]

    results = []
    correct = 0
    total = 0

    for case in test_cases:

        image_path = (
            SAMPLES / case["image"]
            if case["image"]
            else None
        )

        result = classifier.analyse(
            image_path=image_path,
            description=case["description"]
        )

        print("\n" + "=" * 60)

        print("Test:", case["name"])
        print("Expected:", case["expected"])
        print("Predicted:", result["category"])
        print("Decision:", result["decision_method"])

        print(
            "Review required:",
            result["review_required"]
        )

        if case["expected"] is not None:

            passed = (
                result["category"]
                == case["expected"]
            )

        else:

            passed = (
                result["review_required"]
                == case["expected_review"]
            )

        correct += int(passed)
        total += 1

        print("Result:", "PASS" if passed else "FAIL")

        print("\nDetected visual evidence:")

        for evidence in result["visual_evidence"]:

            if evidence["state"] == "present":

                print(
                    evidence["label"],
                    "| Score:",
                    evidence["score"]
                )

        embedding = result["text_embedding"]

        print(
            "Embedding dimension:",
            len(embedding) if embedding else 0
        )

        results.append({
            "test": case["name"],
            "passed": passed,
            **result
        })

    print("\n--- MULTIMODAL EVALUATION ---")

    print("Total tests:", total)
    print("Passed:", correct)
    print("Failed:", total - correct)

    output = (
        ROOT / "photo_ai/multimodal_results.json"
    )

    output.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("Results saved:", output)


if __name__ == "__main__":
    main()
