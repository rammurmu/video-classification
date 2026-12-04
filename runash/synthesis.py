"""Deterministic demo conditioning and scene planning.

This module deliberately does not claim to implement a learned latent model or
video decoder. It provides a stable contract that a trained backend can replace.
"""

import hashlib
import json
from typing import Any, Dict, Iterable, List

from .models import CommerceEvent, LiveSession


class LatentConditioner:
    """Create a repeatable normalized vector from recent session context."""

    def __init__(self, dimensions: int = 16) -> None:
        if dimensions < 1:
            raise ValueError("dimensions must be positive")
        self.dimensions = dimensions

    def encode(self, session: LiveSession, events: Iterable[CommerceEvent]) -> List[float]:
        context = {
            "product_id": session.product_id,
            "product_name": session.product_name,
            "product_context": session.product_context,
            "events": [event.to_dict() for event in events],
        }
        digest = hashlib.sha256(
            json.dumps(context, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).digest()
        values = []
        for index in range(self.dimensions):
            byte = digest[index % len(digest)]
            values.append(round((byte / 255.0) * 2.0 - 1.0, 6))
        return values


class ScenePlanner:
    """Produce a textual shot brief and placeholder conditioning vector."""

    def __init__(self, conditioner: LatentConditioner = None) -> None:
        self.conditioner = conditioner or LatentConditioner()

    def plan(self, session: LiveSession) -> Dict[str, Any]:
        recent = session.events[-8:]
        latest_question = next(
            (event.text for event in reversed(recent) if event.event_type == "viewer_question" and event.text),
            None,
        )
        focus = "Answer the latest viewer question" if latest_question else "Show the product in use"
        context = session.product_context.strip()
        brief = f"{focus}: feature {session.product_name} clearly and honestly."
        if context:
            brief += f" Product context: {context}."
        if latest_question:
            brief += f" Address: {latest_question}"
        return {
            "status": "placeholder",
            "backend": "deterministic-demo-conditioner",
            "duration_seconds": 4,
            "scene_brief": brief,
            "event_ids": [event.event_id for event in recent],
            "conditioning_vector": self.conditioner.encode(session, recent),
            "note": "No frames are generated; connect a trained latent video backend to render this plan.",
        }
