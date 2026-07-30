"""TwinDesk AI — Natural Language Query Engine.

Accepts natural language questions about the workspace and uses an LLM
(Google Gemini) to generate contextual answers from live + historical data.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.config import settings
from app.models.detected_object import DetectedObject
from app.models.posture_log import PostureLog
from app.models.activity_log import ActivityLog
from app.services.vision_pipeline import pipeline
from app.services.object_locator import object_locator
from app.schemas.activity import QueryRequest, QueryResponse

logger = logging.getLogger(__name__)


class NLQueryEngine:
    """LLM-powered natural language query engine for workspace questions.

    Builds context from live pipeline data and DB history,
    then sends structured prompts to Google Gemini.
    """

    def __init__(self):
        self._model = None

    def _load_model(self):
        """Lazy-load Gemini client."""
        if self._model is None and settings.gemini_api_key:
            try:
                import google.generativeai as genai

                genai.configure(api_key=settings.gemini_api_key)
                self._model = genai.GenerativeModel("gemini-1.5-flash")
                logger.info("Gemini LLM loaded for NL queries")
            except ImportError:
                logger.warning("google-generativeai not installed")
            except Exception as e:
                logger.error(f"Failed to load Gemini: {e}")

    async def query(self, request: QueryRequest, db: Session) -> QueryResponse:
        """Process a natural language question about the workspace.

        Args:
            request: QueryRequest with the user's question.
            db: Database session.

        Returns:
            QueryResponse with the AI-generated answer.
        """
        question = request.question
        now = datetime.now()

        # Build workspace context
        context = self._build_context(db)

        # Check for direct object location queries
        object_result = self._check_object_query(question, db)
        if object_result:
            context["object_lookup"] = object_result

        # Generate answer
        answer = await self._generate_answer(question, context)

        return QueryResponse(
            question=question,
            answer=answer,
            supporting_data=context,
            timestamp=now,
        )

    def _build_context(self, db: Session) -> dict:
        """Build workspace context from live data and DB."""
        context = {}

        # Current objects on desk
        tracks = pipeline.current_tracks
        context["current_objects"] = [
            {
                "name": t.class_name,
                "zone": pipeline._compute_zone(t.bbox_xyxy, 640),
                "track_id": t.track_id,
            }
            for t in tracks
            if t.class_name != "person"
        ]

        # Current posture
        posture = pipeline.current_posture
        if posture:
            context["current_posture"] = {
                "score": posture.score,
                "risk_level": posture.risk_level,
                "recommendations": posture.recommendations,
            }

        # Recent activity (last hour)
        since = datetime.now() - timedelta(hours=1)
        recent_activities = (
            db.query(ActivityLog)
            .filter(ActivityLog.timestamp >= since)
            .order_by(desc(ActivityLog.timestamp))
            .limit(10)
            .all()
        )
        context["recent_activities"] = [
            {
                "type": a.activity_type,
                "duration": a.duration_seconds,
                "time": a.timestamp.strftime("%H:%M"),
            }
            for a in recent_activities
        ]

        # Posture summary (last 2 hours)
        since_2h = datetime.now() - timedelta(hours=2)
        avg_score = (
            db.query(func.avg(PostureLog.score))
            .filter(PostureLog.timestamp >= since_2h)
            .scalar()
        )
        context["avg_posture_score_2h"] = round(avg_score, 1) if avg_score else None

        # Object event count today
        today_start = datetime.now().replace(hour=0, minute=0, second=0)
        event_count = (
            db.query(func.count(DetectedObject.id))
            .filter(DetectedObject.timestamp >= today_start)
            .scalar()
        )
        context["total_events_today"] = event_count or 0

        return context

    def _check_object_query(self, question: str, db: Session) -> Optional[dict]:
        """Check if the question is about finding a specific object."""
        question_lower = question.lower()

        # Common object search patterns
        search_objects = [
            "phone",
            "cell_phone",
            "laptop",
            "keyboard",
            "mouse",
            "book",
            "cup",
            "bottle",
            "remote",
            "scissors",
            "clock",
        ]

        for obj in search_objects:
            display_name = obj.replace("_", " ")
            if display_name in question_lower or obj in question_lower:
                # Map common names to class names
                class_name = obj
                if obj == "phone":
                    class_name = "cell_phone"
                return object_locator.find_object(db, class_name)

        return None

    async def _generate_answer(self, question: str, context: dict) -> str:
        """Generate an answer using the LLM or rule-based fallback."""
        self._load_model()

        if self._model is not None:
            return await self._llm_answer(question, context)
        else:
            return self._fallback_answer(question, context)

    async def _llm_answer(self, question: str, context: dict) -> str:
        """Generate answer via Google Gemini."""
        prompt = f"""You are TwinDesk AI, an intelligent workspace assistant.
You have access to real-time data from a desk camera system that tracks objects,
monitors posture, and classifies work activities.

CURRENT WORKSPACE STATE:
{json.dumps(context, indent=2, default=str)}

USER QUESTION: {question}

Provide a helpful, concise answer based on the workspace data above.
If the data doesn't contain enough information, say so honestly.
Use a friendly, professional tone. Keep your answer under 150 words."""

        try:
            response = self._model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return self._fallback_answer(question, context)

    def _fallback_answer(self, question: str, context: dict) -> str:
        """Rule-based fallback when LLM is not available."""
        question_lower = question.lower()

        # Object location queries
        if context.get("object_lookup"):
            return context["object_lookup"].get(
                "message", "I couldn't find that object."
            )

        # Posture queries
        if any(w in question_lower for w in ["posture", "sitting", "ergonomic", "back"]):
            posture = context.get("current_posture")
            if posture:
                score = posture["score"]
                risk = posture["risk_level"]
                recs = "; ".join(posture.get("recommendations", []))
                return (
                    f"Your current posture score is {score:.0f}/100 ({risk}). "
                    f"Recommendations: {recs}"
                )
            avg = context.get("avg_posture_score_2h")
            if avg:
                return f"Your average posture score over the last 2 hours is {avg}/100."
            return "No posture data available yet — make sure the camera can see you."

        # Activity queries
        if any(
            w in question_lower
            for w in ["doing", "activity", "coding", "working", "productive"]
        ):
            activities = context.get("recent_activities", [])
            if activities:
                latest = activities[0]
                return (
                    f"Your current activity is: {latest['type']}. "
                    f"In the last hour, I've recorded {len(activities)} activity samples."
                )
            return "No activity data recorded yet."

        # Desk overview
        if any(w in question_lower for w in ["desk", "workspace", "what's on"]):
            objects = context.get("current_objects", [])
            if objects:
                names = ", ".join(
                    f"{o['name']} ({o['zone']})" for o in objects
                )
                return f"I can see {len(objects)} items on your desk: {names}."
            return "I don't see any objects on your desk right now."

        # General
        objects = context.get("current_objects", [])
        posture = context.get("current_posture")
        obj_count = len(objects)
        posture_str = (
            f"Posture score: {posture['score']:.0f}/100."
            if posture
            else "No posture data."
        )

        return (
            f"I'm TwinDesk AI, your workspace assistant. "
            f"Currently tracking {obj_count} objects on your desk. {posture_str} "
            f"Ask me about specific objects, your posture, or work activities!"
        )


nl_query_engine = NLQueryEngine()
