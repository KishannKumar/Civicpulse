
import torch

from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor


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


class ImageClassifier:

    def __init__(
        self,
        model=None,
        processor=None,
        device=None
    ):

        self.device = device or (
            "cuda"
            if torch.cuda.is_available()
            else "cpu"
        )

        self.model = model

        if self.model is None:
            self.model = CLIPModel.from_pretrained(
                MODEL_NAME
            ).to(self.device)

        self.processor = processor

        if self.processor is None:
            self.processor = (
                CLIPProcessor.from_pretrained(
                    MODEL_NAME
                )
            )

        self.model.eval()

    def classify(self, image_path):

        with Image.open(image_path) as source:

            image = ImageOps.exif_transpose(
                source
            ).convert("RGB")

        inputs = self.processor(
            text=PROMPTS,
            images=image,
            return_tensors="pt",
            padding=True
        ).to(self.device)

        with torch.inference_mode():

            outputs = self.model(**inputs)

            scores = (
                outputs.logits_per_image
                .softmax(dim=1)[0]
                .cpu()
                .tolist()
            )

        ranked = sorted(
            zip(CATEGORIES, scores),
            key=lambda item: item[1],
            reverse=True
        )

        return {
            "category": ranked[0][0],
            "matching_score": round(
                ranked[0][1], 5
            ),
            "score_type": "clip_softmax",
            "category_scores": {
                category: round(score, 5)
                for category, score in ranked
            }
        }
