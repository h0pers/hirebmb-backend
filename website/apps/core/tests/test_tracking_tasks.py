from unittest.mock import patch

import pytest

from apps.core.tracking import registry
from apps.core.tracking.exceptions import TrackingError
from apps.core.tracking.providers.base import BaseTrackingProvider, ProviderName
from apps.core.tracking.tasks import (
    deliver_identify_event,
    deliver_tracking_event,
    dispatch_identify_event,
    dispatch_tracking_event,
)


class _RecordingProvider(BaseTrackingProvider):
    def __init__(self, name: ProviderName):
        self._name = name
        self.tracked = []
        self.identified = []
        self.track_error: Exception | None = None
        self.identify_error: Exception | None = None

    @property
    def name(self) -> ProviderName:
        return self._name

    def track(self, event):
        if self.track_error:
            raise self.track_error
        self.tracked.append(event)

    def identify(self, event):
        if self.identify_error:
            raise self.identify_error
        self.identified.append(event)


@pytest.fixture
def fake_providers():
    with patch.object(registry, "_providers", {}) as providers:
        yield providers


class TestDispatchTrackingEvent:
    def test_unknown_event_name_logged_and_dropped(self, fake_providers, caplog):
        loops = _RecordingProvider(ProviderName.LOOPS)
        registry.register_provider(loops)
        dispatch_tracking_event(
            name="not_an_event", user_id="u1", email="a@b", properties={}
        )
        assert loops.tracked == []
        assert any("Unknown tracking event" in r.message for r in caplog.records)

    def test_fans_out_to_each_provider(self, fake_providers):
        loops = _RecordingProvider(ProviderName.LOOPS)
        posthog = _RecordingProvider(ProviderName.POSTHOG)
        registry.register_provider(loops)
        registry.register_provider(posthog)
        dispatch_tracking_event(
            name="user_registered",
            user_id="u1",
            email="a@b.com",
            properties={"plan": "pro"},
        )
        # Eager delivery: each provider receives the event.
        assert len(loops.tracked) == 1
        assert len(posthog.tracked) == 1
        assert loops.tracked[0].user_id == "u1"


class TestDeliverTrackingEvent:
    def test_unknown_provider_dropped(self, fake_providers, caplog):
        deliver_tracking_event(
            provider_name="loops",
            name="user_registered",
            user_id="u1",
            email="a@b",
            properties={},
        )
        assert any("not registered" in r.message for r in caplog.records)

    def test_provider_invoked_with_tracking_event(self, fake_providers):
        provider = _RecordingProvider(ProviderName.LOOPS)
        registry.register_provider(provider)
        deliver_tracking_event(
            provider_name="loops",
            name="user_registered",
            user_id="u1",
            email="a@b.com",
            properties={"plan": "pro"},
        )
        assert provider.tracked[0].name.value == "user_registered"
        assert provider.tracked[0].properties == {"plan": "pro"}

    def test_tracking_error_raises_for_retry(self, fake_providers):
        provider = _RecordingProvider(ProviderName.LOOPS)
        provider.track_error = TrackingError("network")
        registry.register_provider(provider)
        with pytest.raises(TrackingError):
            deliver_tracking_event(
                provider_name="loops",
                name="user_registered",
                user_id="u1",
                email="a@b.com",
                properties={},
            )


class TestDispatchIdentifyEvent:
    def test_fans_out_to_each_provider(self, fake_providers):
        loops = _RecordingProvider(ProviderName.LOOPS)
        posthog = _RecordingProvider(ProviderName.POSTHOG)
        registry.register_provider(loops)
        registry.register_provider(posthog)
        dispatch_identify_event(user_id="u1", email="a@b.com", traits={"plan": "pro"})
        assert len(loops.identified) == 1
        assert len(posthog.identified) == 1


class TestDeliverIdentifyEvent:
    def test_unknown_provider_dropped(self, fake_providers, caplog):
        deliver_identify_event(
            provider_name="loops",
            user_id="u1",
            email="a@b.com",
            traits={},
        )
        assert any("not registered" in r.message for r in caplog.records)

    def test_provider_invoked_with_identify_event(self, fake_providers):
        provider = _RecordingProvider(ProviderName.LOOPS)
        registry.register_provider(provider)
        deliver_identify_event(
            provider_name="loops",
            user_id="u1",
            email="a@b.com",
            traits={"plan": "pro"},
        )
        assert provider.identified[0].user_id == "u1"
        assert provider.identified[0].traits == {"plan": "pro"}

    def test_tracking_error_raises_for_retry(self, fake_providers):
        provider = _RecordingProvider(ProviderName.LOOPS)
        provider.identify_error = TrackingError("oops")
        registry.register_provider(provider)
        with pytest.raises(TrackingError):
            deliver_identify_event(
                provider_name="loops",
                user_id="u1",
                email="a@b.com",
                traits={},
            )
