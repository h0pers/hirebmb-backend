from types import SimpleNamespace

import pytest

from apps.payments.factories import (
    MarketingFeatureFactory,
    PlanFactory,
    ProductFactory,
    ProductMarketingFeatureFactory,
)
from apps.payments.models import Product
from apps.payments.services.stripe.product_service import StripeProductService

pytestmark = pytest.mark.django_db


def _stripe_product(
    *,
    stripe_id="prod_new",
    name="Pro",
    description="",
    active=True,
    metadata=None,
):
    return SimpleNamespace(
        id=stripe_id,
        name=name,
        description=description,
        active=active,
        metadata=metadata or {},
    )


def test_sync_creates_new_product():
    stripe_product = _stripe_product(stripe_id="prod_new", name="Pro")
    product = StripeProductService.sync_from_stripe(stripe_product)
    assert product.stripe_product_id == "prod_new"
    assert product.name == "Pro"
    assert product.is_active is True


def test_sync_updates_existing_by_stripe_product_id():
    existing = ProductFactory(stripe_product_id="prod_dup", name="Old")
    stripe_product = _stripe_product(stripe_id="prod_dup", name="New")
    product = StripeProductService.sync_from_stripe(stripe_product)
    assert product.pk == existing.pk
    assert product.name == "New"


def test_metadata_plan_known_slug_resolves_to_plan():
    plan = PlanFactory(slug="pro")
    stripe_product = _stripe_product(stripe_id="prod_pro", metadata={"plan": "pro"})
    product = StripeProductService.sync_from_stripe(stripe_product)
    assert product.plan == plan


def test_metadata_plan_unknown_slug_leaves_plan_unchanged(caplog):
    existing_plan = PlanFactory(slug="pro")
    ProductFactory(stripe_product_id="prod_dup", plan=existing_plan)
    stripe_product = _stripe_product(
        stripe_id="prod_dup", metadata={"plan": "nonexistent"}
    )
    with caplog.at_level("WARNING"):
        product = StripeProductService.sync_from_stripe(stripe_product)
    product.refresh_from_db()
    assert product.plan == existing_plan
    assert "does not match any Plan" in caplog.text


def test_metadata_plan_absent_does_not_change_plan():
    existing_plan = PlanFactory(slug="pro")
    ProductFactory(stripe_product_id="prod_keep", plan=existing_plan)
    stripe_product = _stripe_product(stripe_id="prod_keep", metadata={})
    product = StripeProductService.sync_from_stripe(stripe_product)
    product.refresh_from_db()
    assert product.plan == existing_plan


def test_metadata_is_popular_true_sets_flag():
    stripe_product = _stripe_product(
        stripe_id="prod_pop", metadata={"is_popular": "true"}
    )
    product = StripeProductService.sync_from_stripe(stripe_product)
    assert product.is_popular is True


def test_metadata_is_popular_absent_does_not_touch_flag():
    ProductFactory(stripe_product_id="prod_keep", is_popular=True)
    stripe_product = _stripe_product(stripe_id="prod_keep", metadata={})
    product = StripeProductService.sync_from_stripe(stripe_product)
    product.refresh_from_db()
    assert product.is_popular is True


def test_metadata_is_public_false_sets_flag():
    stripe_product = _stripe_product(
        stripe_id="prod_internal", metadata={"is_public": "false"}
    )
    product = StripeProductService.sync_from_stripe(stripe_product)
    assert product.is_public is False


def test_metadata_is_public_absent_does_not_touch_flag():
    ProductFactory(stripe_product_id="prod_keep", is_public=False)
    stripe_product = _stripe_product(stripe_id="prod_keep", metadata={})
    product = StripeProductService.sync_from_stripe(stripe_product)
    product.refresh_from_db()
    assert product.is_public is False


def test_delete_by_stripe_id_returns_count():
    ProductFactory(stripe_product_id="prod_del")
    ProductFactory(stripe_product_id="prod_keep")
    assert StripeProductService.delete_by_stripe_id("prod_del") == 1
    assert not Product.objects.filter(stripe_product_id="prod_del").exists()
    assert Product.objects.filter(stripe_product_id="prod_keep").exists()


def test_sync_marketing_features_calls_stripe_modify_in_order(mocker):
    product = ProductFactory(stripe_product_id="prod_pmf")
    f1 = MarketingFeatureFactory(text="First")
    f2 = MarketingFeatureFactory(text="Second")
    f3 = MarketingFeatureFactory(text="Excluded")
    ProductMarketingFeatureFactory(
        product=product, marketing_feature=f1, is_included=True
    )
    ProductMarketingFeatureFactory(
        product=product, marketing_feature=f2, is_included=True
    )
    ProductMarketingFeatureFactory(
        product=product, marketing_feature=f3, is_included=False
    )
    modify = mocker.patch("stripe.Product.modify")
    StripeProductService.sync_marketing_features(product)
    modify.assert_called_once()
    args, kwargs = modify.call_args
    assert args == ("prod_pmf",)
    assert kwargs["marketing_features"] == [
        {"name": "First"},
        {"name": "Second"},
    ]
