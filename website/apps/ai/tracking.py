from django.contrib.auth.models import AbstractUser

from apps.core.tracking.events import EventName
from apps.core.tracking.service import TrackingService


def track_ai_message_sent(user: AbstractUser) -> None:
    TrackingService.track(
        name=EventName.AI_MESSAGE_SENT,
        user_id=str(user.pk),
        email=user.email,
    )


def track_ai_message_retried(user: AbstractUser) -> None:
    TrackingService.track(
        name=EventName.AI_MESSAGE_RETRIED,
        user_id=str(user.pk),
        email=user.email,
    )


def track_ai_message_edited(user: AbstractUser) -> None:
    TrackingService.track(
        name=EventName.AI_MESSAGE_EDITED,
        user_id=str(user.pk),
        email=user.email,
    )
