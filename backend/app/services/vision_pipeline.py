"""TwinDesk AI — Vision Pipeline Orchestrator.

Main processing loop: reads camera frames, runs detection + tracking + pose,
pushes annotated frames to WebSocket clients, and batches DB writes.
"""

import asyncio
import logging
import time
import json
from typing import List, Dict, Set, Optional
from datetime import datetime

import cv2
import numpy as np

from app.config import settings
from app.cv.tracker import DeskObjectTracker, TrackedObject, TrackingEvent
from app.cv.pose import PoseEstimator, PostureSnapshot
from app.database import SessionLocal
from app.models.detected_object import DetectedObject

logger = logging.getLogger(__name__)


class VisionPipeline:
    """Orchestrates the full CV pipeline for real-time workspace analysis.

    - Reads frames from camera
    - Runs YOLO11 + ByteTrack for object tracking
    - Runs MediaPipe Pose for posture estimation
    - Annotates frames with detections
    - Pushes frames + data to WebSocket clients
    - Batches detection writes to database
    """

    def __init__(self):
        self.tracker = DeskObjectTracker(
            model_name=settings.yolo_model,
            confidence_threshold=settings.detection_confidence,
        )
        self.pose_estimator = PoseEstimator()

        # State
        self._running = False
        self._cap: Optional[cv2.VideoCapture] = None
        self._frame_count = 0
        self._ws_clients: Set = set()
        self._current_tracks: List[TrackedObject] = []
        self._current_posture: Optional[PostureSnapshot] = None
        self._last_posture_time = 0.0
        self._detection_batch: List[Dict] = []
        self._latest_frame: Optional[np.ndarray] = None
        self._latest_annotated_frame: Optional[bytes] = None

    async def start(self):
        """Start the vision pipeline as an async background task."""
        if self._running:
            logger.warning("Pipeline already running")
            return

        self._running = True
        logger.info(
            f"Starting vision pipeline with camera: {settings.camera_source_parsed}"
        )

        self._cap = cv2.VideoCapture(settings.camera_source_parsed)
        if not self._cap.isOpened():
            logger.error("Failed to open camera — running in mock mode")
            self._cap = None

        try:
            await self._processing_loop()
        except Exception as e:
            logger.error(f"Pipeline error: {e}")
        finally:
            self.stop()

    def stop(self):
        """Stop the pipeline and release resources."""
        self._running = False
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self.pose_estimator.close()
        logger.info("Vision pipeline stopped")

    async def _processing_loop(self):
        """Main frame processing loop."""
        while self._running:
            frame = self._read_frame()
            if frame is None:
                await asyncio.sleep(0.033)  # ~30fps wait
                continue

            self._frame_count += 1

            # Skip frames for performance
            if self._frame_count % settings.process_every_n_frames != 0:
                await asyncio.sleep(0.001)
                continue

            # Run tracking
            tracks, events = self.tracker.track(frame)
            self._current_tracks = tracks

            # Run posture estimation (at configured interval)
            current_time = time.time()
            if (
                current_time - self._last_posture_time
                >= settings.posture_sample_interval
            ):
                self._current_posture = self.pose_estimator.estimate(frame)
                self._last_posture_time = current_time

            # Annotate frame
            annotated = self._annotate_frame(frame, tracks)
            self._latest_frame = frame.copy()

            # Encode to JPEG for WebSocket
            _, buffer = cv2.imencode(
                ".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 75]
            )
            self._latest_annotated_frame = buffer.tobytes()

            # Batch detection events for DB
            self._batch_detections(tracks, events)

            # Flush to DB periodically
            if self._frame_count % settings.db_batch_interval == 0:
                await self._flush_detections()

            # Push to WebSocket clients
            await self._push_to_clients(tracks)

            # Yield control to event loop
            await asyncio.sleep(0.001)

    def _read_frame(self) -> Optional[np.ndarray]:
        """Read a frame from the camera or generate a mock frame."""
        if self._cap is not None and self._cap.isOpened():
            ret, frame = self._cap.read()
            if ret:
                return frame

        # Mock frame for development (gradient desk image)
        mock = np.zeros((480, 640, 3), dtype=np.uint8)
        # Dark desk-like gradient
        for y in range(480):
            mock[y, :] = [
                int(30 + y * 0.1),
                int(25 + y * 0.08),
                int(20 + y * 0.05),
            ]
        # Add timestamp
        cv2.putText(
            mock,
            f"MOCK FEED - {datetime.now().strftime('%H:%M:%S')}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 212, 255),
            2,
        )
        return mock

    def _annotate_frame(
        self, frame: np.ndarray, tracks: List[TrackedObject]
    ) -> np.ndarray:
        """Draw bounding boxes and labels on the frame."""
        annotated = frame.copy()

        # Color palette for different classes
        colors = {
            "laptop": (255, 100, 0),
            "keyboard": (0, 255, 150),
            "mouse": (150, 255, 0),
            "cell_phone": (0, 150, 255),
            "cup": (255, 200, 0),
            "bottle": (200, 0, 255),
            "book": (100, 200, 255),
            "tv_monitor": (255, 50, 100),
            "person": (0, 255, 255),
            "clock": (255, 150, 150),
            "remote": (150, 150, 255),
            "scissors": (255, 100, 150),
            "chair": (100, 255, 200),
        }
        default_color = (200, 200, 200)

        for track in tracks:
            color = colors.get(track.class_name, default_color)
            x1, y1, x2, y2 = [int(v) for v in track.bbox_xyxy]

            # Bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

            # Label background
            label = f"#{track.track_id} {track.class_name} {track.confidence:.0%}"
            (tw, th), _ = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            cv2.rectangle(
                annotated, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1
            )

            # Label text
            cv2.putText(
                annotated,
                label,
                (x1 + 2, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 0),
                1,
            )

        # Posture indicator
        if self._current_posture:
            p = self._current_posture
            posture_color = {
                "good": (0, 255, 100),
                "attention": (0, 200, 255),
                "poor": (0, 50, 255),
            }.get(p.risk_level, (200, 200, 200))

            cv2.putText(
                annotated,
                f"Posture: {p.score:.0f}/100 [{p.risk_level.upper()}]",
                (10, annotated.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                posture_color,
                2,
            )

        return annotated

    def _batch_detections(
        self, tracks: List[TrackedObject], events: List[TrackingEvent]
    ):
        """Accumulate detection events for batch DB write."""
        for event in events:
            frame_w = 640
            zone = self._compute_zone(event.bbox_xyxy, frame_w)
            self._detection_batch.append(
                {
                    "track_id": event.track_id,
                    "class_name": event.class_name,
                    "confidence": 0.0,
                    "bbox_x1": event.bbox_xyxy[0],
                    "bbox_y1": event.bbox_xyxy[1],
                    "bbox_x2": event.bbox_xyxy[2],
                    "bbox_y2": event.bbox_xyxy[3],
                    "zone": zone,
                    "event_type": event.event_type,
                    "frame_number": self._frame_count,
                    "timestamp": event.timestamp,
                }
            )

    @staticmethod
    def _compute_zone(bbox_xyxy: List[float], frame_width: float) -> str:
        """Map bounding box center to a desk zone name."""
        cx = (bbox_xyxy[0] + bbox_xyxy[2]) / 2
        ratio = cx / frame_width if frame_width > 0 else 0.5

        if ratio < 0.33:
            return "left"
        elif ratio < 0.66:
            return "center"
        else:
            return "right"

    async def _flush_detections(self):
        """Write batched detections to the database."""
        if not self._detection_batch:
            return

        batch = self._detection_batch.copy()
        self._detection_batch.clear()

        def _db_write():
            db = SessionLocal()
            try:
                for det in batch:
                    db.add(DetectedObject(**det))
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"DB write error: {e}")
            finally:
                db.close()

        # Run in thread to not block async loop
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _db_write)

    async def _push_to_clients(self, tracks: List[TrackedObject]):
        """Send annotated frame + metadata to all connected WebSocket clients."""
        if not self._ws_clients or self._latest_annotated_frame is None:
            return

        # Prepare metadata JSON
        metadata = {
            "type": "frame_data",
            "frame_number": self._frame_count,
            "timestamp": datetime.now().isoformat(),
            "tracks": [
                {
                    "track_id": t.track_id,
                    "class_name": t.class_name,
                    "confidence": round(t.confidence, 3),
                    "bbox": t.bbox_xyxy,
                    "zone": self._compute_zone(t.bbox_xyxy, 640),
                }
                for t in tracks
            ],
            "posture": (
                {
                    "score": round(self._current_posture.score, 1),
                    "risk_level": self._current_posture.risk_level,
                    "recommendations": self._current_posture.recommendations,
                }
                if self._current_posture
                else None
            ),
        }

        disconnected = set()
        for ws in self._ws_clients:
            try:
                # Send metadata as JSON, then frame as binary
                await ws.send_text(json.dumps(metadata))
                await ws.send_bytes(self._latest_annotated_frame)
            except Exception:
                disconnected.add(ws)

        self._ws_clients -= disconnected

    def register_client(self, ws):
        """Register a WebSocket client to receive frames."""
        self._ws_clients.add(ws)
        logger.info(f"WebSocket client connected (total: {len(self._ws_clients)})")

    def unregister_client(self, ws):
        """Unregister a WebSocket client."""
        self._ws_clients.discard(ws)
        logger.info(f"WebSocket client disconnected (total: {len(self._ws_clients)})")

    @property
    def current_tracks(self) -> List[TrackedObject]:
        return self._current_tracks

    @property
    def current_posture(self) -> Optional[PostureSnapshot]:
        return self._current_posture

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def frame_count(self) -> int:
        return self._frame_count


# Global singleton
pipeline = VisionPipeline()
