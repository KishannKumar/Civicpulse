
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

baseline = json.loads(
    (ROOT / "visual_evidence_baseline.json")
    .read_text(encoding="utf-8-sig")
)

improved = json.loads(
    (ROOT / "visual_evidence_v2.json")
    .read_text(encoding="utf-8-sig")
)

baseline_map = {
    item["image"]: {
        obs["label"]: obs["score"]
        for obs in item["observations"]
    }
    for item in baseline
}

print("--- VISUAL EVIDENCE COMPARISON ---")

for item in improved:

    image = item["image"]

    print("\n" + "=" * 72)
    print("IMAGE:", image)

    print(
        f"{'Evidence':<25}"
        f"{'Before':>12}"
        f"{'After':>12}"
        f"{'Change':>12}"
    )

    for obs in item["observations"]:

        label = obs["label"]
        new_score = obs["score"]

        old_score = baseline_map.get(
            image, {}
        ).get(label)

        if old_score is None:
            continue

        change = (new_score - old_score) * 100

        print(
            f"{label:<25}"
            f"{old_score * 100:>11.2f}%"
            f"{new_score * 100:>11.2f}%"
            f"{change:>+11.2f}"
        )
