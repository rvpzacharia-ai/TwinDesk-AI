"""TwinDesk AI — Detection API Routes.

CRUD endpoints for object detections and tracking data.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.detection import (
    CurrentObjectsOut,
    DetectionHistoryOut,
    TimelineEventOut,
)
from app.services.object_locator import object_locator

router = APIRouter(prefix="/api/detections", tags=["Detections"])


@router.get("/current", response_model=CurrentObjectsOut)
def get_current_objects(db: Session = Depends(get_db)):
    """Get all currently visible objects from the live camera feed."""
    return object_locator.get_current_objects(db)


@router.get("/history/{object_name}", response_model=Optional[DetectionHistoryOut])
def get_object_history(
    object_name: str,
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get movement history for a specific object type.

    Returns position trail with timestamps for trajectory visualization.
    """
    return object_locator.get_object_history(db, object_name, hours=hours)


@router.get("/timeline", response_model=List[TimelineEventOut])
def get_timeline(
    hours: int = Query(default=24, ge=1, le=168),
    event_type: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get chronological object events for timeline visualization."""
    return object_locator.get_timeline(db, hours=hours, event_type=event_type, limit=limit)


@router.get("/find/{object_name}")
def find_object(object_name: str, db: Session = Depends(get_db)):
    """Find the last known location of a specific object.

    Checks live feed first, then falls back to historical data.
    """
    return object_locator.find_object(db, object_name)


@router.get("/types", response_model=List[str])
def get_object_types(db: Session = Depends(get_db)):
    """Get all unique object types ever detected."""
    return object_locator.get_unique_object_types(db)
