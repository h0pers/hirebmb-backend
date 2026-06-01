from decimal import Decimal

from django.db import transaction
from stripe import Price as StripePrice

from apps.payments.models import Price, Product


class StripePriceService:
    @staticmethod
    @transaction.atomic
    def sync_from_stripe(stripe_price: StripePrice) -> Price:
        """Upsert local Price from a Stripe Price payload."""
        product = Product.objects.get(stripe_product_id=stripe_price.product)
        recurring = stripe_price.recurring or {}
        defaults = {
            "product": product,
            "amount": Decimal(stripe_price.unit_amount or 0) / 100,
            "amount_currency": stripe_price.currency.upper(),
            "is_active": stripe_price.active,
            "recurring_interval": recurring.get("interval", ""),
            "recurring_interval_count": recurring.get("interval_count", 1),
            "trial_period_days": recurring.get("trial_period_days"),
        }
        price, _ = Price.objects.update_or_create(
            stripe_price_id=stripe_price.id,
            defaults=defaults,
        )
        return price

    @staticmethod
    def delete_by_stripe_id(stripe_price_id: str) -> int:
        """Hard delete local Price by Stripe id. Returns rows deleted."""
        deleted, _ = Price.objects.filter(stripe_price_id=stripe_price_id).delete()
        return deleted
