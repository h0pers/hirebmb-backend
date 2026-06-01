from datetime import UTC, datetime

import factory
from factory.django import DjangoModelFactory

from apps.payments.models import StripeWebhookEvent


class StripeWebhookEventFactory(DjangoModelFactory):
    class Meta:
        model = StripeWebhookEvent
        django_get_or_create = ("event_id",)

    event_id = factory.Sequence(lambda n: f"evt_{n}")
    event_type = "customer.subscription.updated"
    stripe_created = factory.LazyFunction(lambda: datetime.now(UTC))
