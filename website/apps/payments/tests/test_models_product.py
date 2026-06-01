import pytest
from django.db import IntegrityError, transaction

from apps.payments.factories import (
    MarketingFeatureFactory,
    PlanFactory,
    ProductFactory,
    ProductMarketingFeatureFactory,
)
from apps.payments.models import Product, ProductMarketingFeature

pytestmark = pytest.mark.django_db


class TestProduct:
    def test_str_returns_name(self):
        product = ProductFactory(name="Pro Monthly")
        assert str(product) == "Pro Monthly"

    def test_subscriptions_filters_plan_attached(self):
        plan = PlanFactory()
        subscription_product = ProductFactory(stripe_product_id="prod_sub", plan=plan)
        ProductFactory(stripe_product_id="prod_standalone", plan=None)
        assert list(Product.objects.subscriptions()) == [subscription_product]

    def test_standalone_filters_plan_null(self):
        plan = PlanFactory()
        ProductFactory(stripe_product_id="prod_sub", plan=plan)
        standalone = ProductFactory(stripe_product_id="prod_standalone", plan=None)
        assert list(Product.objects.standalone()) == [standalone]

    def test_published_returns_active_public(self):
        plan = PlanFactory()
        product = ProductFactory(
            stripe_product_id="prod_pub", plan=plan, is_active=True, is_public=True
        )
        assert list(Product.published_objects.all()) == [product]

    def test_published_excludes_inactive(self):
        plan = PlanFactory()
        ProductFactory(stripe_product_id="prod_inactive", plan=plan, is_active=False)
        assert list(Product.published_objects.all()) == []

    def test_published_excludes_private(self):
        plan = PlanFactory()
        ProductFactory(stripe_product_id="prod_private", plan=plan, is_public=False)
        assert list(Product.published_objects.all()) == []


class TestProductMarketingFeature:
    def test_str_format(self):
        product = ProductFactory(name="Pro")
        feature = MarketingFeatureFactory(text="Unlimited achievements")
        link = ProductMarketingFeatureFactory(
            product=product, marketing_feature=feature
        )
        assert str(link) == "Pro - Unlimited achievements"

    def test_unique_product_marketing_feature_constraint(self):
        product = ProductFactory()
        feature = MarketingFeatureFactory()
        ProductMarketingFeatureFactory(product=product, marketing_feature=feature)
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                ProductMarketingFeatureFactory(
                    product=product, marketing_feature=feature
                )

    def test_ordered_by_product_and_order(self):
        assert "order" in ProductMarketingFeature._meta.ordering
        assert ProductMarketingFeature.order_with_respect_to == "product"
