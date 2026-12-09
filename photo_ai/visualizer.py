
import sys
import json
import io

from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
import pandas as pd

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from photo_ai.integration import get_ai_model
from photo_ai.classifier import analyse_complaint
from photo_ai.explainable_ai import CLIPExplainer


st.set_page_config(
    page_title="CivicPulse AI Laboratory",
    page_icon="🔍",
    layout="wide"
)


st.title("CivicPulse AI Laboratory")

st.caption(
    "Computer Vision · NLP · Visual Evidence "
    "· Explainable Artificial Intelligence"
)


@st.cache_resource
def load_models():

    ai_model = get_ai_model()

    explainer = CLIPExplainer(
        ai_model.image_classifier
    )

    return ai_model, explainer


with st.sidebar:

    st.header("AI Configuration")

    st.write("Image model: CLIP ViT-B/32")

    st.write("Text model: MiniLM-L6-v2")

    st.write("Method: Occlusion Sensitivity")

    grid_size = st.select_slider(
        "Heatmap resolution",
        options=[4, 7, 10, 14],
        value=7
    )

    st.info(
        f"{grid_size * grid_size} image "
        "regions will be tested."
    )

    generate_heatmap = st.checkbox(
        "Generate explainability heatmap",
        value=True
    )

    st.caption(
        "Higher resolution requires more "
        "model computations."
    )


uploaded_file = st.file_uploader(
    "Upload a complaint photograph",
    type=["jpg", "jpeg", "png", "webp"]
)

description = st.text_area(
    "Complaint description",
    placeholder=(
        "Describe the infrastructure problem..."
    )
)


if st.button(
    "Analyse Complaint",
    type="primary"
):

    st.session_state.pop("analysis_output", None)

    if uploaded_file is None and not description.strip():

        st.error(
            "Please provide a photograph "
            "or complaint description."
        )

    else:

        try:

            with st.spinner(
                "Loading AI models and analysing complaint..."
            ):

                ai_model, explainer = load_models()

                with TemporaryDirectory() as folder:

                    image_path = None
                    original_image = None

                    if uploaded_file is not None:

                        original_image = (
                            ImageOps.exif_transpose(
                                Image.open(
                                    uploaded_file
                                )
                            ).convert("RGB")
                        )

                        image_path = (
                            Path(folder) / "upload.png"
                        )

                        original_image.save(
                            image_path
                        )

                    result = analyse_complaint(
                        image_path=image_path,
                        description=description
                    )

                    explanation = None

                    image_prediction = result.get(
                        "image_prediction"
                    )

                    if (
                        generate_heatmap
                        and original_image is not None
                        and image_prediction
                        and not result.get(
                            "image_out_of_scope",
                            False
                        )
                    ):

                        progress = st.progress(
                            0.0,
                            text="Generating heatmap..."
                        )

                        explanation = (
                            explainer.generate_heatmap(
                                original_image,
                                target_category=(
                                    image_prediction[
                                        "category"
                                    ]
                                ),
                                grid_size=grid_size,
                                progress_callback=(
                                    lambda value:
                                    progress.progress(
                                        value
                                    )
                                )
                            )
                        )

                        progress.empty()

                    st.session_state[
                        "analysis_output"
                    ] = {
                        "result": result,
                        "original": original_image,
                        "explanation": explanation,
                        "description": description
                    }

        except Exception as error:

            st.error(
                f"Analysis failed: {error}"
            )

            st.exception(error)


