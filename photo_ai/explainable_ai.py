
import numpy as np
import torch

from PIL import Image, ImageFilter
from matplotlib import colormaps


class CLIPExplainer:

    def __init__(self, image_classifier):

        self.classifier = image_classifier
        self.model = image_classifier.model
        self.processor = image_classifier.processor
        self.device = image_classifier.device

        self.model.eval()

    def get_scores(self, pixel_values, text_inputs):

        with torch.inference_mode():

            outputs = self.model(
                pixel_values=pixel_values,
                **text_inputs
            )

            scores = (
                outputs.logits_per_image
                .softmax(dim=1)
            )

        return scores.detach().cpu().numpy()

    def generate_heatmap(
        self,
        image,
        target_category,
        grid_size=7,
        batch_size=8,
        progress_callback=None
    ):

        from .image_classifier import (
            CATEGORIES,
            PROMPTS
        )

        if target_category not in CATEGORIES:

            raise ValueError(
                "Unsupported image category"
            )

        target_index = CATEGORIES.index(
            target_category
        )

        # Use the actual CLIP-preprocessed image.
        # This keeps the heatmap spatially aligned.

        pixel_values = self.processor(
            images=image,
            return_tensors="pt"
        )["pixel_values"]

        text_inputs = self.processor(
            text=PROMPTS,
            padding=True,
            truncation=True,
            return_tensors="pt"
        ).to(self.device)

        original = pixel_values.to(self.device)

        original_scores = self.get_scores(
            original,
            text_inputs
        )

        baseline_score = float(
            original_scores[0, target_index]
        )

        _, channels, height, width = (
            pixel_values.shape
        )

        y_edges = np.linspace(
            0, height, grid_size + 1,
            dtype=int
        )

        x_edges = np.linspace(
            0, width, grid_size + 1,
            dtype=int
        )

        heatmap = np.zeros(
            (grid_size, grid_size),
            dtype=np.float32
        )

        positions = []

        for row in range(grid_size):

            for col in range(grid_size):

                positions.append((row, col))

        total = len(positions)

        for start in range(0, total, batch_size):

            current = positions[
                start:start + batch_size
            ]

            batch = []

            for row, col in current:

                occluded = pixel_values.clone()

                y1 = y_edges[row]
                y2 = y_edges[row + 1]

                x1 = x_edges[col]
                x2 = x_edges[col + 1]

                # Replace the selected region
                # with the normalized mean colour.

                occluded[
                    :, :, y1:y2, x1:x2
                ] = 0.0

                batch.append(occluded)

            batch = torch.cat(
                batch,
                dim=0
            ).to(self.device)

            scores = self.get_scores(
                batch,
                text_inputs
            )

            for i, (row, col) in enumerate(current):

                occluded_score = float(
                    scores[i, target_index]
                )

                difference = (
                    baseline_score
                    - occluded_score
                )

                heatmap[row, col] = difference

            if progress_callback is not None:

                progress_callback(
                    min(
                        (start + len(current)) / total,
                        1.0
                    )
                )

        # Positive attribution only:
        # regions supporting the target prediction.

        positive_map = np.maximum(
            heatmap, 0
        )

        maximum = float(positive_map.max())

        if maximum > 1e-8:

            normalized = (
                positive_map / maximum
            )

        else:

            normalized = np.zeros_like(
                positive_map
            )

        # Reconstruct the image seen by CLIP.

        image_processor = (
            self.processor.image_processor
        )

        mean = np.asarray(
            image_processor.image_mean
        )

        std = np.asarray(
            image_processor.image_std
        )

        model_image = (
            pixel_values[0]
            .permute(1, 2, 0)
            .cpu()
            .numpy()
        )

        model_image = (
            model_image * std + mean
        )

        model_image = np.clip(
            model_image * 255,
            0, 255
        ).astype(np.uint8)

        model_image = Image.fromarray(
            model_image
        )

        # Resize and smooth heatmap for display.

        heatmap_image = Image.fromarray(
            (normalized * 255).astype(
                np.uint8
            )
        ).resize(
            (width, height),
            Image.Resampling.BILINEAR
        )

        heatmap_image = heatmap_image.filter(
            ImageFilter.GaussianBlur(radius=3)
        )

        heatmap_array = (
            np.asarray(heatmap_image)
            .astype(np.float32) / 255.0
        )

        colours = colormaps["jet"](
            heatmap_array
        )[:, :, :3]

        colours = (
            colours * 255
        ).astype(np.uint8)

        coloured_heatmap = Image.fromarray(
            colours
        )

        original_array = np.asarray(
            model_image
        ).astype(np.float32)

        alpha = (
            0.65 * heatmap_array[:, :, None]
        )

        overlay_array = (
            original_array * (1 - alpha)
            + colours * alpha
        )

        overlay = Image.fromarray(
            np.clip(
                overlay_array,
                0, 255
            ).astype(np.uint8)
        )

        return {
            "model_image": model_image,
            "heatmap": coloured_heatmap,
            "overlay": overlay,
            "target_category": target_category,
            "baseline_score": baseline_score,
            "raw_attribution": heatmap.tolist(),
            "maximum_score_drop": maximum,
            "regions_tested": total
        }
