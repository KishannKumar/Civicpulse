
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
    "A photograph of a roadside drainage channel clogged with garbage, leaves, debris and stagnant dirty water",
    "A photograph of a flooded street",
    "A photograph of a pothole on a road",
    "A photograph of illegally dumped rubbish",
    "A photograph of a damaged streetlight"
]

# Additional prompts for unrelated or normal images.

NEGATIVE_PROMPTS = [
    "A photograph of a pet or animal",
    "A photograph of food or a meal",
    "A portrait photograph of a person",
    "A photograph of an electronic device",
    "A photograph of a normal undamaged road",
    "A photograph of an empty concrete drainage channel with a visible clear bottom and freely flowing clean water",
    "A photograph of an intact streetlight",
    "A photograph of a normal residential area",
    "A photograph of an indoor room",
    "A photograph of a natural landscape"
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

        all_prompts = PROMPTS + NEGATIVE_PROMPTS

        inputs = self.processor(
            text=all_prompts,
            images=image,
            return_tensors="pt",
            padding=True
        ).to(self.device)

        with torch.inference_mode():

            outputs = self.model(**inputs)

            logits = outputs.logits_per_image[0]

            all_scores = logits.softmax(dim=0)

            complaint_scores = (
                logits[:len(CATEGORIES)]
                .softmax(dim=0)
                .cpu()
                .tolist()
            )

            all_scores = all_scores.cpu().tolist()

        ranked = sorted(
            zip(CATEGORIES, complaint_scores),
            key=lambda item: item[1],
            reverse=True
        )

        positive_scores = all_scores[
            :len(CATEGORIES)
        ]

        negative_scores = all_scores[
            len(CATEGORIES):
        ]

        best_positive = max(positive_scores)

        best_negative = max(negative_scores)

        negative_index = negative_scores.index(
            best_negative
        )

        out_of_scope = (
            best_negative > best_positive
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
            },

            "out_of_scope": out_of_scope,

            "best_complaint_score": round(
                best_positive, 5
            ),

            "best_negative_score": round(
                best_negative, 5
            ),

            "best_negative_prompt":
                NEGATIVE_PROMPTS[negative_index]
        }