if "analysis_output" in st.session_state:

    output = st.session_state[
        "analysis_output"
    ]

    result = output["result"]
    original = output["original"]
    explanation = output["explanation"]

    st.divider()

    st.header("Analysis Results")

    category = result.get("category")

    display_category = (
        category.replace("_", " ").title()
        if category
        else "Out of Scope"
    )

    image_prediction = result.get(
        "image_prediction"
    )

    text_prediction = result.get(
        "text_prediction"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Predicted Category",
        display_category
    )

    col2.metric(
        "Image Matching Score",
        (
            f"{image_prediction['matching_score'] * 100:.2f}%"
            if image_prediction
            else "N/A"
        )
    )

    col3.metric(
        "Text Similarity",
        (
            f"{text_prediction['matching_score']:.4f}"
            if text_prediction
            else "N/A"
        )
    )

    if not result.get("accepted", True):

        st.error(
            "No supported complaint identified."
        )

    elif result.get("review_required"):

        st.warning(
            "Manual review required."
        )

        for reason in result.get(
            "review_reasons", []
        ):

            st.write("-", reason)

    else:

        st.success(
            "Complaint accepted by current AI rules."
        )

    st.caption(
        "Decision method: "
        + result.get(
            "decision_method", "unknown"
        )
    )

    if original is not None:

        st.header("Explainable Image Analysis")

        if explanation is not None:

            col1, col2, col3 = st.columns(3)

            with col1:

                st.image(
                    explanation["model_image"],
                    caption="Image seen by CLIP",
                    use_container_width=True
                )

            with col2:

                st.image(
                    explanation["heatmap"],
                    caption="Positive attribution map",
                    use_container_width=True
                )

            with col3:

                st.image(
                    explanation["overlay"],
                    caption="Heatmap overlay",
                    use_container_width=True
                )

            st.caption(
                "Target image category: "
                + explanation["target_category"]
            )

            st.write(
                "Regions tested:",
                explanation["regions_tested"]
            )

            st.write(
                "Largest target score drop:",
                round(
                    explanation[
                        "maximum_score_drop"
                    ],
                    5
                )
            )

            st.caption(
                "Heatmap colours represent relative "
                "positive influence within this image. "
                "They do not represent object locations "
                "or detection confidence."
            )

            if explanation[
                "maximum_score_drop"
            ] <= 1e-8:

                st.warning(
                    "No meaningful positive score "
                    "drop was detected."
                )

            buffer = io.BytesIO()

            explanation["overlay"].save(
                buffer,
                format="PNG"
            )

            st.download_button(
                "Download Heatmap",
                data=buffer.getvalue(),
                file_name="civicpulse_heatmap.png",
                mime="image/png"
            )

            with st.expander(
                "View original uploaded photograph"
            ):

                st.image(original)

        else:

            st.image(
                original,
                caption="Uploaded photograph",
                width=500
            )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader(
            "Image Classification Scores"
        )

        if image_prediction:

            scores = image_prediction[
                "category_scores"
            ]

            chart = pd.DataFrame({
                "Category": [
                    name.replace("_", " ").title()
                    for name in scores
                ],
                "Matching score": list(
                    scores.values()
                )
            })

            st.bar_chart(
                chart.set_index("Category")
            )

        else:

            st.info("No image provided.")

    with col2:

        st.subheader(
            "Text Classification Scores"
        )

        if text_prediction:

            scores = text_prediction[
                "category_scores"
            ]

            chart = pd.DataFrame({
                "Category": [
                    name.replace("_", " ").title()
                    for name in scores
                ],
                "Cosine similarity": list(
                    scores.values()
                )
            })

            st.bar_chart(
                chart.set_index("Category")
            )

        else:

            st.info(
                "No description provided."
            )

    st.divider()

    st.header("Visual Evidence")

    observations = result.get(
        "visual_evidence", []
    )

    if observations:

        for item in observations:

            label = item["label"].replace(
                "_", " "
            ).title()

            score = float(item["score"])

            st.write(
                f"**{label}** — "
                f"{score * 100:.2f}% "
                f"({item['state']})"
            )

            st.progress(
                min(max(score, 0.0), 1.0)
            )

    else:

        st.info(
            "No visual evidence available."
        )

    embedding = result.get(
        "text_embedding"
    )

    if embedding:

        st.header("Text Embedding")

        st.metric(
            "Embedding Dimensions",
            len(embedding)
        )

        with st.expander(
            "View embedding values"
        ):

            st.json(embedding)

    st.divider()

    with st.expander("Complete AI JSON Output"):

        st.json(result)

    st.download_button(
        "Download AI Results",
        data=json.dumps(
            result,
            indent=4,
            allow_nan=False
        ),
        file_name="civicpulse_analysis.json",
        mime="application/json"
    )
