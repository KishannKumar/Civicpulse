
from pathlib import Path

from .classifier import (
    analyse_complaint,
    embed_text
)


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = ROOT / "datasets/images/samples"


def main():

    passed = 0
    failed = 0

    def check(name, condition):

        nonlocal passed, failed

        if condition:
            passed += 1
            print(name, ": PASS")
        else:
            failed += 1
            print(name, ": FAIL")

    def check_rejected(name, function, errors):

        try:
            function()
        except errors:
            check(name, True)
        else:
            check(name, False)

    print("--- EDGE CASE TESTING ---")

    check_rejected(
        "Empty complaint",
        lambda: analyse_complaint(),
        ValueError
    )

    check_rejected(
        "Whitespace-only description",
        lambda: analyse_complaint(
            description="     "
        ),
        ValueError
    )

    check_rejected(
        "Empty embedding input",
        lambda: embed_text(""),
        ValueError
    )

    check_rejected(
        "Nonexistent image",
        lambda: analyse_complaint(
            image_path=SAMPLES / "missing.jpg"
        ),
        FileNotFoundError
    )

    result = analyse_complaint(
        description="The streetlight is broken."
    )

    check(
        "Text-only classification",
        result["category"] == "streetlight_out"
    )

    check(
        "No image evidence for text-only input",
        result["visual_evidence"] == []
    )

    check(
        "Valid text embedding",
        len(result["text_embedding"]) == 384
    )

    result = analyse_complaint(
        image_path=SAMPLES / "pothole.jpg"
    )

    check(
        "Image-only classification",
        result["category"] == "pothole"
    )

    check(
        "No embedding for image-only input",
        result["text_embedding"] is None
    )

    result = analyse_complaint(
        image_path=SAMPLES / "pothole.jpg",
        description="Rubbish was dumped beside the road."
    )

    check(
        "Conflicting inputs flagged",
        result["review_required"] is True
    )

    print("\n--- EDGE CASE RESULTS ---")
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
