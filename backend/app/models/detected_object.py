"""TwinDesk AI — DetectedObject ORM model.

Stores every significant detection/tracking event for desk objects.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, func
from app.database import Base


class DetectedObject(Base):
    """A single object detection / tracking event."""

    __tablename__ = "detected_objects"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    track_id = Column(Integer, index=True, nullable=False)
    class_name = Column(String(64), index=True, nullable=False)
    confidence = Column(Float, nullable=False)

    # Bounding box (xyxy format, normalised 0-1 relative to frame)
    bbox_x1 = Column(Float, nullable=False)
    bbox_y1 = Column(Float, nullable=False)
    bbox_x2 = Column(Float, nullable=False)
    bbox_y2 = Column(Float, nullable=False)

    # Desk zone label
    zone = Column(String(32), nullable=True)

    # Event metadata
    event_type = Column(
        String(32), nullable=False, default="DETECTED"
    )  # DETECTED | MOVED | LEFT
    frame_number = Column(Integer, nullable=True)
    timestamp = Column(DateTime, server_default=func.now(), index=True, nullable=False)

    def __repr__(self) -> str:
        return (
            f"<DetectedObject(id={self.id}, track_id={self.track_id}, "
            f"class={self.class_name}, event={self.event_type})>"
        )
