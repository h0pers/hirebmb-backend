from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.payments.factories import StripeWebhookEventFactory
from apps.payments.models import StripeWebhookEvent
from apps.payments.tasks import flush_old_webhook_events

pytestmark = pytest.mark.django_db


class TestFlushOldWebhookEvents:
    @override_settings(STRIPE_WEBHOOK_EVENT_RETENTION_DAYS=30)
    def test_deletes_rows_older_than_retention(self):
        cutoff = timezone.now() - timedelta(days=30)

        old = StripeWebhookEventFactory(event_id="evt_old")
        StripeWebhookEvent.objects.filter(pk=old.pk).update(
            received_at=cutoff - timedelta(seconds=1)
        )
        recent = StripeWebhookEventFactory(event_id="evt_recent")
        StripeWebhookEvent.objects.filter(pk=recent.pk).update(
            received_at=cutoff + timedelta(seconds=1)
        )

        flush_old_webhook_events()

        assert not StripeWebhookEvent.objects.filter(pk=old.pk).exists()
        assert StripeWebhookEvent.objects.filter(pk=recent.pk).exists()

    @override_settings(STRIPE_WEBHOOK_EVENT_RETENTION_DAYS=30)
    def test_noop_when_no_old_rows(self):
        recent = StripeWebhookEventFactory(event_id="evt_keep")

        flush_old_webhook_events()

        assert StripeWebhookEvent.objects.filter(pk=recent.pk).exists()

    @override_settings(STRIPE_WEBHOOK_EVENT_RETENTION_DAYS=7)
    def test_respects_retention_setting(self):
        cutoff = timezone.now() - timedelta(days=7)

        row = StripeWebhookEventFactory(event_id="evt_7d")
        StripeWebhookEvent.objects.filter(pk=row.pk).update(
            received_at=cutoff - timedelta(seconds=1)
        )

        flush_old_webhook_events()

        assert not StripeWebhookEvent.objects.filter(pk=row.pk).exists()

    @override_settings(STRIPE_WEBHOOK_EVENT_RETENTION_DAYS=30)
    def test_empty_table_does_not_raise(self):
        flush_old_webhook_events()
