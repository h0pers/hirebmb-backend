from decimal import Decimal

import factory
from djmoney.money import Money
from factory.django import DjangoModelFactory

from apps.payments.factories.product import ProductFactory
from apps.payments.models import Price


class PriceFactory(DjangoModelFactory):
    class Meta:
        model = Price
        django_get_or_create = ("stripe_price_id",)

    product = factory.SubFactory(ProductFactory)
    stripe_price_id = factory.Sequence(lambda n: f"price_{n}")
    amount = Money(Decimal("9.99"), "USD")
    recurring_interval = Price.BillingInterval.MONTH
    recurring_interval_count = 1
    trial_period_days = None
    is_active = True
