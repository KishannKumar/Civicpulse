
import json
from pathlib import Path

import torch
import numpy as np
import joblib

from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report
)

ROOT = Path(__file__).resolve().parents[1]

PROCESSED = ROOT / "datasets/images/processed"
MODEL_DIR = ROOT / "photo_ai/models"

MODEL_NAME = "openai/clip-vit-base-patch32"

DEVICE = (
    "cuda" if torch.cuda.is_available()
    else "cpu"
)

CATEGORIES = [
    "blocked_drain",
    "flooding",
    "pothole",
    "illegal_dumping",
    "streetlight_out"
]

PROMPTS = [
    "A photograph of a blocked roadside drain",
    "A photograph of a flooded street",
    "A photograph of a pothole on a road",
    "A photograph of illegally dumped rubbish",
    "A photograph of a damaged streetlight"
]

print("Loading CLIP...")

clip_model = CLIPModel.from_pretrained(
    MODEL_NAME
).to(DEVICE)

processor = CLIPProcessor.from_pretrained(
    MODEL_NAME
)

clip_model.eval()

print("Loading trained classifier...")

classifier = joblib.load(
    MODEL_DIR / "image_classifier.joblib"
)

data = np.load(
    PROCESSED / "clip_features.npz"
)

test_mask = data["splits"] == "test"

X_test = data["features"][test_mask]
y_test = data["labels"][test_mask]
test_paths = data["paths"][test_mask]

trained_predictions = classifier.predict(
    X_test
)

zero_shot_predictions = []
records = []

print("\n--- MODEL COMPARISON ---")

for index, relative_path in enumerate(test_paths):

    image_path = ROOT / str(relative_path)

    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(
            source
        ).convert("RGB")

    inputs = processor(
        text=PROMPTS,
        images=image,
        return_tensors="pt",
        padding=True
    ).to(DEVICE)

    with torch.inference_mode():

        outputs = clip_model(**inputs)

        scores = (
            outputs.logits_per_image
            .softmax(dim=1)[0]
            .cpu()
            .tolist()
        )

    best_index = scores.index(max(scores))

    zero_prediction = CATEGORIES[best_index]

    trained_prediction = str(
        trained_predictions[index]
    )

    actual = str(y_test[index])

    zero_shot_predictions.append(
        zero_prediction
    )

    records.append({
        "image": str(relative_path),
        "actual": actual,
        "zero_shot_prediction": zero_prediction,
        "zero_shot_score": scores[best_index],
        "trained_prediction": trained_prediction
    })

    print("\nImage:", image_path.name)
    print("Actual:", actual)
    print("Zero-shot CLIP:", zero_prediction)
    print("Trained classifier:", trained_prediction)

# Calculate performance

def calculate_metrics(predictions):

    return {
        "accuracy": accuracy_score(
            y_test, predictions
        ),
        "macro_f1": f1_score(
            y_test,
            predictions,
            labels=CATEGORIES,
            average="macro",
            zero_division=0
        )
    }

zero_metrics = calculate_metrics(
    zero_shot_predictions
)

trained_metrics = calculate_metrics(
    trained_predictions
)

print("\n--- FINAL COMPARISON ---")

print("Test images:", len(y_test))

print(
    f"Zero-shot CLIP accuracy: "
    f"{zero_metrics['accuracy'] * 100:.2f}%"
)

print(
    f"Zero-shot CLIP F1: "
    f"{zero_metrics['macro_f1']:.4f}"
)

print(
    f"Trained classifier accuracy: "
    f"{trained_metrics['accuracy'] * 100:.2f}%"
)

print(
    f"Trained classifier F1: "
    f"{trained_metrics['macro_f1']:.4f}"
)

print("\n--- ZERO-SHOT CLASSIFICATION REPORT ---")

print(
    classification_report(
        y_test,
        zero_shot_predictions,
        labels=CATEGORIES,
        zero_division=0
    )
)

results = {
    "test_images": len(y_test),
    "zero_shot_clip": zero_metrics,
    "trained_classifier": trained_metrics,
    "predictions": records
}

output = MODEL_DIR / "model_comparison.json"

output.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\nComparison saved:", output)
