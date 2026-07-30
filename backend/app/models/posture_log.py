"""TwinDesk AI — PostureLog ORM model.

Stores periodic posture snapshots with ergonomic risk scores.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, func
from app.database import Base


class PostureLog(Base):
    """A single posture assessment snapshot."""

    __tablename__ = "posture_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True, nullable=False)

    # Overall score 0-100 (100 = perfect posture)
    score = Column(Float, nullable=False)
    risk_level = Column(String(32), nullable=False)  # good | attention | poor

    # Key angles (degrees)
    neck_angle = Column(Float, nullable=True)
    shoulder_angle = Column(Float, nullable=True)
    trunk_angle = Column(Float, nullable=True)
    head_forward_angle = Column(Float, nullable=True)

    # JSON-encoded list of recommendation strings
    recommendations = Column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<PostureLog(id={self.id}, score={self.score}, "
            f"risk={self.risk_level})>"
        )
