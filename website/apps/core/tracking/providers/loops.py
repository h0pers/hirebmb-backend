import logging
from typing import Any

from django.conf import settings

from apps.core.tracking.events import EventName, IdentifyEvent, TrackingEvent
from apps.core.tracking.providers.base import (
    BaseTrackingProvider,
    HttpProviderMixin,
    ProviderName,
)

logger = logging.getLogger(__name__)

_LOOPS_EVENT_MAP: dict[EventName, str] = {
    EventName.USER_REGISTERED: "userRegistered",
    EventName.SUBSCRIPTION_STARTED: "subscriptionStarted",
    EventName.SUBSCRIPTION_CANCELLED: "subscriptionCancelled",
    EventName.SUBSCRIPTION_RENEWED: "subscriptionRenewed",
    EventName.SUBSCRIPTION_SWITCHED: "subscriptionSwitched",
}


class LoopsProvider(HttpProviderMixin, BaseTrackingProvider):
    name = ProviderName.LOOPS
    _base_url = "https://app.loops.so/api/v1"

    def _get_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {settings.LOOPS_API_KEY}"}

    def _build_body(self, body: dict[str, Any]) -> dict[str, Any]:
        return {self._to_camel(k): v for k, v in body.items()}

    @staticmethod
    def _to_camel(key: str) -> str:
        head, *rest = key.split("_")
        return head + "".join(p.capitalize() for p in rest)

    def track(self, event: TrackingEvent) -> None:
        loops_name = _LOOPS_EVENT_MAP.get(event.name)
        if loops_name is None:
            logger.debug("Loops has no mapping for event %s; skipping", event.name)
            return
        self._post(
            "/events/send",
            {"email": event.email, "eventName": loops_name, **event.properties},
        )

    def identify(self, event: IdentifyEvent) -> None:
        self._put(
            "/contacts/update",
            {"email": event.email, "userId": event.user_id, **event.traits},
        )
