
from pathlib import Path

import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "datasets" / "images" / "samples"

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODEL_NAME = "openai/clip-vit-base-patch32"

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

print("Using device:", DEVICE)
print("Loading CLIP model...")

model = CLIPModel.from_pretrained(MODEL_NAME).to(DEVICE)
processor = CLIPProcessor.from_pretrained(MODEL_NAME)
model.eval()

image_files = sorted(
    path for path in SAMPLE_DIR.iterdir()
    if path.suffix.lower() in [".jpg", ".jpeg", ".png"]
)

correct = 0
total = 0

for image_path in image_files:
    expected = image_path.stem

    if expected not in CATEGORIES:
        print(f"Skipping unknown label: {image_path.name}")
        continue

    with Image.open(image_path) as source:
        image = source.convert("RGB")

    inputs = processor(
        text=PROMPTS,
        images=image,
        return_tensors="pt",
        padding=True
    ).to(DEVICE)

    with torch.inference_mode():
        outputs = model(**inputs)
        scores = outputs.logits_per_image.softmax(dim=1)

    scores = scores[0].cpu().tolist()

    best_index = scores.index(max(scores))
    predicted = CATEGORIES[best_index]
    score = scores[best_index]

    is_correct = expected == predicted

    total += 1
    correct += int(is_correct)

    print("\n" + "=" * 45)
    print("Image:", image_path.name)
    print("Expected:", expected)
    print("Predicted:", predicted)
    print(f"Matching score: {score * 100:.2f}%")
    print("Result:", "PASS" if is_correct else "FAIL")

    for category, value in zip(CATEGORIES, scores):
        print(f"  {category}: {value * 100:.2f}%")

print("\n--- BASELINE EVALUATION ---")
print("Total images:", total)
print("Correct predictions:", correct)

if total:
    print(f"Sample accuracy: {correct / total * 100:.2f}%")
else:
    print("No valid sample images found.")
