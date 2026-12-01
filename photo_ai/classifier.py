
from .integration import (
    analyse_complaint as _analyse_complaint,
    embed_text as _embed_text,
    extract_visual_evidence as _extract_visual_evidence
)


def analyse_complaint(image_path=None, description=""):
    """
    Main CivicPulse AI complaint analysis function.

    Supports:
    - Image and description
    - Image only
    - Description only
    """

    return _analyse_complaint(
        image_path=image_path,
        description=description
    )


def embed_text(description):
    """
    Return a normalized 384-dimensional embedding
    for complaint similarity analysis.
    """

    return _embed_text(description)


def extract_visual_evidence(image_path, category):
    """
    Return visible evidence labels and matching scores.
    """

    return _extract_visual_evidence(
        image_path,
        category
    )
