"""TwinDesk AI — ByteTrack Multi-Object Tracker.

Uses Ultralytics built-in ByteTrack to maintain persistent track IDs
across frames for detected desk objects.
"""

import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class TrackedObject:
    """A tracked object with persistent identity."""

    track_id: int
    class_name: str
    confidence: float
    bbox_xyxy: List[float]
    velocity: Tuple[float, float] = (0.0, 0.0)
    last_seen: datetime = field(default_factory=datetime.now)
    first_seen: datetime = field(default_factory=datetime.now)
    frames_tracked: int = 1

    @property
    def center(self) -> Tuple[float, float]:
        x1, y1, x2, y2 = self.bbox_xyxy
        return ((x1 + x2) / 2, (y1 + y2) / 2)


@dataclass
class TrackingEvent:
    """An event emitted when a tracked object changes state."""

    event_type: str  # OBJECT_ENTERED | OBJECT_LEFT | OBJECT_MOVED
    track_id: int
    class_name: str
    bbox_xyxy: List[float]
    timestamp: datetime = field(default_factory=datetime.now)


class DeskObjectTracker:
    """ByteTrack-based multi-object tracker for desk items.

    Wraps Ultralytics' built-in tracking to maintain persistent
    track IDs across video frames.
    """

    def __init__(
        self,
        model_name: str = "yolo11n.pt",
        confidence_threshold: float = 0.4,
        movement_threshold: float = 30.0,  # pixels — min center shift to emit MOVED
    ):
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold
        self.movement_threshold = movement_threshold
        self._model = None
        self._previous_tracks: Dict[int, TrackedObject] = {}
        self._active_tracks: Dict[int, TrackedObject] = {}
        self._mock_frame_count = 0

    def _load_model(self):
        if self._model is None:
            try:
                from ultralytics import YOLO

                logger.info(f"Loading YOLO model for tracking: {self.model_name}")
                self._model = YOLO(self.model_name)
                logger.info("Tracker model loaded successfully")
            except ImportError:
                logger.warning(
                    "ultralytics not installed — tracker will return mock data"
                )
            except Exception as e:
                logger.error(f"Failed to load tracker model: {e}")

    def track(
        self, frame: np.ndarray
    ) -> Tuple[List[TrackedObject], List[TrackingEvent]]:
        """Run detection + tracking on a frame.

        Returns:
            Tuple of (current_tracks, events).
        """
        self._load_model()

        if self._model is None:
            return self._mock_track(frame)

        from app.cv.detector import WORKSPACE_CLASSES

        results = self._model.track(
            frame,
            conf=self.confidence_threshold,
            classes=list(WORKSPACE_CLASSES.keys()),
            tracker="bytetrack.yaml",
            persist=True,
            verbose=False,
        )

        now = datetime.now()
        current_tracks: List[TrackedObject] = []
        current_ids = set()

        for result in results:
            if result.boxes is None or result.boxes.id is None:
                continue

            track_ids = result.boxes.id.int().cpu().tolist()
            boxes = result.boxes.xyxy.cpu().numpy()
            class_ids = result.boxes.cls.int().cpu().tolist()
            confs = result.boxes.conf.cpu().tolist()

            for tid, bbox, cid, conf in zip(track_ids, boxes, class_ids, confs):
                class_name = WORKSPACE_CLASSES.get(cid, f"class_{cid}")
                bbox_list = bbox.tolist()

                # Calculate velocity from previous frame
                velocity = (0.0, 0.0)
                if tid in self._previous_tracks:
                    prev = self._previous_tracks[tid]
                    prev_center = prev.center
                    curr_cx = (bbox_list[0] + bbox_list[2]) / 2
                    curr_cy = (bbox_list[1] + bbox_list[3]) / 2
                    velocity = (curr_cx - prev_center[0], curr_cy - prev_center[1])

                track = TrackedObject(
                    track_id=tid,
                    class_name=class_name,
                    confidence=conf,
                    bbox_xyxy=bbox_list,
                    velocity=velocity,
                    last_seen=now,
                    first_seen=(
                        self._previous_tracks[tid].first_seen
                        if tid in self._previous_tracks
                        else now
                    ),
                    frames_tracked=(
                        self._previous_tracks[tid].frames_tracked + 1
                        if tid in self._previous_tracks
                        else 1
                    ),
                )

                current_tracks.append(track)
                current_ids.add(tid)

        # Generate events
        events = self._generate_events(current_tracks, current_ids, now)

        # Update state
        self._previous_tracks = self._active_tracks.copy()
        self._active_tracks = {t.track_id: t for t in current_tracks}

        return current_tracks, events

    def _generate_events(
        self,
        current_tracks: List[TrackedObject],
        current_ids: set,
        now: datetime,
    ) -> List[TrackingEvent]:
        """Compare current vs previous tracks to emit state-change events."""
        events: List[TrackingEvent] = []
        previous_ids = set(self._active_tracks.keys())

        # New objects entering the scene
        for track in current_tracks:
            if track.track_id not in previous_ids:
                events.append(
                    TrackingEvent(
                        event_type="OBJECT_ENTERED",
                        track_id=track.track_id,
                        class_name=track.class_name,
                        bbox_xyxy=track.bbox_xyxy,
                        timestamp=now,
                    )
                )
            elif track.track_id in self._active_tracks:
                # Check if object moved significantly
                prev = self._active_tracks[track.track_id]
                prev_center = prev.center
                curr_center = track.center
                dist = (
                    (curr_center[0] - prev_center[0]) ** 2
                    + (curr_center[1] - prev_center[1]) ** 2
                ) ** 0.5

                if dist > self.movement_threshold:
                    events.append(
                        TrackingEvent(
                            event_type="OBJECT_MOVED",
                            track_id=track.track_id,
                            class_name=track.class_name,
                            bbox_xyxy=track.bbox_xyxy,
                            timestamp=now,
                        )
                    )

        # Objects that left the scene
        left_ids = previous_ids - current_ids
        for tid in left_ids:
            prev = self._active_tracks[tid]
            events.append(
                TrackingEvent(
                    event_type="OBJECT_LEFT",
                    track_id=tid,
                    class_name=prev.class_name,
                    bbox_xyxy=prev.bbox_xyxy,
                    timestamp=now,
                )
            )

        return events

    def _mock_track(
        self, frame: np.ndarray
    ) -> Tuple[List[TrackedObject], List[TrackingEvent]]:
        """Generate mock tracking data when YOLO is not available."""
        h, w = frame.shape[:2]
        now = datetime.now()
        self._mock_frame_count += 1

        # Simulate slight movement with noise
        import math

        offset = math.sin(self._mock_frame_count * 0.05) * 10

        mock_tracks = [
            TrackedObject(
                track_id=1,
                class_name="laptop",
                confidence=0.92,
                bbox_xyxy=[w * 0.2 + offset, h * 0.3, w * 0.7 + offset, h * 0.8],
                last_seen=now,
                frames_tracked=self._mock_frame_count,
            ),
            TrackedObject(
                track_id=2,
                class_name="keyboard",
                confidence=0.87,
                bbox_xyxy=[w * 0.25, h * 0.65, w * 0.65, h * 0.85],
                last_seen=now,
                frames_tracked=self._mock_frame_count,
            ),
            TrackedObject(
                track_id=3,
                class_name="cup",
                confidence=0.78,
                bbox_xyxy=[
                    w * 0.75 - offset * 0.5,
                    h * 0.2,
                    w * 0.85 - offset * 0.5,
                    h * 0.45,
                ],
                last_seen=now,
                frames_tracked=self._mock_frame_count,
            ),
            TrackedObject(
                track_id=4,
                class_name="cell_phone",
                confidence=0.81,
                bbox_xyxy=[w * 0.05, h * 0.4, w * 0.15, h * 0.6],
                last_seen=now,
                frames_tracked=self._mock_frame_count,
            ),
        ]

        events = self._generate_events(mock_tracks, {1, 2, 3, 4}, now)
        self._previous_tracks = self._active_tracks.copy()
        self._active_tracks = {t.track_id: t for t in mock_tracks}

        return mock_tracks, events

    def get_active_tracks(self) -> Dict[int, TrackedObject]:
        """Return currently active tracked objects."""
        return self._active_tracks.copy()
