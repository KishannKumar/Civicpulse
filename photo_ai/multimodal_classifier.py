
from .image_classifier import ImageClassifier
from .text_classifier import TextClassifier
from .visual_evidence import VisualEvidenceExtractor


class MultimodalClassifier:

    def __init__(self, text_classifier=None):

        print("Initialising CivicPulse AI...")

        self.evidence_extractor = (
            VisualEvidenceExtractor(
                threshold=0.65
            )
        )

        # Reuse the same CLIP model to save memory.

        self.image_classifier = ImageClassifier(
            model=self.evidence_extractor.model,
            processor=self.evidence_extractor.processor,
            device=self.evidence_extractor.device
        )

        self.text_classifier = (
    text_classifier
    if text_classifier is not None
    else TextClassifier()
)
    def analyse(
        self,
        image_path=None,
        description=""
    ):

        description = (
            description or ""
        ).strip()

        if not image_path and not description:

            raise ValueError(
                "Provide an image or description."
            )

        image_result = None
        text_result = None

        review_required = False
        review_reasons = []

        # Image analysis

        if image_path:

            image_result = (
                self.image_classifier.classify(
                    image_path
                )
            )

        # Text analysis

        if description:

            text_result = (
                self.text_classifier.classify(
                    description
                )
            )

        # Combine available predictions.

        if image_result and text_result:

            image_category = image_result["category"]
            text_category = text_result["category"]

            if image_category == text_category:

                category = image_category
                decision = "image_text_agreement"

            elif text_category == "bad_odour":

                category = text_category
                decision = "text_based_odour"

                review_required = True

                review_reasons.append(
                    "Odour cannot be verified visually."
                )

            else:

                image_score = image_result["matching_score"]

                image_scores = sorted(
                    image_result["category_scores"].values(),
                    reverse=True
                )

                image_margin = (
                    image_scores[0] - image_scores[1]
                )

                if image_score >= 0.90 and image_margin >= 0.30:

                    category = image_category
                    decision = "strong_image_preference"

                else:

                    category = text_category
                    decision = "provisional_text_preference"

                review_required = True

                review_reasons.append(
                    "Image and text suggest different categories."
                )

        elif text_result:

            category = text_result["category"]
            decision = "text_only"

        else:

            category = image_result["category"]
            decision = "image_only"

        # Flag weak matches using provisional thresholds.

        if image_result:

            if image_result["matching_score"] < 0.60:

                review_required = True

                review_reasons.append(
                    "Weak image category match."
                )

        if text_result:

            if text_result["matching_score"] < 0.40:

                review_required = True

                review_reasons.append(
                    "Weak text category match."
                )


        # Out-of-scope input checking

        image_out_of_scope = bool(
            image_result
            and image_result.get(
                "out_of_scope", False
            )
        )

        text_out_of_scope = bool(
            text_result
            and text_result.get(
                "out_of_scope", False
            )
        )

        valid_image = (
            image_result is not None
            and not image_out_of_scope
        )

        valid_text = (
            text_result is not None
            and not text_out_of_scope
        )

        accepted = valid_image or valid_text

        if image_out_of_scope:

            review_required = True

            review_reasons.append(
                "Photograph may be unrelated "
                "to supported complaint categories."
            )

        if text_out_of_scope:

            review_required = True

            review_reasons.append(
                "Description may be unrelated "
                "to supported complaint categories."
            )

        if not accepted:

            category = None
            decision = "out_of_scope"

        elif valid_text and not valid_image:

            category = text_result["category"]

            if image_out_of_scope:
                decision = "text_preference_invalid_image"

        elif valid_image and not valid_text:

            category = image_result["category"]

            if text_out_of_scope:
                decision = "image_preference_invalid_text"

        # Extract visual evidence.

        visual_evidence = []

        if image_path and valid_image and accepted:

            evidence_categories = [category]

            if (
                image_result
                and image_result["category"] != category
            ):

                evidence_categories.append(
                    image_result["category"]
                )

            observations = {}

            for evidence_category in evidence_categories:

                result = (
                    self.evidence_extractor.analyze(
                        image_path,
                        evidence_category
                    )
                )

                for item in result["observations"]:

                    label = item["label"]

                    previous = observations.get(label)

                    if (
                        previous is None
                        or item["score"] > previous["score"]
                    ):

                        observations[label] = item

            visual_evidence = sorted(
                observations.values(),
                key=lambda item: item["score"],
                reverse=True
            )

        return {
            "category": category,
            "decision_method": decision,

            "image_prediction": image_result,
            "text_prediction": text_result,

            "visual_evidence": visual_evidence,

            "text_embedding": (
                text_result["embedding"]
                if text_result
                else None
            ),

            "review_required": review_required,
            "review_reasons": review_reasons,
            "accepted": accepted,
            "image_out_of_scope": image_out_of_scope,
            "text_out_of_scope": text_out_of_scope,
        }
