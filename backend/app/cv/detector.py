"""TwinDesk AI — YOLO11 Object Detector.

Wraps Ultralytics YOLO for detecting workspace-relevant objects.
Filters COCO classes to desk items only.
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

logger = logging.getLogger(__name__)

# COCO class IDs for workspace-relevant objects
# Ref: https://docs.ultralytics.com/datasets/detect/coco/
WORKSPACE_CLASSES: Dict[int, str] = {
    0: "person",
    24: "backpack",
    25: "umbrella",
    26: "handbag",
    39: "bottle",
    41: "cup",
    56: "chair",
    62: "tv_monitor",
    63: "laptop",
    64: "mouse",
    65: "remote",
    66: "keyboard",
    67: "cell_phone",
    73: "book",
    74: "clock",
    75: "vase",
    76: "scissors",
}

DESK_OBJECT_CLASSES = {
    k: v for k, v in WORKSPACE_CLASSES.items() if v != "person"
}


@dataclass
class Detection:
    """A single object detection result."""

    class_name: str
    class_id: int
    confidence: float
    bbox_xyxy: List[float]  # [x1, y1, x2, y2] in pixels
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def center(self) -> tuple:
        x1, y1, x2, y2 = self.bbox_xyxy
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @property
    def area(self) -> float:
        x1, y1, x2, y2 = self.bbox_xyxy
        return (x2 - x1) * (y2 - y1)


class DeskObjectDetector:
    """YOLO11-based desk object detector.

    Uses Ultralytics YOLO to detect workspace items.
    Filters results to only workspace-relevant COCO classes.
    """

    def __init__(
        self,
        model_name: str = "yolo11n.pt",
        confidence_threshold: float = 0.4,
        device: Optional[str] = None,
    ):
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold
        self._model = None
        self._device = device

    def _load_model(self):
        """Lazy-load the YOLO model."""
        if self._model is None:
            try:
                from ultralytics import YOLO

                logger.info(f"Loading YOLO model: {self.model_name}")
                self._model = YOLO(self.model_name)
                if self._device:
                    self._model.to(self._device)
                logger.info("YOLO model loaded successfully")
            except ImportError:
                logger.warning(
                    "ultralytics not installed — detector will return mock data"
                )
            except Exception as e:
                logger.error(f"Failed to load YOLO model: {e}")

    def detect(self, frame: np.ndarray) -> List[Detection]:
        """Run detection on a single frame.

        Args:
            frame: BGR image as numpy array (from OpenCV).

        Returns:
            List of Detection objects for workspace-relevant items.
        """
        self._load_model()

        if self._model is None:
            return self._mock_detections(frame)

        results = self._model(
            frame,
            conf=self.confidence_threshold,
            classes=list(WORKSPACE_CLASSES.keys()),
            verbose=False,
        )

        detections: List[Detection] = []
        now = datetime.now()

        for result in results:
            if result.boxes is None:
                continue

            for box in result.boxes:
                class_id = int(box.cls[0])
                class_name = WORKSPACE_CLASSES.get(class_id, f"class_{class_id}")
                confidence = float(box.conf[0])
                bbox = box.xyxy[0].cpu().numpy().tolist()

                detections.append(
                    Detection(
                        class_name=class_name,
                        class_id=class_id,
                        confidence=confidence,
                        bbox_xyxy=bbox,
                        timestamp=now,
                    )
                )

        return detections

    def _mock_detections(self, frame: np.ndarray) -> List[Detection]:
        """Generate mock detections when YOLO is not available (dev mode)."""
        h, w = frame.shape[:2]
        now = datetime.now()

        # Simulate some desk objects for development
        mock_objects = [
            ("laptop", 0.92, [w * 0.2, h * 0.3, w * 0.7, h * 0.8]),
            ("keyboard", 0.87, [w * 0.25, h * 0.65, w * 0.65, h * 0.85]),
            ("cup", 0.78, [w * 0.75, h * 0.2, w * 0.85, h * 0.45]),
            ("cell_phone", 0.81, [w * 0.05, h * 0.4, w * 0.15, h * 0.6]),
        ]

        return [
            Detection(
                class_name=name,
                class_id=0,
                confidence=conf,
                bbox_xyxy=bbox,
                timestamp=now,
            )
            for name, conf, bbox in mock_objects
        ]

    @property
    def is_loaded(self) -> bool:
        return self._model is not None
