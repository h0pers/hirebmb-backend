from datetime import date

import pytest
from pydantic import ValidationError as PydValidationError

from apps.core.tracking.events import (
    EventName,
    IdentifyEvent,
    TrackingData,
    TrackingEvent,
)


class SampleData(TrackingData):
    plan: str
    started_on: date


def test_event_name_values_unique():
    values = [m.value for m in EventName]
    assert len(values) == len(set(values))


def test_event_name_str_behaviour():
    assert EventName.USER_REGISTERED == "user_registered"
    assert EventName("user_registered") is EventName.USER_REGISTERED


def test_tracking_data_frozen():
    data = SampleData(plan="pro", started_on=date(2026, 1, 1))
    with pytest.raises(PydValidationError):
        data.plan = "free"


def test_tracking_data_json_dump_serializes_date():
    data = SampleData(plan="pro", started_on=date(2026, 1, 1))
    payload = data.model_dump(mode="json")
    assert payload == {"plan": "pro", "started_on": "2026-01-01"}


def test_tracking_event_defaults():
    event = TrackingEvent(name=EventName.USER_REGISTERED, user_id="u1", email="a@b.com")
    assert event.properties == {}


def test_tracking_event_with_properties():
    event = TrackingEvent(
        name=EventName.AI_MESSAGE_SENT,
        user_id="u1",
        email="a@b.com",
        properties={"tokens": 10},
    )
    assert event.properties == {"tokens": 10}


def test_identify_event_defaults():
    event = IdentifyEvent(user_id="u1", email="a@b.com")
    assert event.traits == {}


def test_identify_event_traits():
    event = IdentifyEvent(user_id="u1", email="a@b.com", traits={"plan": "pro"})
    assert event.traits == {"plan": "pro"}
