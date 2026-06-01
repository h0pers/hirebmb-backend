from decimal import Decimal

import pytest
from djmoney.money import Money

from apps.payments.factories import PlanFactory, PriceFactory, ProductFactory
from apps.payments.models import Price

pytestmark = pytest.mark.django_db


def test_str_returns_stripe_price_id():
    price = PriceFactory(stripe_price_id="price_abc")
    assert str(price) == "price_abc"


def test_available_for_checkout_excludes_default_free_plan():
    free_plan = PlanFactory(slug="free", is_default_free=True)
    paid_plan = PlanFactory(slug="pro", is_default_free=False)
    free_product = ProductFactory(stripe_product_id="prod_free", plan=free_plan)
    paid_product = ProductFactory(stripe_product_id="prod_paid", plan=paid_plan)
    PriceFactory(stripe_price_id="price_free", product=free_product)
    paid = PriceFactory(stripe_price_id="price_paid", product=paid_product)

    assert list(Price.objects.available_for_checkout()) == [paid]


def test_available_for_checkout_excludes_non_public_product():
    plan = PlanFactory(slug="pro", is_default_free=False)
    product = ProductFactory(
        stripe_product_id="prod_internal", plan=plan, is_public=False
    )
    PriceFactory(stripe_price_id="price_internal", product=product)
    assert list(Price.objects.available_for_checkout()) == []


def test_available_for_checkout_excludes_non_public_plan():
    plan = PlanFactory(slug="unlimited", is_default_free=False, is_public=False)
    product = ProductFactory(stripe_product_id="prod_unlimited", plan=plan)
    PriceFactory(stripe_price_id="price_unlimited", product=product)
    assert list(Price.objects.available_for_checkout()) == []


def test_available_for_checkout_excludes_inactive_plan():
    plan = PlanFactory(slug="legacy", is_default_free=False, is_active=False)
    product = ProductFactory(stripe_product_id="prod_legacy", plan=plan)
    PriceFactory(stripe_price_id="price_legacy", product=product)
    assert list(Price.objects.available_for_checkout()) == []


def test_display_objects_includes_free_plan_prices():
    free_plan = PlanFactory(slug="free", is_default_free=True)
    product = ProductFactory(stripe_product_id="prod_free", plan=free_plan)
    price = PriceFactory(stripe_price_id="price_free", product=product)
    assert price in Price.display_objects.all()


def test_display_objects_excludes_inactive_price():
    plan = PlanFactory(slug="pro")
    product = ProductFactory(stripe_product_id="prod_pro", plan=plan)
    PriceFactory(stripe_price_id="price_off", product=product, is_active=False)
    assert list(Price.display_objects.all()) == []


def test_display_objects_excludes_unpublished_product():
    plan = PlanFactory(slug="pro")
    product = ProductFactory(
        stripe_product_id="prod_internal", plan=plan, is_public=False
    )
    PriceFactory(stripe_price_id="price_internal", product=product)
    assert list(Price.display_objects.all()) == []


def test_checkout_objects_excludes_free_plan_prices():
    free_plan = PlanFactory(slug="free", is_default_free=True)
    product = ProductFactory(stripe_product_id="prod_free", plan=free_plan)
    price = PriceFactory(stripe_price_id="price_free", product=product)
    assert price not in Price.checkout_objects.all()


def test_money_field_roundtrip():
    price = PriceFactory(amount=Money(Decimal("9.99"), "USD"))
    price.refresh_from_db()
    assert price.amount == Money(Decimal("9.99"), "USD")
