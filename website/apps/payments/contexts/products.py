from decimal import ROUND_HALF_UP, Decimal

from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

from apps.payments.models import Product


def active_products(request) -> dict:
    products_qs = Product.active_objects.prefetch_related(
        "prices", "productfeature_set__feature"
    )

    products = []
    for product in products_qs:
        prices = list(product.prices.filter(is_active=True))
        monthly = next((p for p in prices if p.recurring_interval == "month"), None)
        annual = next((p for p in prices if p.recurring_interval == "year"), None)
        features = [
            {"text": pf.feature.text, "is_included": pf.is_included}
            for pf in product.productfeature_set.all()
        ]
        products.append(
            {
                "name": product.name,
                "description": product.description,
                "is_popular": product.is_popular,
                "features": features,
                "monthly": {
                    "price_id": monthly.stripe_price_id,
                    "amount": monthly.amount,
                    "billed_label": _("billed monthly"),
                    "trial_period_days": monthly.trial_period_days,
                }
                if monthly
                else None,
                "annual": {
                    "price_id": annual.stripe_price_id,
                    "amount_per_month": Money(
                        (annual.amount.amount / 12).quantize(
                            Decimal("0.01"), rounding=ROUND_HALF_UP
                        ),
                        annual.amount.currency,
                    ),
                    "billed_label": _("billed %(amount)s/yr")
                    % {"amount": annual.amount},
                    "trial_period_days": annual.trial_period_days,
                }
                if annual
                else None,
            }
        )

    return {"products": products}
