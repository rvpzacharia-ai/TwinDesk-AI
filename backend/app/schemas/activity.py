"""TwinDesk AI — Activity Pydantic schemas."""

from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional, Dict


class ActivityOut(BaseModel):
    """Single activity classification."""

    id: int
    timestamp: datetime
    activity_type: str
    confidence: float
    duration_seconds: int
    objects_present: List[str] = []

    model_config = {"from_attributes": True}


class ActivitySummaryOut(BaseModel):
    """Aggregated activity breakdown."""

    breakdown: Dict[str, int]  # activity_type -> total_seconds
    total_tracked_seconds: int
    most_common_activity: Optional[str] = None
    sessions: List[ActivityOut] = []


class QueryRequest(BaseModel):
    """Natural language query input."""

    question: str


class QueryResponse(BaseModel):
    """Natural language query result."""

    question: str
    answer: str
    supporting_data: Optional[dict] = None
    timestamp: datetime


class DashboardStatsOut(BaseModel):
    """Aggregated dashboard statistics."""

    total_objects_tracked: int
    unique_object_types: int
    avg_posture_score: float
    current_posture_risk: str
    current_activity: Optional[str] = None
    total_active_minutes: int
    top_activity: Optional[str] = None
    objects_on_desk: int
