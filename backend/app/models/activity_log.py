"""TwinDesk AI — ActivityLog ORM model.

Stores classified work activity sessions.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, func
from app.database import Base


class ActivityLog(Base):
    """A classified work activity event."""

    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True, nullable=False)

    # Activity classification
    activity_type = Column(
        String(32), index=True, nullable=False
    )  # coding | reading | meeting | break | phone_use
    confidence = Column(Float, nullable=False, default=0.0)
    duration_seconds = Column(Integer, nullable=False, default=0)

    # JSON-encoded list of object names present during activity
    objects_present = Column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<ActivityLog(id={self.id}, activity={self.activity_type}, "
            f"dur={self.duration_seconds}s)>"
        )
