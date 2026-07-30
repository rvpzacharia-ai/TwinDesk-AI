"""TwinDesk AI — Detection Pydantic schemas."""

from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional


class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float


class DetectionOut(BaseModel):
    id: int
    track_id: int
    class_name: str
    confidence: float
    bbox: BoundingBox
    zone: Optional[str] = None
    event_type: str
    timestamp: datetime

    model_config = {"from_attributes": True}


class CurrentObjectsOut(BaseModel):
    """Snapshot of all currently visible objects."""

    objects: List[DetectionOut]
    total_count: int
    timestamp: datetime


class DetectionHistoryOut(BaseModel):
    """Movement history for a specific object."""

    class_name: str
    track_id: int
    positions: List[BoundingBox]
    timestamps: List[datetime]
    zones: List[Optional[str]]
    last_seen: datetime


class TimelineEventOut(BaseModel):
    """A single timeline entry."""

    track_id: int
    class_name: str
    event_type: str
    zone: Optional[str]
    timestamp: datetime
    confidence: float

    model_config = {"from_attributes": True}
