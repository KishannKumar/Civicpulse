
from pathlib import Path
import json

import numpy as np
import joblib
import matplotlib.pyplot as plt

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
    f1_score
)

ROOT = Path(__file__).resolve().parents[1]

FEATURES_PATH = (
    ROOT / "datasets/images/processed/clip_features.npz"
)

MODEL_DIR = ROOT / "photo_ai/models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Load extracted CLIP features

data = np.load(FEATURES_PATH)

X = data["features"]
y = data["labels"]
splits = data["splits"]

# Separate dataset splits

X_train = X[splits == "train"]
y_train = y[splits == "train"]

X_val = X[splits == "validation"]
y_val = y[splits == "validation"]

X_test = X[splits == "test"]
y_test = y[splits == "test"]

print("--- DATASET INFORMATION ---")

print("Training images:", len(X_train))
print("Validation images:", len(X_val))
print("Testing images:", len(X_test))
print("Feature dimensions:", X.shape[1])

# Find suitable regularisation strength

best_model = None
best_f1 = -1
best_c = None

print("\n--- MODEL TRAINING ---")

for c in [0.01, 0.1, 1, 10, 100]:

    model = LogisticRegression(
        C=c,
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_val)

    score = f1_score(
        y_val,
        predictions,
        labels=np.unique(y_train),
        average="macro",
        zero_division=0
    )

    print(
        f"C={c} | Validation F1: {score:.4f}"
    )

    if score > best_f1:
        best_f1 = score
        best_model = model
        best_c = c

print("\nBest C:", best_c)
print("Best validation F1:", best_f1)

# Evaluate selected model on test set

predictions = best_model.predict(X_test)

accuracy = accuracy_score(
    y_test, predictions
)

macro_f1 = f1_score(
    y_test,
    predictions,
    labels=best_model.classes_,
    average="macro",
    zero_division=0
)

print("\n--- TEST RESULTS ---")

print(f"Test accuracy: {accuracy * 100:.2f}%")
print(f"Macro F1-score: {macro_f1:.4f}")

print("\nClassification report:")

print(
    classification_report(
        y_test,
        predictions,
        labels=best_model.classes_,
        zero_division=0
    )
)

# Generate confusion matrix

matrix = confusion_matrix(
    y_test,
    predictions,
    labels=best_model.classes_
)

display = ConfusionMatrixDisplay(
    confusion_matrix=matrix,
    display_labels=best_model.classes_
)

fig, ax = plt.subplots(figsize=(10, 8))

display.plot(
    ax=ax,
    cmap="Blues",
    xticks_rotation=45
)

plt.title("CivicPulse Image Classification")
plt.tight_layout()

plt.savefig(
    MODEL_DIR / "confusion_matrix.png",
    dpi=200
)

plt.close()

# Save trained model

model_path = MODEL_DIR / "image_classifier.joblib"

joblib.dump(best_model, model_path)

# Save evaluation metrics

report = classification_report(
    y_test,
    predictions,
    labels=best_model.classes_,
    output_dict=True,
    zero_division=0
)

metrics = {
    "model": "Logistic Regression",
    "feature_extractor": "openai/clip-vit-base-patch32",
    "best_c": best_c,
    "validation_f1": best_f1,
    "test_accuracy": accuracy,
    "test_macro_f1": macro_f1,
    "training_images": len(X_train),
    "validation_images": len(X_val),
    "testing_images": len(X_test),
    "classes": best_model.classes_.tolist(),
    "classification_report": report
}

with open(
    MODEL_DIR / "training_metrics.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(metrics, file, indent=4)

print("\n--- TRAINING COMPLETE ---")
print("Model saved:", model_path)
print("Confusion matrix saved.")
print("Evaluation metrics saved.")
