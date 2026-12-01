
from functools import lru_cache

from .multimodal_classifier import MultimodalClassifier
from .text_classifier import TextClassifier


@lru_cache(maxsize=1)
def get_ai_model():
    return MultimodalClassifier()


@lru_cache(maxsize=1)
def get_text_model():
    return TextClassifier()


def analyse_complaint(image_path=None, description=""):
    """
    Analyse a complaint using image and text inputs.

    Returns:
        Complaint category, image prediction,
        text prediction, visual evidence,
        text embedding and review information.
    """

    model = get_ai_model()

    return model.analyse(
        image_path=image_path,
        description=description
    )


def embed_text(description):
    """
    Generate a normalized 384-dimensional
    complaint description embedding.
    """

    return get_text_model().embed_text(
        description
    )


def extract_visual_evidence(image_path, category):
    """
    Extract visible evidence for a complaint category.
    """

    model = get_ai_model()

    return model.evidence_extractor.analyze(
        image_path,
        category
    )
