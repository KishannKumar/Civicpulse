# CivicPulse AI — Photo and Text Intelligence

Developer: Kishaan

Branch: kishaan-photo-ai

## Features

- Zero-shot complaint image classification using pretrained CLIP.
- English complaint description classification using Sentence Transformers.
- Normalized 384-dimensional text embeddings.
- Visual evidence extraction with matching scores.
- Combined image and text classification.
- Manual review flag for uncertain or conflicting predictions.

## Models

- Image model: openai/clip-vit-base-patch32
- Text model: sentence-transformers/all-MiniLM-L6-v2
- Experimental trained classifier: Logistic Regression using CLIP features.

## Supported Categories

- blocked_drain
- flooding
- pothole
- illegal_dumping
- streetlight_out
- bad_odour

Bad odour classification requires text input because smell cannot be detected directly from photographs.

## Integration Functions

Import the following functions from photo_ai.classifier:

- analyse_complaint(image_path=None, description="")
- embed_text(description)
- extract_visual_evidence(image_path, category)

## Analysis Output

- category
- decision_method
- image_prediction
- text_prediction
- visual_evidence
- text_embedding
- review_required
- review_reasons

## Preliminary Evaluation

- Zero-shot CLIP: 15/15 correct test images.
- Logistic Regression: 86.67% test accuracy.
- NLP classification: 6/6 correct sample descriptions.
- Text embedding dimension: 384.

## Current Limitations

The preliminary dataset contains 76 photographs. Final dataset expansion to approximately 500 photographs and final model training are pending.

Visual evidence matching scores are uncalibrated and should not be interpreted as verified observations or probabilities.

Conflicting predictions should undergo manual review.

Final integration and independent performance validation are pending.