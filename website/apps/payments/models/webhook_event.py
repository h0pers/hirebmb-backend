from django.db import models
from django.utils.translation import gettext_lazy as _


class StripeWebhookEvent(models.Model):
    """
    Idempotency log of processed Stripe webhook events.
    Insertion of event_id is the dedup primitive.
    """

    event_id = models.CharField(
        max_length=255,
        primary_key=True,
        verbose_name=_("Event ID"),
        help_text=_("Stripe event identifier (evt_*)"),
    )
    event_type = models.CharField(
        max_length=255,
        db_index=True,
        help_text=_("Stripe event type, e.g. customer.subscription.updated"),
    )
    stripe_created = models.DateTimeField(
        verbose_name=_("Created on Stripe"),
        help_text=_("event.created timestamp from Stripe. Used to skip stale replays"),
    )
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(blank=True, null=True)

    def __str__(self) -> str:
        return f"{self.event_id} ({self.event_type})"
