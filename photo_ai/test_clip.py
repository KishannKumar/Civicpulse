from pathlib import Path

import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel

# Project directory
ROOT = Path(__file__).resolve().parents[1]

# Select CPU or GPU
device = "cuda" if torch.cuda.is_available() else "cpu"

print(f"Using device: {device}")
print("Loading CLIP model...")

# Load pretrained CLIP
model_name = "openai/clip-vit-base-patch32"

model = CLIPModel.from_pretrained(model_name).to(device)
processor = CLIPProcessor.from_pretrained(model_name)

model.eval()

# Complaint categories
categories = [
    "Blocked Drain",
    "Flooding",
    "Pothole",
    "Illegal Dumping",
    "Broken Streetlight"
]

# Text prompts for CLIP
prompts = [
    "A photograph of a blocked roadside drain",
    "A photograph of a flooded street",
    "A photograph of a pothole on a road",
    "A photograph of illegally dumped rubbish",
    "A photograph of a damaged streetlight"
]

# Load sample image
image_path = ROOT / "datasets/images/samples/pothole.jpg"

image = Image.open(image_path).convert("RGB")

# Prepare image and text
inputs = processor(
    text=prompts,
    images=image,
    return_tensors="pt",
    padding=True
).to(device)

# Perform prediction
with torch.inference_mode():
    outputs = model(**inputs)
    probabilities = outputs.logits_per_image.softmax(dim=1)

scores = probabilities[0].cpu().tolist()

# Display predictions
print("\n--- CLIP Prediction Results ---")

for category, score in zip(categories, scores):
    print(f"{category}: {score * 100:.2f}%")

best_index = scores.index(max(scores))

print("\nPredicted Category:", categories[best_index])
print(f"Prediction Score: {scores[best_index] * 100:.2f}%")