"""Business-neutral HITL request and response models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class HumanDecision(str, Enum):
    """Normalized decision returned by a human interaction."""

    SUBMITTED = "submitted"
    CONFIRMED = "confirmed"
    CANCELED = "canceled"


class HumanRequestKind(str, Enum):
    """User interaction shape."""

    INPUT = "input"
    APPROVAL = "approval"


@dataclass(frozen=True, slots=True)
class HumanRequest:
    """Request sent to a protocol adapter for user input or approval."""

    id: str
    kind: HumanRequestKind
    prompt: str
    context: dict[str, Any] = field(default_factory=dict)
    confirm_label: str = "Confirm"
    cancel_label: str = "Cancel"


@dataclass(frozen=True, slots=True)
class HumanResponse:
    """Human response returned by a protocol adapter."""

    decision: HumanDecision
    value: Any = None
    comment: str = ""
