"""TwinDesk AI — Natural Language Query API Route.

Endpoint for natural language workspace questions.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.activity import QueryRequest, QueryResponse
from app.services.nl_query import nl_query_engine

router = APIRouter(prefix="/api", tags=["Query"])


@router.post("/query", response_model=QueryResponse)
async def query_workspace(
    request: QueryRequest,
    db: Session = Depends(get_db),
):
    """Ask a natural language question about your workspace.

    Examples:
    - "Where is my phone?"
    - "How long have I been coding today?"
    - "What's my posture score?"
    - "What items are on my desk?"
    """
    return await nl_query_engine.query(request, db)
