"""TwinDesk AI — Analytics API Routes.

Aggregated dashboard statistics and productivity metrics.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct

from app.database import get_db
from app.models.detected_object import DetectedObject
from app.models.posture_log import PostureLog
from app.models.activity_log import ActivityLog
from app.schemas.activity import DashboardStatsOut
from app.services.vision_pipeline import pipeline
from app.services.activity_classifier import activity_classifier

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardStatsOut)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get aggregated dashboard statistics."""
    today_start = datetime.now().replace(hour=0, minute=0, second=0)

    # Total unique tracked objects
    total_tracked = (
        db.query(func.count(distinct(DetectedObject.track_id))).scalar() or 0
    )

    # Unique object types
    unique_types = (
        db.query(func.count(distinct(DetectedObject.class_name))).scalar() or 0
    )

    # Average posture score (today)
    avg_posture = (
        db.query(func.avg(PostureLog.score))
        .filter(PostureLog.timestamp >= today_start)
        .scalar()
    )
    avg_posture = round(avg_posture, 1) if avg_posture else 75.0

    # Current posture risk
    posture = pipeline.current_posture
    current_risk = posture.risk_level if posture else "unknown"

    # Current activity
    current = activity_classifier.classify_current()
    current_activity = current["activity_type"] if current else None

    # Total active minutes (non-break activities)
    active_seconds = (
        db.query(func.sum(ActivityLog.duration_seconds))
        .filter(
            ActivityLog.timestamp >= today_start,
            ActivityLog.activity_type != "break",
        )
        .scalar()
    )
    active_minutes = int((active_seconds or 0) / 60)

    # Top activity today
    top_activity_row = (
        db.query(
            ActivityLog.activity_type,
            func.sum(ActivityLog.duration_seconds).label("total"),
        )
        .filter(
            ActivityLog.timestamp >= today_start,
            ActivityLog.activity_type != "break",
        )
        .group_by(ActivityLog.activity_type)
        .order_by(func.sum(ActivityLog.duration_seconds).desc())
        .first()
    )
    top_activity = top_activity_row[0] if top_activity_row else None

    # Current objects on desk
    desk_objects = len(
        [t for t in pipeline.current_tracks if t.class_name != "person"]
    )

    return DashboardStatsOut(
        total_objects_tracked=total_tracked,
        unique_object_types=unique_types,
        avg_posture_score=avg_posture,
        current_posture_risk=current_risk,
        current_activity=current_activity,
        total_active_minutes=active_minutes,
        top_activity=top_activity,
        objects_on_desk=desk_objects,
    )


@router.get("/productivity")
def get_productivity(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get productivity score and trends."""
    since = datetime.now() - timedelta(hours=hours)

    # Get activity breakdown
    activities = (
        db.query(
            ActivityLog.activity_type,
            func.sum(ActivityLog.duration_seconds).label("total_seconds"),
        )
        .filter(ActivityLog.timestamp >= since)
        .group_by(ActivityLog.activity_type)
        .all()
    )

    breakdown = {a[0]: a[1] for a in activities}
    total = sum(breakdown.values()) if breakdown else 1

    # Productive activities: coding, reading
    productive = breakdown.get("coding", 0) + breakdown.get("reading", 0)
    score = round((productive / total) * 100, 1) if total > 0 else 0

    # Get posture trend
    posture_data = (
        db.query(PostureLog.score, PostureLog.timestamp)
        .filter(PostureLog.timestamp >= since)
        .order_by(PostureLog.timestamp)
        .all()
    )

    posture_trend = [
        {"score": p[0], "timestamp": p[1].isoformat()} for p in posture_data
    ]

    return {
        "productivity_score": score,
        "activity_breakdown": breakdown,
        "total_tracked_seconds": total,
        "productive_seconds": productive,
        "posture_trend": posture_trend,
    }
