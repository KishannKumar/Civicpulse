# CivicPulse AI — Integration Guide

**Developer:** Kishaan  
**Development branch:** kishaan-photo-ai  
**Development environment:** Python 3.15.2  
**Status:** Preliminary implementation — final dataset development pending

## 1. Implemented Components

- Zero-shot image classification using CLIP ViT-B/32.
- Experimental Logistic Regression classifier using 512-dimensional CLIP image features.
- NLP complaint classification using all-MiniLM-L6-v2.
- Normalized 384-dimensional text embeddings.
- Visual evidence extraction with matching scores.
- Multimodal complaint classification.
- Out-of-scope input detection.
- Manual review indicators.
- Structured JSON output validation.
- Explainable AI using occlusion sensitivity analysis.
- Independent Streamlit visualizer.

## 2. Public AI Functions

The main integration interface is located in photo_ai/classifier.py.

### analyse_complaint(image_path=None, description="")

Analyses the supplied photograph and/or English complaint description.

Returns the predicted category, image and text predictions, visual evidence, text embedding, acceptance status and manual review information.

### embed_text(description)

Returns a normalized 384-dimensional semantic embedding for complaint similarity analysis.

### extract_visual_evidence(image_path, category)

Returns visual evidence observations and matching scores for the specified complaint category.

## 3. Supported Complaint Categories

- blocked_drain
- flooding
- pothole
- illegal_dumping
- streetlight_out
- bad_odour

Bad odour requires textual information because odour cannot be directly verified from a photograph.

## 4. Output Structure

The complaint analysis output includes:

- category
- accepted
- decision_method
- image_prediction
- text_prediction
- visual_evidence
- text_embedding
- review_required
- review_reasons
- image_out_of_scope
- text_out_of_scope
- schema_version
- root_cause_evidence

Rejected complaints may return a null category.

The root-cause evidence payload is intended for subsequent integration with the Root-Cause Detective.

## 5. Preliminary Evaluation

| Component | Result |
|---|---|
| Zero-shot CLIP | 15/15 correct test images |
| Logistic Regression | 86.67% preliminary test accuracy |
| Logistic Regression macro F1 | 0.8429 |
| Initial NLP classification | 6/6 correct sample descriptions |
| Multimodal functionality | 8/8 development tests passed |
| Text embedding dimensions | 384 |

Zero-shot CLIP is currently selected as the primary image classifier.

These results are preliminary and do not establish real-world performance.

## 6. Visualizer

Launch the independent AI laboratory from the project root:

`python -m streamlit run photo_ai/visualizer.py --server.address 127.0.0.1`

Open http://localhost:8501 in a browser.

The visualizer supports complaint analysis, classification scores, visual evidence, text embeddings, explainability heatmaps and JSON export.

## 7. Dataset Status

- Target: 500 photographs.
- Latest verified valid photographs: 199.
- Remaining photographs: 301.
- Final dataset cleaning, splitting, training and evaluation are pending.

## 8. Known Limitations

- Matching scores are not calibrated probabilities.
- CLIP visual evidence predictions may contain false positives and false negatives.
- Explainability heatmaps indicate model influence, not verified object locations.
- Out-of-scope detection requires further independent evaluation.
- Final image, NLP and multimodal accuracy validation is pending.
- Compatibility with teammates' actual downstream implementations requires verification.
- Python 3.15.2 is the current development environment; other Python versions have not been verified.

## 9. Remaining Development

Complete dataset collection, remove near-duplicates, perform final model training and comparison, validate visual evidence on unseen photographs, complete final evaluation and coordinate system integration with Poshen and Bala.