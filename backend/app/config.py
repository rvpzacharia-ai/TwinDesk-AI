"""TwinDesk AI — Configuration via pydantic-settings."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    # Camera
    camera_source: str = "0"
    detection_confidence: float = 0.4
    posture_sample_interval: int = 10  # seconds

    # Database
    database_url: str = "sqlite:///./twindesk.db"

    # LLM
    gemini_api_key: Optional[str] = None

    # YOLO
    yolo_model: str = "yolo11n.pt"

    # Performance
    process_every_n_frames: int = 2
    db_batch_interval: int = 30  # frames

    # CORS
    frontend_url: str = "http://localhost:5173"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @property
    def camera_source_parsed(self):
        """Return int if numeric (webcam index), else string (file path)."""
        try:
            return int(self.camera_source)
        except ValueError:
            return self.camera_source


settings = Settings()
