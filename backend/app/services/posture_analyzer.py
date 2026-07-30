"""TwinDesk AI — Posture Analyzer Service.

Samples posture from the vision pipeline and stores historical data.
Provides aggregated posture analytics.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.models.posture_log import PostureLog
from app.schemas.posture import PostureOut, PostureHistoryOut
from app.services.vision_pipeline import pipeline

logger = logging.getLogger(__name__)


class PostureAnalyzer:
    """Handles posture data storage, retrieval, and analytics."""

    def save_snapshot(self, db: Session) -> Optional[PostureLog]:
        """Save the current posture snapshot from the pipeline to the database."""
        posture = pipeline.current_posture
        if posture is None:
            return None

        log = PostureLog(
            timestamp=posture.timestamp,
            score=posture.score,
            risk_level=posture.risk_level,
            neck_angle=posture.angles.get("neck_angle"),
            shoulder_angle=posture.angles.get("shoulder_angle"),
            trunk_angle=posture.angles.get("trunk_angle"),
            head_forward_angle=posture.angles.get("head_forward_angle"),
            recommendations=json.dumps(posture.recommendations),
        )

        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    def get_current(self, db: Session) -> Optional[PostureOut]:
        """Get the most recent posture entry."""
        log = db.query(PostureLog).order_by(desc(PostureLog.timestamp)).first()
        if log is None:
            # Fall back to live pipeline data
            posture = pipeline.current_posture
            if posture:
                return PostureOut(
                    id=0,
                    timestamp=posture.timestamp,
                    score=posture.score,
                    risk_level=posture.risk_level,
                    neck_angle=posture.angles.get("neck_angle"),
                    shoulder_angle=posture.angles.get("shoulder_angle"),
                    trunk_angle=posture.angles.get("trunk_angle"),
                    head_forward_angle=posture.angles.get("head_forward_angle"),
                    recommendations=posture.recommendations,
                )
            return None

        return self._log_to_schema(log)

    def get_history(
        self,
        db: Session,
        hours: int = 24,
        limit: int = 500,
    ) -> PostureHistoryOut:
        """Get posture history for the specified time window."""
        since = datetime.now() - timedelta(hours=hours)

        logs = (
            db.query(PostureLog)
            .filter(PostureLog.timestamp >= since)
            .order_by(PostureLog.timestamp)
            .limit(limit)
            .all()
        )

        entries = [self._log_to_schema(log) for log in logs]

        scores = [e.score for e in entries] if entries else [0.0]

        return PostureHistoryOut(
            entries=entries,
            avg_score=round(sum(scores) / len(scores), 1),
            worst_score=min(scores),
            best_score=max(scores),
            total_entries=len(entries),
        )

    def get_recommendations(self, db: Session) -> List[str]:
        """Get current ergonomic recommendations."""
        # Live from pipeline first
        posture = pipeline.current_posture
        if posture:
            return posture.recommendations

        # Fall back to latest DB entry
        log = db.query(PostureLog).order_by(desc(PostureLog.timestamp)).first()
        if log and log.recommendations:
            return json.loads(log.recommendations)

        return ["No posture data available — ensure camera is active"]

    @staticmethod
    def _log_to_schema(log: PostureLog) -> PostureOut:
        """Convert a PostureLog ORM object to a Pydantic schema."""
        recs = []
        if log.recommendations:
            try:
                recs = json.loads(log.recommendations)
            except json.JSONDecodeError:
                recs = [log.recommendations]

        return PostureOut(
            id=log.id,
            timestamp=log.timestamp,
            score=log.score,
            risk_level=log.risk_level,
            neck_angle=log.neck_angle,
            shoulder_angle=log.shoulder_angle,
            trunk_angle=log.trunk_angle,
            head_forward_angle=log.head_forward_angle,
            recommendations=recs,
        )


posture_analyzer = PostureAnalyzer()
