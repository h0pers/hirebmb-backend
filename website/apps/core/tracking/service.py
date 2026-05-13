from typing import Any

from apps.core.tracking.events import EventName, TrackingData
from apps.core.tracking.tasks import dispatch_identify_event, dispatch_tracking_event


class TrackingService:
    @classmethod
    def track(
        cls,
        name: EventName,
        user_id: str,
        email: str,
        properties: TrackingData | dict[str, Any] | None = None,
    ) -> None:
        dispatch_tracking_event.delay(
            name=name.value,
            user_id=user_id,
            email=email,
            properties=cls._to_payload(properties),
        )

    @classmethod
    def identify(
        cls,
        user_id: str,
        email: str,
        traits: TrackingData | dict[str, Any] | None = None,
    ) -> None:
        dispatch_identify_event.delay(
            user_id=user_id,
            email=email,
            traits=cls._to_payload(traits),
        )

    @classmethod
    def _to_payload(cls, data: TrackingData | dict[str, Any] | None) -> dict[str, Any]:
        if data is None:
            return {}
        if isinstance(data, TrackingData):
            return data.model_dump(mode="json")
        return data
