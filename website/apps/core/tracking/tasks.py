import logging
from typing import Any

from celery import shared_task

from apps.core.tracking.events import EventName, IdentifyEvent, TrackingEvent
from apps.core.tracking.exceptions import TrackingError
from apps.core.tracking.registry import get_active_providers, get_provider

logger = logging.getLogger(__name__)

_DELIVERY_RETRY_OPTIONS: dict[str, Any] = {
    # Auto-retry only on transient provider errors (HTTP/network). Other
    # exceptions surface to Sentry without retry.
    "autoretry_for": (TrackingError,),
    # Exponential backoff between retries: 1s, 2s, 4s, 8s, ...
    "retry_backoff": True,
    # Cap any single backoff delay at 10 minutes.
    "retry_backoff_max": 600,
    # Randomize delays so simultaneous failures don't retry in lockstep.
    "retry_jitter": True,
    # Give up after 5 retries (~total wall time bounded by retry_backoff_max).
    "max_retries": 5,
    # Ack only after success so worker crash mid-task re-queues the message.
    "acks_late": True,
    # Re-queue when the worker dies (SIGKILL/OOM) instead of dropping the task.
    "reject_on_worker_lost": True,
    # Raise SoftTimeLimitExceeded after 20s to allow graceful cleanup.
    "soft_time_limit": 20,
    # Hard kill the task at 30s as a safety net for hung HTTP calls.
    "time_limit": 30,
}


@shared_task(ignore_result=True)
def dispatch_tracking_event(
    name: str, user_id: str, email: str, properties: dict[str, Any]
) -> None:
    try:
        EventName(name)
    except ValueError:
        logger.error("Unknown tracking event %s for user %s", name, user_id)
        return
    for provider in get_active_providers():
        deliver_tracking_event.delay(
            provider_name=provider.name,
            name=name,
            user_id=user_id,
            email=email,
            properties=properties,
        )


@shared_task(bind=True, ignore_result=True, **_DELIVERY_RETRY_OPTIONS)
def deliver_tracking_event(
    self,
    provider_name: str,
    name: str,
    user_id: str,
    email: str,
    properties: dict[str, Any],
) -> None:
    provider = get_provider(provider_name)
    if provider is None:
        logger.error(
            "Provider %s not registered; dropping %s for user %s",
            provider_name,
            name,
            user_id,
        )
        return
    event = TrackingEvent(
        name=EventName(name), user_id=user_id, email=email, properties=properties
    )
    try:
        provider.track(event)
    except TrackingError as exc:
        if self.request.retries >= self.max_retries:
            logger.exception(
                "Giving up on %s tracking %s for user %s after %d retries",
                provider_name,
                name,
                user_id,
                self.max_retries,
                exc_info=exc,
            )
        raise


@shared_task(ignore_result=True)
def dispatch_identify_event(user_id: str, email: str, traits: dict[str, Any]) -> None:
    for provider in get_active_providers():
        deliver_identify_event.delay(
            provider_name=provider.name,
            user_id=user_id,
            email=email,
            traits=traits,
        )


@shared_task(bind=True, ignore_result=True, **_DELIVERY_RETRY_OPTIONS)
def deliver_identify_event(
    self,
    provider_name: str,
    user_id: str,
    email: str,
    traits: dict[str, Any],
) -> None:
    provider = get_provider(provider_name)
    if provider is None:
        logger.error(
            "Provider %s not registered; dropping identify for user %s",
            provider_name,
            user_id,
        )
        return
    event = IdentifyEvent(user_id=user_id, email=email, traits=traits)
    try:
        provider.identify(event)
    except TrackingError as exc:
        if self.request.retries >= self.max_retries:
            logger.exception(
                "Giving up on %s identify for user %s after %d retries",
                provider_name,
                user_id,
                self.max_retries,
                exc_info=exc,
            )
        raise
