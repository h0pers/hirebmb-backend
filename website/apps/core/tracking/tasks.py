import logging
from typing import Any

from celery import shared_task

from apps.core.tracking.events import EventName, IdentifyEvent, TrackingEvent
from apps.core.tracking.exceptions import TrackingError
from apps.core.tracking.registry import get_active_providers

logger = logging.getLogger(__name__)


@shared_task
def dispatch_tracking_event(
    name: str, user_id: str, email: str, properties: dict[str, Any]
) -> None:
    try:
        event_name = EventName(name)
    except ValueError:
        logger.error("Unknown tracking event %s for user %s", name, user_id)
        return
    event = TrackingEvent(
        name=event_name, user_id=user_id, email=email, properties=properties
    )
    for provider in get_active_providers():
        try:
            provider.track(event)
        except TrackingError as exc:
            logger.error(
                "%s failed tracking %s for user %s",
                provider.__class__.__name__,
                name,
                user_id,
                exc_info=exc,
            )


@shared_task
def dispatch_identify_event(user_id: str, email: str, traits: dict[str, Any]) -> None:
    event = IdentifyEvent(user_id=user_id, email=email, traits=traits)
    for provider in get_active_providers():
        try:
            provider.identify(event)
        except TrackingError as exc:
            logger.error(
                "%s failed identify for user %s",
                provider.__class__.__name__,
                user_id,
                exc_info=exc,
            )
