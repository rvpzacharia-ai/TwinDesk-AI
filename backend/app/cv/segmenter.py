"""TwinDesk AI — SAM2 On-Demand Segmenter.

Provides detailed object segmentation using Meta's Segment Anything Model 2.
This module is used on-demand (not in the real-time loop) for precise object outlines.
"""

import logging
from typing import Optional, List

import numpy as np

logger = logging.getLogger(__name__)


class DeskSegmenter:
    """SAM2-based on-demand segmentation for desk objects.

    Lazy-loads the model and caches it in memory.
    Accepts a bounding box prompt from tracked objects to produce precise masks.
    """

    def __init__(self, model_name: str = "sam2_b.pt"):
        self.model_name = model_name
        self._model = None

    def _load_model(self):
        """Lazy-load SAM2 model."""
        if self._model is None:
            try:
                from ultralytics import SAM

                logger.info(f"Loading SAM2 model: {self.model_name}")
                self._model = SAM(self.model_name)
                logger.info("SAM2 model loaded successfully")
            except ImportError:
                logger.warning("ultralytics SAM not available — segmenter disabled")
            except Exception as e:
                logger.error(f"Failed to load SAM2 model: {e}")

    def segment_object(
        self, frame: np.ndarray, bbox_xyxy: List[float]
    ) -> Optional[np.ndarray]:
        """Segment a specific object using its bounding box as prompt.

        Args:
            frame: BGR image as numpy array.
            bbox_xyxy: Bounding box [x1, y1, x2, y2] in pixels.

        Returns:
            Binary mask (numpy bool array) of the segmented object,
            or None if segmentation fails.
        """
        self._load_model()

        if self._model is None:
            return self._mock_segment(frame, bbox_xyxy)

        try:
            results = self._model(frame, bboxes=[bbox_xyxy], verbose=False)

            if results and results[0].masks is not None:
                # Return the first mask as a binary numpy array
                mask = results[0].masks.data[0].cpu().numpy().astype(bool)
                return mask

        except Exception as e:
            logger.error(f"Segmentation failed: {e}")

        return None

    def segment_multiple(
        self, frame: np.ndarray, bboxes: List[List[float]]
    ) -> List[Optional[np.ndarray]]:
        """Segment multiple objects at once.

        Args:
            frame: BGR image.
            bboxes: List of bounding boxes.

        Returns:
            List of binary masks (one per bbox).
        """
        self._load_model()

        if self._model is None:
            return [self._mock_segment(frame, bbox) for bbox in bboxes]

        masks: List[Optional[np.ndarray]] = []
        try:
            results = self._model(frame, bboxes=bboxes, verbose=False)
            if results and results[0].masks is not None:
                for mask_data in results[0].masks.data:
                    masks.append(mask_data.cpu().numpy().astype(bool))
            else:
                masks = [None] * len(bboxes)
        except Exception as e:
            logger.error(f"Multi-segmentation failed: {e}")
            masks = [None] * len(bboxes)

        return masks

    def _mock_segment(
        self, frame: np.ndarray, bbox_xyxy: List[float]
    ) -> Optional[np.ndarray]:
        """Generate a simple rectangular mock mask for development."""
        h, w = frame.shape[:2]
        mask = np.zeros((h, w), dtype=bool)
        x1, y1, x2, y2 = [int(v) for v in bbox_xyxy]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        mask[y1:y2, x1:x2] = True
        return mask

    @property
    def is_loaded(self) -> bool:
        return self._model is not None
