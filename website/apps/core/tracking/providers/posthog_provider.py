import posthog

from apps.core.tracking.events import IdentifyEvent, TrackingEvent
from apps.core.tracking.exceptions import TrackingError
from apps.core.tracking.providers.base import BaseTrackingProvider, ProviderName


class PostHogProvider(BaseTrackingProvider):
    name = ProviderName.POSTHOG

    def track(self, event: TrackingEvent) -> None:
        try:
            posthog.capture(
                event.name,
                distinct_id=event.user_id,
                properties=event.properties,
            )
        except Exception as exc:
            raise TrackingError(f"PostHogProvider capture failed: {exc}") from exc

    def identify(self, event: IdentifyEvent) -> None:
        try:
            posthog.set(distinct_id=event.user_id, properties=event.traits)
        except Exception as exc:
            raise TrackingError(f"PostHogProvider set failed: {exc}") from exc
