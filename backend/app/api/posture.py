"""TwinDesk AI — Posture API Routes.

Endpoints for posture monitoring, history, and recommendations.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.posture import PostureOut, PostureHistoryOut
from app.services.posture_analyzer import posture_analyzer

router = APIRouter(prefix="/api/posture", tags=["Posture"])


@router.get("/current", response_model=Optional[PostureOut])
def get_current_posture(db: Session = Depends(get_db)):
    """Get the latest posture assessment."""
    return posture_analyzer.get_current(db)


@router.get("/history", response_model=PostureHistoryOut)
def get_posture_history(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get posture data over time for chart visualization."""
    return posture_analyzer.get_history(db, hours=hours)


@router.get("/recommendations", response_model=List[str])
def get_recommendations(db: Session = Depends(get_db)):
    """Get current ergonomic recommendations."""
    return posture_analyzer.get_recommendations(db)
