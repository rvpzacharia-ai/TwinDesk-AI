"""TwinDesk AI — Object Locator Service.

Queries historical detection data to help users find misplaced items
and visualize object movement trails.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import desc, func, distinct

from app.models.detected_object import DetectedObject
from app.schemas.detection import (
    DetectionOut,
    DetectionHistoryOut,
    CurrentObjectsOut,
    TimelineEventOut,
    BoundingBox,
)
from app.services.vision_pipeline import pipeline

logger = logging.getLogger(__name__)


class ObjectLocator:
    """Locates objects using live tracking and historical database records."""

    def get_current_objects(self, db: Session) -> CurrentObjectsOut:
        """Get all currently visible objects from the live pipeline."""
        tracks = pipeline.current_tracks
        now = datetime.now()

        objects = []
        for t in tracks:
            if t.class_name == "person":
                continue
            objects.append(
                DetectionOut(
                    id=0,
                    track_id=t.track_id,
                    class_name=t.class_name,
                    confidence=t.confidence,
                    bbox=BoundingBox(
                        x1=t.bbox_xyxy[0],
                        y1=t.bbox_xyxy[1],
                        x2=t.bbox_xyxy[2],
                        y2=t.bbox_xyxy[3],
                    ),
                    zone=pipeline._compute_zone(t.bbox_xyxy, 640),
                    event_type="DETECTED",
                    timestamp=t.last_seen,
                )
            )

        return CurrentObjectsOut(
            objects=objects,
            total_count=len(objects),
            timestamp=now,
        )

    def get_object_history(
        self,
        db: Session,
        object_name: str,
        hours: int = 24,
        limit: int = 200,
    ) -> Optional[DetectionHistoryOut]:
        """Get movement history for a specific object type.

        Returns position trail with timestamps for trajectory visualization.
        """
        since = datetime.now() - timedelta(hours=hours)

        records = (
            db.query(DetectedObject)
            .filter(
                DetectedObject.class_name == object_name,
                DetectedObject.timestamp >= since,
            )
            .order_by(DetectedObject.timestamp)
            .limit(limit)
            .all()
        )

        if not records:
            return None

        # Use the most common track_id for this object type
        track_ids = [r.track_id for r in records]
        most_common_tid = max(set(track_ids), key=track_ids.count)

        positions = [
            BoundingBox(x1=r.bbox_x1, y1=r.bbox_y1, x2=r.bbox_x2, y2=r.bbox_y2)
            for r in records
        ]
        timestamps = [r.timestamp for r in records]
        zones = [r.zone for r in records]

        return DetectionHistoryOut(
            class_name=object_name,
            track_id=most_common_tid,
            positions=positions,
            timestamps=timestamps,
            zones=zones,
            last_seen=timestamps[-1] if timestamps else datetime.now(),
        )

    def get_timeline(
        self,
        db: Session,
        hours: int = 24,
        event_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[TimelineEventOut]:
        """Get chronological object events for timeline visualization."""
        since = datetime.now() - timedelta(hours=hours)

        query = db.query(DetectedObject).filter(DetectedObject.timestamp >= since)

        if event_type:
            query = query.filter(DetectedObject.event_type == event_type)

        records = query.order_by(desc(DetectedObject.timestamp)).limit(limit).all()

        return [
            TimelineEventOut(
                track_id=r.track_id,
                class_name=r.class_name,
                event_type=r.event_type,
                zone=r.zone,
                timestamp=r.timestamp,
                confidence=r.confidence,
            )
            for r in records
        ]

    def find_object(
        self, db: Session, object_name: str
    ) -> Optional[Dict]:
        """Find the last known location of a specific object.

        Returns zone, position, and timestamp information.
        """
        # Check live tracks first
        for t in pipeline.current_tracks:
            if t.class_name == object_name:
                zone = pipeline._compute_zone(t.bbox_xyxy, 640)
                return {
                    "found": True,
                    "source": "live",
                    "class_name": object_name,
                    "zone": zone,
                    "bbox": t.bbox_xyxy,
                    "confidence": t.confidence,
                    "timestamp": t.last_seen.isoformat(),
                    "message": f"Your {object_name} is currently visible on the {zone} side of the desk.",
                }

        # Fall back to database
        record = (
            db.query(DetectedObject)
            .filter(DetectedObject.class_name == object_name)
            .order_by(desc(DetectedObject.timestamp))
            .first()
        )

        if record:
            return {
                "found": True,
                "source": "history",
                "class_name": object_name,
                "zone": record.zone,
                "bbox": [
                    record.bbox_x1,
                    record.bbox_y1,
                    record.bbox_x2,
                    record.bbox_y2,
                ],
                "confidence": record.confidence,
                "timestamp": record.timestamp.isoformat(),
                "message": f"Your {object_name} was last seen on the {record.zone} side of the desk at {record.timestamp.strftime('%H:%M')}.",
            }

        return {
            "found": False,
            "class_name": object_name,
            "message": f"No record of a {object_name} on your desk.",
        }

    def get_unique_object_types(self, db: Session) -> List[str]:
        """Get all unique object types ever detected."""
        result = db.query(distinct(DetectedObject.class_name)).all()
        return [r[0] for r in result]

    def get_object_count(self, db: Session) -> int:
        """Get total number of tracked objects."""
        return db.query(func.count(distinct(DetectedObject.track_id))).scalar() or 0


object_locator = ObjectLocator()
