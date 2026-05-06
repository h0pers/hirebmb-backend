from django.utils.translation import gettext_lazy as _

from apps.payments.models import Product
from apps.payments.utils import cents_to_display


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
                    "amount": cents_to_display(monthly.unit_amount),
                    "billed_label": _("billed monthly"),
                    "trial_period_days": monthly.trial_period_days,
                }
                if monthly
                else None,
                "annual": {
                    "price_id": annual.stripe_price_id,
                    "amount_per_month": cents_to_display(
                        round(annual.unit_amount / 12)
                    ),
                    "billed_label": _("billed $%(amount)s/yr")
                    % {"amount": cents_to_display(annual.unit_amount)},
                    "trial_period_days": annual.trial_period_days,
                }
                if annual
                else None,
            }
        )

    return {"products": products}
