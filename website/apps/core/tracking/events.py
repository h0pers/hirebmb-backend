from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict


class EventName(StrEnum):
    USER_REGISTERED = "user_registered"
    SUBSCRIPTION_STARTED = "subscription_started"
    SUBSCRIPTION_CANCELLED = "subscription_cancelled"
    SUBSCRIPTION_RENEWED = "subscription_renewed"
    SUBSCRIPTION_SWITCHED = "subscription_switched"
    ACHIEVEMENT_CREATED = "achievement_created"
    REPORT_GENERATED = "report_generated"
    AI_MESSAGE_SENT = "ai_message_sent"
    AI_MESSAGE_RETRIED = "ai_message_retried"
    AI_MESSAGE_EDITED = "ai_message_edited"


class TrackingData(BaseModel):
    """Base for tracking DTOs. Subclass with fields; providers handle JSON-safe serialization via model_dump(mode='json')."""

    model_config = ConfigDict(frozen=True)


@dataclass
class TrackingEvent:
    name: EventName
    user_id: str
    email: str
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass
class IdentifyEvent:
    user_id: str
    email: str
    traits: dict[str, Any] = field(default_factory=dict)
