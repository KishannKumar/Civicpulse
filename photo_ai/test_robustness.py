
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import UnidentifiedImageError

from .classifier import analyse_complaint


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

    print("--- ROBUSTNESS TESTING ---")

    # Test 1: Corrupted image

    with TemporaryDirectory() as folder:

        corrupted = Path(folder) / "corrupted.jpg"

        corrupted.write_bytes(b"not an image")

        try:

            analyse_complaint(
                image_path=corrupted
            )

        except (UnidentifiedImageError, OSError):

            check("Corrupted image rejected", True)

        else:

            check("Corrupted image rejected", False)

    # Test 2: Unrelated description

    result = analyse_complaint(
        description="I purchased a new computer yesterday."
    )

    check(
        "Unrelated description flagged",
        result["review_required"] is True
    )

    # Test 3: Valid image with unrelated text

    result = analyse_complaint(
        image_path=SAMPLES / "pothole.jpg",
        description="I am enjoying my holiday."
    )

    check(
        "Valid image retained",
        result["category"] == "pothole"
    )

    check(
        "Unrelated text flagged",
        result["review_required"] is True
    )

    # Test 4: Unrelated image with valid text

    cat_image = SAMPLES / "unrelated_cat.jpg"

    if cat_image.exists():

        result = analyse_complaint(
            image_path=cat_image,
            description="The roadside drain is blocked."
        )

        check(
            "Valid text retained",
            result["category"] == "blocked_drain"
        )

        check(
            "Unrelated image flagged",
            result["review_required"] is True
        )

        check(
            "Unrelated image evidence suppressed",
            result["visual_evidence"] == []
        )

    else:

        print("SKIPPED: unrelated_cat.jpg missing")

    # Test 5: Vague description

    result = analyse_complaint(
        description="There is a problem here."
    )

    check(
        "Vague complaint flagged",
        result["review_required"] is True
    )

    # Test 6: Bad odour

    result = analyse_complaint(
        description="There is a terrible sewage smell."
    )

    check(
        "Bad odour classified",
        result["category"] == "bad_odour"
    )

    check(
        "No fabricated visual evidence",
        result["visual_evidence"] == []
    )

    print("\n--- ROBUSTNESS RESULTS ---")
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
