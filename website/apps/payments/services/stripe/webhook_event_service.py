from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.utils import timezone
from stripe import Event

from apps.payments.models import StripeWebhookEvent


class StripeWebhookEventService:
    @staticmethod
    def record(event: Event) -> StripeWebhookEvent:
        return StripeWebhookEvent.objects.create(
            event_id=event.id,
            event_type=event.type,
            stripe_created=datetime.fromtimestamp(event.created, tz=UTC),
        )

    @staticmethod
    def mark_processed(event_log: StripeWebhookEvent) -> None:
        event_log.processed_at = timezone.now()
        event_log.save(update_fields=["processed_at"])

    @staticmethod
    def flush() -> int:
        cutoff = timezone.now() - timedelta(
            days=settings.STRIPE_WEBHOOK_EVENT_RETENTION_DAYS
        )
        deleted, _ = StripeWebhookEvent.objects.filter(received_at__lt=cutoff).delete()
        return deleted
