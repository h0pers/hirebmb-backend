from datetime import date
from unittest.mock import patch

from apps.core.tracking.events import EventName, TrackingData
from apps.core.tracking.service import TrackingService


class SampleTraits(TrackingData):
    plan: str
    when: date


class TestToPayload:
    def test_none_returns_empty_dict(self):
        assert TrackingService._to_payload(None) == {}

    def test_dict_passes_through(self):
        assert TrackingService._to_payload({"a": 1}) == {"a": 1}

    def test_tracking_data_uses_json_mode(self):
        traits = SampleTraits(plan="pro", when=date(2026, 1, 1))
        assert TrackingService._to_payload(traits) == {
            "plan": "pro",
            "when": "2026-01-01",
        }


class TestTrack:
    def test_dispatches_with_event_value(self):
        with patch("apps.core.tracking.service.dispatch_tracking_event") as task:
            TrackingService.track(
                name=EventName.USER_REGISTERED,
                user_id="u1",
                email="a@b.com",
                properties={"plan": "pro"},
            )
            task.delay.assert_called_once_with(
                name="user_registered",
                user_id="u1",
                email="a@b.com",
                properties={"plan": "pro"},
            )

    def test_none_properties_dispatches_empty(self):
        with patch("apps.core.tracking.service.dispatch_tracking_event") as task:
            TrackingService.track(
                name=EventName.AI_MESSAGE_SENT,
                user_id="u1",
                email="a@b.com",
            )
            kwargs = task.delay.call_args.kwargs
            assert kwargs["properties"] == {}

    def test_tracking_data_serialized(self):
        traits = SampleTraits(plan="pro", when=date(2026, 1, 1))
        with patch("apps.core.tracking.service.dispatch_tracking_event") as task:
            TrackingService.track(
                name=EventName.SUBSCRIPTION_STARTED,
                user_id="u1",
                email="a@b.com",
                properties=traits,
            )
            kwargs = task.delay.call_args.kwargs
            assert kwargs["properties"] == {"plan": "pro", "when": "2026-01-01"}


class TestIdentify:
    def test_dispatches_with_traits(self):
        with patch("apps.core.tracking.service.dispatch_identify_event") as task:
            TrackingService.identify(
                user_id="u1", email="a@b.com", traits={"plan": "free"}
            )
            task.delay.assert_called_once_with(
                user_id="u1", email="a@b.com", traits={"plan": "free"}
            )

    def test_no_traits_dispatches_empty(self):
        with patch("apps.core.tracking.service.dispatch_identify_event") as task:
            TrackingService.identify(user_id="u1", email="a@b.com")
            kwargs = task.delay.call_args.kwargs
            assert kwargs["traits"] == {}
