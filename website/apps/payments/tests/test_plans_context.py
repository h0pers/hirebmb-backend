from decimal import Decimal

import pytest
from djmoney.money import Money

from apps.payments.contexts.plans import active_plans
from apps.payments.factories import (
    MarketingFeatureFactory,
    PlanFactory,
    PlanLimitFactory,
    PriceFactory,
    ProductFactory,
    ProductMarketingFeatureFactory,
)
from apps.payments.models import PlanLimit, Price

pytestmark = pytest.mark.django_db


class TestActivePlans:
    def test_returns_empty_when_no_plans(self):
        result = active_plans()
        assert result == {"plans": []}

    def test_includes_basic_plan_shape(self):
        plan = PlanFactory(slug="pro", name="Pro", description="desc")
        product = ProductFactory(plan=plan)
        PriceFactory(
            product=product,
            recurring_interval=Price.BillingInterval.MONTH,
            amount=Money(Decimal("10.00"), "USD"),
        )
        result = active_plans()
        assert len(result["plans"]) == 1
        plan_data = result["plans"][0]
        assert plan_data["slug"] == "pro"
        assert plan_data["name"] == "Pro"
        assert plan_data["description"] == "desc"
        assert plan_data["is_default_free"] is False
        assert len(plan_data["products"]) == 1

    def test_monthly_price_shape(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan)
        PriceFactory(
            product=product,
            stripe_price_id="price_m",
            recurring_interval=Price.BillingInterval.MONTH,
            amount=Money(Decimal("9.99"), "USD"),
            trial_period_days=14,
        )
        result = active_plans()
        monthly = result["plans"][0]["products"][0]["monthly_price"]
        assert monthly["price_id"] == "price_m"
        assert monthly["amount"] == Money(Decimal("9.99"), "USD")
        assert monthly["trial_period_days"] == 14

    def test_annual_price_divides_by_12(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan)
        PriceFactory(
            product=product,
            stripe_price_id="price_y",
            recurring_interval=Price.BillingInterval.YEAR,
            amount=Money(Decimal("120.00"), "USD"),
        )
        result = active_plans()
        annual = result["plans"][0]["products"][0]["annual_price"]
        assert annual["price_id"] == "price_y"
        assert annual["amount_per_month"] == Money(Decimal("10.00"), "USD")

    def test_one_time_price_when_no_interval(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan)
        PriceFactory(
            product=product,
            stripe_price_id="price_ot",
            recurring_interval="",
            amount=Money(Decimal("50.00"), "USD"),
        )
        result = active_plans()
        one_time = result["plans"][0]["products"][0]["one_time_price"]
        assert one_time["price_id"] == "price_ot"
        assert one_time["amount"] == Money(Decimal("50.00"), "USD")

    def test_missing_intervals_are_none(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan)
        PriceFactory(
            product=product,
            recurring_interval=Price.BillingInterval.MONTH,
        )
        result = active_plans()
        p = result["plans"][0]["products"][0]
        assert p["monthly_price"] is not None
        assert p["annual_price"] is None
        assert p["one_time_price"] is None

    def test_marketing_features_serialized(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan)
        PriceFactory(product=product)
        feature = MarketingFeatureFactory(text="Unlimited")
        ProductMarketingFeatureFactory(
            product=product, marketing_feature=feature, is_included=True
        )
        result = active_plans()
        features = result["plans"][0]["products"][0]["marketing_features"]
        assert features == [{"text": "Unlimited", "is_included": True}]

    def test_plan_limits_serialized(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan)
        PriceFactory(product=product)
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.MONTH,
            limit=10,
        )
        result = active_plans()
        limits = result["plans"][0]["limits"]
        assert limits == [{"metric": "tracker.reports", "period": "month", "limit": 10}]

    def test_is_popular_passes_through(self):
        plan = PlanFactory(slug="pro")
        product = ProductFactory(plan=plan, is_popular=True)
        PriceFactory(product=product)
        result = active_plans()
        assert result["plans"][0]["products"][0]["is_popular"] is True
