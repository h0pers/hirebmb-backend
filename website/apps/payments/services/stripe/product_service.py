import logging

import stripe
from django.db import transaction
from environ import Env
from stripe import Product as StripeProduct

from apps.payments.models import Plan, Product, ProductMarketingFeature

logger = logging.getLogger(__name__)


class StripeProductService:
    PLAN_METADATA_KEY = "plan"
    IS_POPULAR_METADATA_KEY = "is_popular"
    IS_PUBLIC_METADATA_KEY = "is_public"

    @classmethod
    @transaction.atomic
    def sync_from_stripe(cls, stripe_product: StripeProduct) -> Product:
        """Upsert local Product from a Stripe Product payload.

        Reads ``metadata.plan`` (a Plan slug), ``metadata.is_popular`` and
        ``metadata.is_public`` (django-environ boolean strings) from the Stripe
        product. When a metadata key is present and valid, the corresponding
        local field is updated. When absent or invalid, the existing local
        value is left untouched.
        """
        defaults = {
            "name": stripe_product.name,
            "description": stripe_product.description or "",
            "is_active": stripe_product.active,
        }
        plan = cls._resolve_plan(stripe_product)
        if plan is not None:
            defaults["plan"] = plan

        is_popular = cls._resolve_is_popular(stripe_product)
        if is_popular is not None:
            defaults["is_popular"] = is_popular

        is_public = cls._resolve_is_public(stripe_product)
        if is_public is not None:
            defaults["is_public"] = is_public

        product, _ = Product.objects.update_or_create(
            stripe_product_id=stripe_product.id,
            defaults=defaults,
        )
        return product

    @classmethod
    def _resolve_plan(cls, stripe_product: StripeProduct) -> Plan | None:
        metadata = stripe_product.metadata or {}
        slug = metadata.get(cls.PLAN_METADATA_KEY)
        if not slug:
            return None
        try:
            return Plan.objects.get(slug=slug)
        except Plan.DoesNotExist:
            logger.warning(
                "Stripe product %s metadata.%s=%r does not match any Plan; "
                "leaving plan unchanged",
                stripe_product.id,
                cls.PLAN_METADATA_KEY,
                slug,
            )
            return None

    @classmethod
    def _resolve_is_popular(cls, stripe_product: StripeProduct) -> bool | None:
        metadata = stripe_product.metadata or {}
        if cls.IS_POPULAR_METADATA_KEY not in metadata:
            return None
        return Env.parse_value(metadata[cls.IS_POPULAR_METADATA_KEY], bool)

    @classmethod
    def _resolve_is_public(cls, stripe_product: StripeProduct) -> bool | None:
        metadata = stripe_product.metadata or {}
        if cls.IS_PUBLIC_METADATA_KEY not in metadata:
            return None
        return Env.parse_value(metadata[cls.IS_PUBLIC_METADATA_KEY], bool)

    @staticmethod
    def delete_by_stripe_id(stripe_product_id: str) -> int:
        """Hard delete local Product by Stripe id. Returns rows deleted."""
        deleted, _ = Product.objects.filter(
            stripe_product_id=stripe_product_id
        ).delete()
        return deleted

    @staticmethod
    def sync_marketing_features(product: Product) -> StripeProduct:
        """Push included ProductMarketingFeature rows to the Stripe Product."""
        features = (
            ProductMarketingFeature.objects.filter(product=product, is_included=True)
            .select_related("marketing_feature")
            .order_by("order")
        )
        return stripe.Product.modify(
            product.stripe_product_id,
            marketing_features=[
                {"name": pmf.marketing_feature.text} for pmf in features
            ],
        )
