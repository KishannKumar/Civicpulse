
from pathlib import Path
import json

from .integration import (
    analyse_complaint,
    embed_text,
    extract_visual_evidence
)


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "datasets/images/samples"


def main():

    print("\n--- TEST 1: COMPLAINT ANALYSIS ---")

    result = analyse_complaint(
        image_path=SAMPLES / "pothole.jpg",
        description=(
            "There is a deep water-filled "
            "pothole on the road."
        )
    )

    assert result["category"] == "pothole"
    assert len(result["text_embedding"]) == 384
    assert len(result["visual_evidence"]) > 0

    print("Category:", result["category"])
    print("Decision:", result["decision_method"])
    print("Review required:", result["review_required"])

    print("TEST 1: PASS")


    print("\n--- TEST 2: TEXT EMBEDDING ---")

    embedding = embed_text(
        "The roadside drain is blocked with rubbish."
    )

    assert len(embedding) == 384

    print("Embedding dimensions:", len(embedding))
    print("TEST 2: PASS")


    print("\n--- TEST 3: VISUAL EVIDENCE ---")

    evidence = extract_visual_evidence(
        SAMPLES / "blocked_drain.jpg",
        "blocked_drain"
    )

    assert len(evidence["observations"]) > 0

    for item in evidence["observations"]:
        print(
            item["label"],
            item["score"],
            item["state"]
        )

    print("TEST 3: PASS")


    print("\n--- TEST 4: TEXT-ONLY COMPLAINT ---")

    odour = analyse_complaint(
        description=(
            "There is a terrible rotten smell "
            "near my house."
        )
    )

    assert odour["category"] == "bad_odour"
    assert odour["visual_evidence"] == []

    print("Category:", odour["category"])
    print("TEST 4: PASS")


    print("\n--- TEST 5: EMPTY INPUT ---")

    try:

        analyse_complaint()

    except ValueError:

        print("Empty input rejected correctly.")
        print("TEST 5: PASS")

    else:

        raise AssertionError(
            "Empty input should be rejected."
        )


    print("\n--- TEST 6: CONFLICTING INPUT ---")

    conflict = analyse_complaint(
        image_path=SAMPLES / "pothole.jpg",
        description=(
            "Someone dumped rubbish beside the road."
        )
    )

    assert conflict["review_required"] is True

    print("Category:", conflict["category"])
    print("Review reasons:", conflict["review_reasons"])
    print("TEST 6: PASS")


    # Verify that results can be converted to JSON.

    output = ROOT / "photo_ai/integration_demo.json"

    output.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    print("\n--- INTEGRATION TEST COMPLETE ---")
    print("All 6 tests passed.")
    print("Demo output saved:", output)


if __name__ == "__main__":
    main()
