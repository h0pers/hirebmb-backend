import pytest

from apps.payments.factories import (
    PlanFactory,
    PriceFactory,
    ProductFactory,
    SubscriptionFactory,
    SubscriptionItemFactory,
)
from apps.payments.models import Subscription
from apps.payments.services import PlanService

pytestmark = pytest.mark.django_db


class TestGetDefaultFreePlan:
    def test_returns_active_default_free_plan(self):
        plan = PlanFactory(slug="free", is_default_free=True, is_active=True)
        assert PlanService.get_default_free_plan() == plan

    def test_returns_none_when_no_default_free_plan(self):
        PlanFactory(slug="pro", is_default_free=False)
        assert PlanService.get_default_free_plan() is None

    def test_ignores_inactive_default_free_plan(self):
        PlanFactory(slug="free", is_default_free=True, is_active=False)
        assert PlanService.get_default_free_plan() is None


class TestHasActiveSubscribers:
    def test_true_when_active_subscription_on_plan(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(stripe_product_id="prod_pro", plan=plan)
        price = PriceFactory(stripe_price_id="price_pro", product=product)
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_pro",
            status=Subscription.Status.ACTIVE,
        )
        SubscriptionItemFactory(
            stripe_subscription_item_id="si_pro", subscription=sub, price=price
        )
        assert PlanService.has_active_subscribers(plan) is True

    def test_false_when_only_canceled_subscriptions(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(stripe_product_id="prod_pro", plan=plan)
        price = PriceFactory(stripe_price_id="price_pro", product=product)
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_canceled",
            status=Subscription.Status.CANCELED,
        )
        SubscriptionItemFactory(
            stripe_subscription_item_id="si_canceled",
            subscription=sub,
            price=price,
        )
        assert PlanService.has_active_subscribers(plan) is False

    def test_false_when_plan_has_no_subscriptions(self):
        plan = PlanFactory(slug="orphan")
        assert PlanService.has_active_subscribers(plan) is False


class TestListPublicWithPricing:
    def test_includes_plans_with_active_subscription_products(self):
        plan = PlanFactory(slug="pro", is_active=True)
        product = ProductFactory(
            stripe_product_id="prod_pro", plan=plan, is_active=True
        )
        PriceFactory(stripe_price_id="price_pro", product=product, is_active=True)
        plans = list(PlanService.list_public_with_pricing())
        assert plan in plans

    def test_excludes_plans_with_no_products(self):
        plan = PlanFactory(slug="lonely", is_active=True)
        assert plan not in PlanService.list_public_with_pricing()

    def test_excludes_plans_with_inactive_prices_only(self):
        plan = PlanFactory(slug="dormant")
        product = ProductFactory(stripe_product_id="prod_dorm", plan=plan)
        PriceFactory(stripe_price_id="price_dorm", product=product, is_active=False)
        assert plan not in PlanService.list_public_with_pricing()

    def test_excludes_inactive_plan(self):
        plan = PlanFactory(slug="legacy", is_active=False)
        product = ProductFactory(stripe_product_id="prod_legacy", plan=plan)
        PriceFactory(stripe_price_id="price_legacy", product=product, is_active=True)
        assert plan not in PlanService.list_public_with_pricing()

    def test_excludes_standalone_products(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(stripe_product_id="prod_standalone", plan=None)
        PriceFactory(
            stripe_price_id="price_standalone", product=product, is_active=True
        )
        assert plan not in PlanService.list_public_with_pricing()

    def test_excludes_non_public_plan(self):
        plan = PlanFactory(slug="unlimited", is_active=True, is_public=False)
        product = ProductFactory(
            stripe_product_id="prod_unlimited", plan=plan, is_active=True
        )
        PriceFactory(stripe_price_id="price_unlimited", product=product, is_active=True)
        assert plan not in PlanService.list_public_with_pricing()

    def test_excludes_non_public_product(self):
        plan = PlanFactory(slug="pro", is_active=True)
        product = ProductFactory(
            stripe_product_id="prod_internal",
            plan=plan,
            is_active=True,
            is_public=False,
        )
        PriceFactory(stripe_price_id="price_internal", product=product, is_active=True)
        assert plan not in PlanService.list_public_with_pricing()
