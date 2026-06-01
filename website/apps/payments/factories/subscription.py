from datetime import UTC, datetime, timedelta

import factory
from factory.django import DjangoModelFactory

from apps.payments.factories.customer import StripeCustomerFactory
from apps.payments.factories.price import PriceFactory
from apps.payments.models import Subscription, SubscriptionItem


class SubscriptionFactory(DjangoModelFactory):
    class Meta:
        model = Subscription
        django_get_or_create = ("stripe_subscription_id",)

    customer = factory.SubFactory(StripeCustomerFactory)
    stripe_subscription_id = factory.Sequence(lambda n: f"sub_{n}")
    status = Subscription.Status.ACTIVE
    current_period_start = factory.LazyFunction(lambda: datetime.now(UTC))
    current_period_end = factory.LazyFunction(
        lambda: datetime.now(UTC) + timedelta(days=30)
    )
    cancel_at_period_end = False
    canceled_at = None
    trial_start = None
    trial_end = None
    metadata = None


class SubscriptionItemFactory(DjangoModelFactory):
    class Meta:
        model = SubscriptionItem
        django_get_or_create = ("stripe_subscription_item_id",)

    subscription = factory.SubFactory(SubscriptionFactory)
    price = factory.SubFactory(PriceFactory)
    stripe_subscription_item_id = factory.Sequence(lambda n: f"si_{n}")
    quantity = 1
