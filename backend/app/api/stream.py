"""TwinDesk AI — WebSocket Live Feed.

Streams annotated video frames and detection metadata to connected clients.
"""

import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.vision_pipeline import pipeline

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/live")
async def websocket_live_feed(websocket: WebSocket):
    """WebSocket endpoint for live camera feed with detection overlay.

    Protocol:
    1. Server sends JSON text message with frame metadata (tracks, posture)
    2. Server sends binary message with JPEG-encoded annotated frame
    3. Repeat
    """
    await websocket.accept()
    pipeline.register_client(websocket)

    try:
        while True:
            # Keep connection alive — listen for client messages (e.g., ping)
            data = await websocket.receive_text()
            # Client can send commands if needed
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected normally")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        pipeline.unregister_client(websocket)
