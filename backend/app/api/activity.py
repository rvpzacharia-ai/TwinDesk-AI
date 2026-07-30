"""TwinDesk AI — Activity API Routes.

Endpoints for activity classification, history, and summaries.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.activity import ActivityOut, ActivitySummaryOut
from app.services.activity_classifier import activity_classifier

router = APIRouter(prefix="/api/activity", tags=["Activity"])


@router.get("/current", response_model=Optional[ActivityOut])
def get_current_activity(db: Session = Depends(get_db)):
    """Get the currently detected work activity."""
    return activity_classifier.get_current(db)


@router.get("/history", response_model=List[ActivityOut])
def get_activity_history(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get activity classification history."""
    return activity_classifier.get_history(db, hours=hours)


@router.get("/summary", response_model=ActivitySummaryOut)
def get_activity_summary(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get aggregated activity breakdown (for productivity pie chart)."""
    return activity_classifier.get_summary(db, hours=hours)
