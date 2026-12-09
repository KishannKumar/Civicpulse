
import csv
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parents[1]

PROCESSED = ROOT / "datasets/images/processed"
MANIFEST = PROCESSED / "dataset_manifest.csv"

MODEL_NAME = "openai/clip-vit-base-patch32"

DEVICE = (
    "cuda" if torch.cuda.is_available()
    else "cpu"
)

print("Device:", DEVICE)
print("Loading pretrained CLIP...")

model = CLIPModel.from_pretrained(
    MODEL_NAME
).to(DEVICE)

processor = CLIPProcessor.from_pretrained(
    MODEL_NAME
)

model.eval()

with MANIFEST.open(
    encoding="utf-8"
) as file:
    records = list(csv.DictReader(file))

features = []
labels = []
splits = []
paths = []

for index, record in enumerate(records, start=1):

    image_path = ROOT / record["image_path"]

    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(
            source
        ).convert("RGB")

    inputs = processor(
        images=image,
        return_tensors="pt"
    ).to(DEVICE)

    with torch.inference_mode():

        result = model.get_image_features(
            pixel_values=inputs["pixel_values"]
        )

        if isinstance(result, torch.Tensor):
            embedding = result
        else:
            embedding = result.pooler_output

        embedding = torch.nn.functional.normalize(
            embedding,
            p=2,
            dim=-1
        )

    features.append(
        embedding[0].cpu().numpy()
    )

    labels.append(record["category"])
    splits.append(record["split"])
    paths.append(record["image_path"])

    print(
        f"[{index}/{len(records)}] "
        f"{record['category']} "
        f"- {image_path.name}"
    )

features = np.stack(features)

output = PROCESSED / "clip_features.npz"

np.savez_compressed(
    output,
    features=features,
    labels=np.array(labels),
    splits=np.array(splits),
    paths=np.array(paths)
)

print("\n--- FEATURE EXTRACTION COMPLETE ---")
print("Total images:", len(features))
print("Feature dimensions:", features.shape)
print("Saved to:", output)
