
import json
from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

ROOT = Path(__file__).resolve().parent


def load_json(filename):
    return json.loads(
        (ROOT / filename).read_text(
            encoding="utf-8-sig"
        )
    )


ground_truth = load_json(
    "evidence_ground_truth.json"
)


def evaluate(filename, threshold=0.65, verbose=True):

    results = load_json(filename)

    y_true = []
    y_pred = []

    errors = []
    missing = []

    for result in results:

        image = result["image"]

        if image not in ground_truth:
            continue

        truth = ground_truth[image]

        scores = {
            obs["label"]: obs["score"]
            for obs in result["observations"]
        }

        for state, actual in [
            ("present", 1),
            ("absent", 0)
        ]:

            for label in truth[state]:

                if label not in scores:
                    missing.append((image, label))
                    continue

                score = scores[label]

                predicted = int(
                    score >= threshold
                )

                y_true.append(actual)
                y_pred.append(predicted)

                if actual != predicted:

                    error_type = (
                        "False Negative"
                        if actual == 1
                        else "False Positive"
                    )

                    errors.append({
                        "image": image,
                        "label": label,
                        "score": score,
                        "error": error_type
                    })

    if not y_true:
        raise ValueError(
            "No matching ground-truth labels found"
        )

    metrics = {
        "accuracy": accuracy_score(
            y_true, y_pred
        ),
        "precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "f1": f1_score(
            y_true, y_pred, zero_division=0
        )
    }

    if verbose:

        print("\n" + "=" * 60)
        print("File:", filename)
        print("Threshold:", threshold)
        print("Evaluated labels:", len(y_true))
        print("Missing labels:", len(missing))

        for name, value in metrics.items():
            print(
                f"{name.capitalize()}: "
                f"{value * 100:.2f}%"
            )

        print("\nConfusion matrix:")
        print(
            confusion_matrix(
                y_true, y_pred,
                labels=[0, 1]
            )
        )

        print("\nIncorrect predictions:")

        for error in errors:
            print(
                error["image"],
                "|", error["label"],
                "|", error["error"],
                "|", error["score"]
            )

        if missing:
            print("\nMissing observations:")
            for item in missing:
                print(item)

    return metrics


v1 = evaluate(
    "visual_evidence_baseline.json"
)

v2 = evaluate(
    "visual_evidence_v2.json"
)

print("\n--- PERFORMANCE COMPARISON ---")

print(
    f"{'Metric':<15}"
    f"{'Version 1':>12}"
    f"{'Version 2':>12}"
    f"{'Change':>12}"
)

for metric in v1:

    before = v1[metric] * 100
    after = v2[metric] * 100

    print(
        f"{metric:<15}"
        f"{before:>11.2f}%"
        f"{after:>11.2f}%"
        f"{after - before:>+11.2f}"
    )


print("\n--- THRESHOLD EXPERIMENT ---")

best_threshold = None
best_f1 = -1

for threshold in [
    0.40, 0.45, 0.50, 0.55,
    0.60, 0.65, 0.70, 0.75,
    0.80, 0.85, 0.90
]:

    metrics = evaluate(
        "visual_evidence_v2.json",
        threshold=threshold,
        verbose=False
    )

    print(
        f"Threshold: {threshold:.2f} | "
        f"Precision: {metrics['precision']:.4f} | "
        f"Recall: {metrics['recall']:.4f} | "
        f"F1: {metrics['f1']:.4f}"
    )

    if metrics["f1"] > best_f1:

        best_f1 = metrics["f1"]
        best_threshold = threshold

print("\nBest development threshold:",
      best_threshold)

print(f"Best development F1: {best_f1:.4f}")
