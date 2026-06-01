from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.payments.factories import StripeWebhookEventFactory
from apps.payments.models import StripeWebhookEvent
from apps.payments.services.stripe.webhook_event_service import (
    StripeWebhookEventService,
)

pytestmark = pytest.mark.django_db


def test_record_inserts_row():
    event = SimpleNamespace(
        id="evt_new",
        type="customer.subscription.updated",
        created=1_700_000_000,
    )
    row = StripeWebhookEventService.record(event)
    assert row.event_id == "evt_new"
    assert row.event_type == "customer.subscription.updated"
    assert row.stripe_created == datetime.fromtimestamp(1_700_000_000, tz=UTC)


def test_record_raises_on_duplicate_event_id():
    StripeWebhookEventFactory(event_id="evt_dup")
    event = SimpleNamespace(
        id="evt_dup",
        type="customer.subscription.updated",
        created=1_700_000_000,
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            StripeWebhookEventService.record(event)


def test_mark_processed_stamps_processed_at(mocker):
    row = StripeWebhookEventFactory(event_id="evt_proc")
    now = datetime(2026, 5, 23, 12, 0, tzinfo=UTC)
    mocker.patch.object(timezone, "now", return_value=now)
    spy = mocker.spy(StripeWebhookEvent, "save")
    StripeWebhookEventService.mark_processed(row)
    row.refresh_from_db()
    assert row.processed_at == now
    spy.assert_called_once()
    _, kwargs = spy.call_args
    assert kwargs.get("update_fields") == ["processed_at"]
