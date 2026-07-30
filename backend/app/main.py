"""TwinDesk AI — FastAPI Application Factory.

Main entry point. Configures CORS, lifespan, and mounts all routers.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.services.vision_pipeline import pipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown hooks."""
    # Startup
    logger.info("🚀 TwinDesk AI starting up...")
    init_db()
    logger.info("✅ Database initialized")

    # Start vision pipeline in background
    pipeline_task = asyncio.create_task(pipeline.start())
    logger.info("📷 Vision pipeline started")

    yield

    # Shutdown
    logger.info("🛑 TwinDesk AI shutting down...")
    pipeline.stop()
    pipeline_task.cancel()
    try:
        await pipeline_task
    except asyncio.CancelledError:
        pass
    logger.info("👋 Goodbye!")


app = FastAPI(
    title="TwinDesk AI",
    description=(
        "Intelligent Digital Twin Workspace — AI-powered real-time workspace "
        "analysis with object tracking, posture monitoring, and activity recognition."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routers
from app.api.stream import router as stream_router
from app.api.detections import router as detections_router
from app.api.posture import router as posture_router
from app.api.activity import router as activity_router
from app.api.analytics import router as analytics_router
from app.api.query import router as query_router

app.include_router(stream_router)
app.include_router(detections_router)
app.include_router(posture_router)
app.include_router(activity_router)
app.include_router(analytics_router)
app.include_router(query_router)


@app.get("/", tags=["Health"])
def root():
    """Health check endpoint."""
    return {
        "status": "running",
        "service": "TwinDesk AI",
        "version": "1.0.0",
        "pipeline_active": pipeline.is_running,
        "frames_processed": pipeline.frame_count,
    }


@app.get("/api/status", tags=["Health"])
def get_status():
    """Detailed system status."""
    tracks = pipeline.current_tracks
    posture = pipeline.current_posture

    return {
        "pipeline": {
            "running": pipeline.is_running,
            "frames_processed": pipeline.frame_count,
            "active_tracks": len(tracks),
        },
        "posture": (
            {
                "score": posture.score,
                "risk_level": posture.risk_level,
            }
            if posture
            else None
        ),
        "tracked_objects": [
            {"track_id": t.track_id, "class": t.class_name}
            for t in tracks
        ],
    }
