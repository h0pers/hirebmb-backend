from celery import shared_task

from apps.payments.services import StripeWebhookEventService


@shared_task
def flush_old_webhook_events() -> None:
    StripeWebhookEventService.flush()
