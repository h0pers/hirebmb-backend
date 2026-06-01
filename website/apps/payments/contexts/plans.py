from decimal import ROUND_HALF_UP, Decimal

from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

from apps.payments.models import Price
from apps.payments.services import PlanService


def active_plans() -> dict:
    plans = []
    for plan in PlanService.list_public_with_pricing():
        products = []
        for product in plan.products.all():
            prices = list(product.prices.all())
            monthly = next(
                (
                    p
                    for p in prices
                    if p.recurring_interval == Price.BillingInterval.MONTH
                ),
                None,
            )
            annual = next(
                (
                    p
                    for p in prices
                    if p.recurring_interval == Price.BillingInterval.YEAR
                ),
                None,
            )
            one_time = next(
                (p for p in prices if not p.recurring_interval),
                None,
            )
            marketing_features = [
                {"text": pmf.marketing_feature.text, "is_included": pmf.is_included}
                for pmf in product.productmarketingfeature_set.all()
            ]
            products.append(
                {
                    "id": product.id,
                    "is_popular": product.is_popular,
                    "marketing_features": marketing_features,
                    "monthly_price": {
                        "price_id": monthly.stripe_price_id,
                        "amount": monthly.amount,
                        "billed_label": _("billed monthly"),
                        "trial_period_days": monthly.trial_period_days,
                    }
                    if monthly
                    else None,
                    "annual_price": {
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
                    "one_time_price": {
                        "price_id": one_time.stripe_price_id,
                        "amount": one_time.amount,
                        "trial_period_days": one_time.trial_period_days,
                    }
                    if one_time
                    else None,
                }
            )

        plans.append(
            {
                "slug": plan.slug,
                "name": plan.name,
                "description": plan.description,
                "is_default_free": plan.is_default_free,
                "limits": [
                    {
                        "metric": limit.metric,
                        "period": limit.period,
                        "limit": limit.limit,
                    }
                    for limit in plan.limits.all()
                ],
                "products": products,
            }
        )

    return {"plans": plans}
