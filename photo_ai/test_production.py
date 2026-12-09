
import json
from pathlib import Path

from .classifier import (
    analyse_complaint,
    embed_text,
    extract_visual_evidence
)


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "datasets/images/samples"


def main():

    print("--- PRODUCTION AI TEST ---")

    result = analyse_complaint(
        image_path=SAMPLES / "pothole.jpg",
        description=(
            "There are deep water-filled "
            "potholes on the road."
        )
    )

    print("\nCategory:", result["category"])

    print(
        "Decision:",
        result["decision_method"]
    )

    print(
        "Review required:",
        result["review_required"]
    )

    print("\nVisual evidence:")

    for item in result["visual_evidence"]:

        if item["state"] == "present":

            print(
                item["label"],
                "| Score:",
                item["score"]
            )

    print(
        "\nEmbedding dimensions:",
        len(result["text_embedding"])
    )

    assert result["category"] == "pothole"
    assert len(result["text_embedding"]) == 384
    assert len(result["visual_evidence"]) > 0

    print("\nComplaint analysis: PASS")

    embedding = embed_text(
        "The roadside drain is blocked."
    )

    assert len(embedding) == 384

    print("Text embedding: PASS")

    evidence = extract_visual_evidence(
        SAMPLES / "blocked_drain.jpg",
        "blocked_drain"
    )

    assert len(evidence["observations"]) > 0

    print("Visual evidence extraction: PASS")

    output = ROOT / "photo_ai/production_demo.json"

    output.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    print("\nAll production tests passed.")
    print("Output saved:", output)


if __name__ == "__main__":
    main()
