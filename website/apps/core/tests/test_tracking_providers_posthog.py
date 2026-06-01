from unittest.mock import patch

import pytest

from apps.core.tracking.events import EventName, IdentifyEvent, TrackingEvent
from apps.core.tracking.exceptions import TrackingError
from apps.core.tracking.providers.posthog_provider import PostHogProvider


@pytest.fixture
def provider():
    return PostHogProvider()


def test_name_is_posthog(provider):
    assert provider.name == "posthog"


class TestTrack:
    def test_calls_posthog_capture(self, provider):
        event = TrackingEvent(
            name=EventName.USER_REGISTERED,
            user_id="u1",
            email="a@b.com",
            properties={"plan": "pro"},
        )
        with patch(
            "apps.core.tracking.providers.posthog_provider.posthog.capture"
        ) as capture:
            provider.track(event)
            capture.assert_called_once_with(
                EventName.USER_REGISTERED,
                distinct_id="u1",
                properties={"plan": "pro"},
            )

    def test_capture_failure_wrapped(self, provider):
        event = TrackingEvent(
            name=EventName.AI_MESSAGE_SENT, user_id="u1", email="a@b.com"
        )
        with patch(
            "apps.core.tracking.providers.posthog_provider.posthog.capture",
            side_effect=RuntimeError("api down"),
        ):
            with pytest.raises(TrackingError, match="capture failed"):
                provider.track(event)


class TestIdentify:
    def test_calls_posthog_set(self, provider):
        event = IdentifyEvent(user_id="u1", email="a@b.com", traits={"plan": "pro"})
        with patch(
            "apps.core.tracking.providers.posthog_provider.posthog.set"
        ) as set_fn:
            provider.identify(event)
            set_fn.assert_called_once_with(distinct_id="u1", properties={"plan": "pro"})

    def test_set_failure_wrapped(self, provider):
        event = IdentifyEvent(user_id="u1", email="a@b.com")
        with patch(
            "apps.core.tracking.providers.posthog_provider.posthog.set",
            side_effect=RuntimeError("bad"),
        ):
            with pytest.raises(TrackingError, match="set failed"):
                provider.identify(event)
