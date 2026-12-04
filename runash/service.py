"""In-memory event-driven service composing RunAsh demo components."""

from datetime import datetime, timezone
from threading import RLock
from typing import Any, Dict, Optional
from uuid import uuid4

from .agent import CommerceAgent
from .models import CommerceEvent, LiveSession
from .synthesis import ScenePlanner

ALLOWED_EVENT_TYPES = {
    "viewer_question",
    "product_view",
    "add_to_cart",
    "low_inventory",
    "product_demo",
    "silence",
}
MAX_SESSIONS = 500
MAX_EVENTS_PER_SESSION = 100
MAX_PRODUCT_CONTEXT_LENGTH = 2000


class RunAshError(Exception):
    """Base service error with an HTTP-friendly status code."""

    status_code = 400


class NotFoundError(RunAshError):
    status_code = 404


class ConflictError(RunAshError):
    status_code = 409


class RunAshService:
    """Thread-safe, in-memory MVP service. State is lost on process restart."""

    def __init__(self, planner: Optional[ScenePlanner] = None, agent: Optional[CommerceAgent] = None) -> None:
        self._sessions: Dict[str, LiveSession] = {}
        self._lock = RLock()
        self.planner = planner or ScenePlanner()
        self.agent = agent or CommerceAgent()

    def create_session(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        product_id = self._required_text(payload, "product_id")
        product_name = self._required_text(payload, "product_name")
        product_context = payload.get("product_context", "")
        if not isinstance(product_context, str):
            raise ValueError("product_context must be a string")
        if len(product_context) > MAX_PRODUCT_CONTEXT_LENGTH:
            raise ValueError(f"product_context must be at most {MAX_PRODUCT_CONTEXT_LENGTH} characters")
        with self._lock:
            if len(self._sessions) >= MAX_SESSIONS:
                raise ConflictError("session capacity reached")
            session = LiveSession(str(uuid4()), product_id, product_name, product_context.strip())
            self._sessions[session.session_id] = session
            return session.to_dict()

    def get_session(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            return self._get(session_id).to_dict()

    def add_event(self, session_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        event_type = self._required_text(payload, "type")
        if event_type not in ALLOWED_EVENT_TYPES:
            raise ValueError("type must be one of: " + ", ".join(sorted(ALLOWED_EVENT_TYPES)))
        text = payload.get("text", "")
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        if len(text) > 2000:
            raise ValueError("text must be at most 2000 characters")
        with self._lock:
            session = self._get(session_id)
            event = CommerceEvent(
                event_id=str(uuid4()),
                session_id=session_id,
                event_type=event_type,
                text=text,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
            session.events.append(event)
            del session.events[:-MAX_EVENTS_PER_SESSION]
            new_actions = self.agent.recommend(session, event)
            session.actions.extend(new_actions)
            session.actions = session.actions[-MAX_EVENTS_PER_SESSION:]
            return {
                "event": event.to_dict(),
                "actions": [action.to_dict() for action in new_actions],
                "synthesis": self.planner.plan(session),
            }

    def synthesize(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            return self.planner.plan(self._get(session_id))

    def approve_action(self, session_id: str, action_id: str) -> Dict[str, Any]:
        with self._lock:
            session = self._get(session_id)
            for action in session.actions:
                if action.action_id == action_id:
                    if not action.requires_approval:
                        raise ConflictError("this suggestion does not require approval")
                    action.approved = True
                    return action.to_dict()
            raise NotFoundError("action not found")

    def _get(self, session_id: str) -> LiveSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise NotFoundError("session not found")
        return session

    @staticmethod
    def _required_text(payload: Dict[str, Any], key: str) -> str:
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
        if len(value) > 200:
            raise ValueError(f"{key} must be at most 200 characters")
        return value.strip()
