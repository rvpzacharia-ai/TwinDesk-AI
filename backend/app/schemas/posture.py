"""TwinDesk AI — Posture Pydantic schemas."""

from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional


class PostureOut(BaseModel):
    """Single posture snapshot."""

    id: int
    timestamp: datetime
    score: float
    risk_level: str
    neck_angle: Optional[float] = None
    shoulder_angle: Optional[float] = None
    trunk_angle: Optional[float] = None
    head_forward_angle: Optional[float] = None
    recommendations: List[str] = []

    model_config = {"from_attributes": True}


class PostureHistoryOut(BaseModel):
    """Posture data over time (for charts)."""

    entries: List[PostureOut]
    avg_score: float
    worst_score: float
    best_score: float
    total_entries: int
