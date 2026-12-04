"""Typed data structures shared by the RunAsh demo."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


@dataclass
class CommerceEvent:
    event_id: str
    session_id: str
    event_type: str
    text: str
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SuggestedAction:
    action_id: str
    kind: str
    message: str
    requires_approval: bool = False
    approved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LiveSession:
    session_id: str
    product_id: str
    product_name: str
    product_context: str = ""
    events: List[CommerceEvent] = field(default_factory=list)
    actions: List[SuggestedAction] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "product_context": self.product_context,
            "events": [event.to_dict() for event in self.events],
            "actions": [action.to_dict() for action in self.actions],
        }
