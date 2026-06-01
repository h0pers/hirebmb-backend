from decimal import Decimal
from types import SimpleNamespace

import pytest
from djmoney.money import Money

from apps.payments.factories import PriceFactory, ProductFactory
from apps.payments.models import Price
from apps.payments.services.stripe.price_service import StripePriceService

pytestmark = pytest.mark.django_db


def _stripe_price(
    *,
    stripe_id="price_new",
    product="prod_x",
    unit_amount=999,
    currency="usd",
    active=True,
    recurring=None,
):
    return SimpleNamespace(
        id=stripe_id,
        product=product,
        unit_amount=unit_amount,
        currency=currency,
        active=active,
        recurring=recurring,
    )


def test_sync_creates_new_price():
    product = ProductFactory(stripe_product_id="prod_x")
    stripe_price = _stripe_price(
        stripe_id="price_new",
        product="prod_x",
        recurring={"interval": "month", "interval_count": 1, "trial_period_days": None},
    )
    price = StripePriceService.sync_from_stripe(stripe_price)
    assert price.product == product
    assert price.stripe_price_id == "price_new"
    assert price.amount == Money(Decimal("9.99"), "USD")


def test_sync_updates_existing_by_stripe_price_id():
    product = ProductFactory(stripe_product_id="prod_x")
    existing = PriceFactory(
        stripe_price_id="price_dup",
        product=product,
        amount=Money(Decimal("1.00"), "USD"),
    )
    stripe_price = _stripe_price(
        stripe_id="price_dup",
        product="prod_x",
        unit_amount=4999,
        recurring={"interval": "year", "interval_count": 2, "trial_period_days": 14},
    )
    price = StripePriceService.sync_from_stripe(stripe_price)
    assert price.pk == existing.pk
    assert price.amount == Money(Decimal("49.99"), "USD")
    assert price.recurring_interval == "year"
    assert price.recurring_interval_count == 2
    assert price.trial_period_days == 14
    assert Price.objects.filter(stripe_price_id="price_dup").count() == 1


def test_sync_handles_null_recurring():
    ProductFactory(stripe_product_id="prod_x")
    stripe_price = _stripe_price(
        stripe_id="price_oneoff", product="prod_x", recurring=None
    )
    price = StripePriceService.sync_from_stripe(stripe_price)
    assert price.recurring_interval == ""
    assert price.recurring_interval_count == 1
    assert price.trial_period_days is None


def test_delete_by_stripe_id_returns_count():
    product = ProductFactory(stripe_product_id="prod_x")
    PriceFactory(stripe_price_id="price_del", product=product)
    PriceFactory(stripe_price_id="price_keep", product=product)
    assert StripePriceService.delete_by_stripe_id("price_del") == 1
    assert Price.objects.filter(stripe_price_id="price_keep").exists()
    assert not Price.objects.filter(stripe_price_id="price_del").exists()
