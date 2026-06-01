from unittest.mock import patch

import pytest
from django.test import override_settings

from apps.core.tracking.events import EventName, IdentifyEvent, TrackingEvent
from apps.core.tracking.providers.loops import _LOOPS_EVENT_MAP, LoopsProvider


@pytest.fixture
def provider():
    return LoopsProvider()


def test_name_is_loops(provider):
    assert provider.name == "loops"


@override_settings(LOOPS_API_KEY="key-123")
def test_headers_use_bearer_api_key(provider):
    assert provider._get_headers() == {"Authorization": "Bearer key-123"}


@pytest.mark.parametrize(
    "snake,camel",
    [
        ("email", "email"),
        ("user_id", "userId"),
        ("event_name", "eventName"),
        ("first_name_last", "firstNameLast"),
    ],
)
def test_to_camel(snake, camel):
    assert LoopsProvider._to_camel(snake) == camel


def test_build_body_converts_snake_to_camel(provider):
    body = provider._build_body({"user_id": "u1", "plan_tier": "pro", "email": "a@b"})
    assert body == {"userId": "u1", "planTier": "pro", "email": "a@b"}


class TestTrack:
    def test_unknown_event_does_not_send(self, provider):
        event = TrackingEvent(
            name=EventName.AI_MESSAGE_SENT,
            user_id="u1",
            email="a@b.com",
        )
        with patch.object(provider, "_post") as post:
            provider.track(event)
            post.assert_not_called()

    def test_mapped_event_sends_post(self, provider):
        event = TrackingEvent(
            name=EventName.USER_REGISTERED,
            user_id="u1",
            email="a@b.com",
            properties={"plan": "pro"},
        )
        with patch.object(provider, "_post") as post:
            provider.track(event)
            post.assert_called_once_with(
                "/events/send",
                {
                    "email": "a@b.com",
                    "eventName": "userRegistered",
                    "plan": "pro",
                },
            )

    def test_all_subscription_events_mapped(self):
        for event_name in (
            EventName.SUBSCRIPTION_STARTED,
            EventName.SUBSCRIPTION_CANCELLED,
            EventName.SUBSCRIPTION_RENEWED,
            EventName.SUBSCRIPTION_SWITCHED,
        ):
            assert event_name in _LOOPS_EVENT_MAP


class TestIdentify:
    def test_identify_puts_to_contacts_update(self, provider):
        event = IdentifyEvent(user_id="u1", email="a@b.com", traits={"plan": "pro"})
        with patch.object(provider, "_put") as put:
            provider.identify(event)
            put.assert_called_once_with(
                "/contacts/update",
                {"email": "a@b.com", "userId": "u1", "plan": "pro"},
            )

    def test_identify_empty_traits(self, provider):
        event = IdentifyEvent(user_id="u1", email="a@b.com")
        with patch.object(provider, "_put") as put:
            provider.identify(event)
            put.assert_called_once_with(
                "/contacts/update",
                {"email": "a@b.com", "userId": "u1"},
            )
