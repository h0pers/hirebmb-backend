from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, transaction

from apps.payments.factories import StripeWebhookEventFactory
from apps.payments.models import StripeWebhookEvent

pytestmark = pytest.mark.django_db


def test_str_format():
    event = StripeWebhookEventFactory(
        event_id="evt_abc", event_type="customer.subscription.updated"
    )
    assert str(event) == "evt_abc (customer.subscription.updated)"


def test_event_id_is_primary_key():
    pk_field = StripeWebhookEvent._meta.pk
    assert pk_field.name == "event_id"


def test_duplicate_event_id_raises_integrity_error():
    StripeWebhookEventFactory(event_id="evt_dup")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            StripeWebhookEvent.objects.create(
                event_id="evt_dup",
                event_type="customer.subscription.updated",
                stripe_created=datetime.now(UTC),
            )
