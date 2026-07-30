"""TwinDesk AI — Activity Classifier Service.

Rule-based + heuristic activity recognition using detected objects and posture.
Classifies: coding, reading, meeting, break, phone_use.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict

from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.activity_log import ActivityLog
from app.schemas.activity import ActivityOut, ActivitySummaryOut
from app.services.vision_pipeline import pipeline

logger = logging.getLogger(__name__)


class ActivityClassifier:
    """Rule-based workspace activity classifier.

    Uses detected objects + posture context to infer user activity.
    """

    def __init__(self):
        self._current_activity: Optional[str] = None
        self._activity_start: Optional[datetime] = None
        self._activity_confidence: float = 0.0

    def classify_current(self) -> Optional[Dict]:
        """Classify the current activity based on live pipeline data.

        Returns dict with activity_type, confidence, objects_present.
        """
        tracks = pipeline.current_tracks
        posture = pipeline.current_posture

        object_names = {t.class_name for t in tracks if t.class_name != "person"}
        has_person = any(t.class_name == "person" for t in tracks)

        # Rule-based classification with confidence scoring
        activity = "idle"
        confidence = 0.0

        if not has_person and not object_names:
            activity = "break"
            confidence = 0.9
        elif not has_person:
            activity = "break"
            confidence = 0.7
        elif "cell_phone" in object_names:
            # Check if phone is held (near face based on position)
            activity = "phone_use"
            confidence = 0.75
        elif "book" in object_names and (
            "laptop" not in object_names and "keyboard" not in object_names
        ):
            activity = "reading"
            confidence = 0.8
        elif ("laptop" in object_names or "tv_monitor" in object_names) and (
            "keyboard" in object_names or "mouse" in object_names
        ):
            # Coding/working at computer
            if posture and posture.risk_level in ("good", "attention"):
                activity = "coding"
                confidence = 0.85
            else:
                activity = "coding"
                confidence = 0.7
        elif "laptop" in object_names or "tv_monitor" in object_names:
            activity = "coding"
            confidence = 0.6
        elif has_person:
            # Person present but no clear work objects
            if "cup" in object_names or "bottle" in object_names:
                activity = "break"
                confidence = 0.5
            else:
                activity = "meeting"
                confidence = 0.4
        else:
            activity = "idle"
            confidence = 0.3

        return {
            "activity_type": activity,
            "confidence": confidence,
            "objects_present": list(object_names),
        }

    def save_activity(self, db: Session) -> Optional[ActivityLog]:
        """Classify and save the current activity to the database."""
        result = self.classify_current()
        if result is None:
            return None

        now = datetime.now()

        # Calculate duration if same activity continues
        duration = 0
        if (
            self._current_activity == result["activity_type"]
            and self._activity_start is not None
        ):
            duration = int((now - self._activity_start).total_seconds())
        else:
            # Activity changed — start new session
            self._current_activity = result["activity_type"]
            self._activity_start = now

        log = ActivityLog(
            timestamp=now,
            activity_type=result["activity_type"],
            confidence=result["confidence"],
            duration_seconds=duration,
            objects_present=json.dumps(result["objects_present"]),
        )

        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    def get_current(self, db: Session) -> Optional[ActivityOut]:
        """Get the most recent activity classification."""
        # Try live first
        result = self.classify_current()
        if result:
            now = datetime.now()
            duration = 0
            if self._activity_start:
                duration = int((now - self._activity_start).total_seconds())

            return ActivityOut(
                id=0,
                timestamp=now,
                activity_type=result["activity_type"],
                confidence=result["confidence"],
                duration_seconds=duration,
                objects_present=result["objects_present"],
            )

        # Fall back to DB
        log = db.query(ActivityLog).order_by(desc(ActivityLog.timestamp)).first()
        if log:
            return self._log_to_schema(log)
        return None

    def get_history(
        self, db: Session, hours: int = 24, limit: int = 500
    ) -> List[ActivityOut]:
        """Get activity history for the specified time window."""
        since = datetime.now() - timedelta(hours=hours)

        logs = (
            db.query(ActivityLog)
            .filter(ActivityLog.timestamp >= since)
            .order_by(ActivityLog.timestamp)
            .limit(limit)
            .all()
        )

        return [self._log_to_schema(log) for log in logs]

    def get_summary(self, db: Session, hours: int = 24) -> ActivitySummaryOut:
        """Get aggregated activity breakdown."""
        since = datetime.now() - timedelta(hours=hours)

        logs = (
            db.query(ActivityLog)
            .filter(ActivityLog.timestamp >= since)
            .order_by(ActivityLog.timestamp)
            .all()
        )

        # Build breakdown
        breakdown: Dict[str, int] = {}
        for log in logs:
            key = log.activity_type
            breakdown[key] = breakdown.get(key, 0) + max(
                log.duration_seconds, settings_posture_interval()
            )

        total_seconds = sum(breakdown.values())
        most_common = max(breakdown, key=breakdown.get) if breakdown else None

        sessions = [self._log_to_schema(log) for log in logs[-50:]]

        return ActivitySummaryOut(
            breakdown=breakdown,
            total_tracked_seconds=total_seconds,
            most_common_activity=most_common,
            sessions=sessions,
        )

    @staticmethod
    def _log_to_schema(log: ActivityLog) -> ActivityOut:
        objects = []
        if log.objects_present:
            try:
                objects = json.loads(log.objects_present)
            except json.JSONDecodeError:
                objects = []

        return ActivityOut(
            id=log.id,
            timestamp=log.timestamp,
            activity_type=log.activity_type,
            confidence=log.confidence,
            duration_seconds=log.duration_seconds,
            objects_present=objects,
        )


def settings_posture_interval() -> int:
    """Get the posture sample interval from settings."""
    from app.config import settings

    return settings.posture_sample_interval


activity_classifier = ActivityClassifier()
