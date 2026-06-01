from django.db.models import Exists, OuterRef, Prefetch, Q, QuerySet

from apps.payments.models import Plan, Price, Product, Subscription


class PlanService:
    @staticmethod
    def get_default_free_plan() -> Plan | None:
        """
        Returns project default-free plan.
        """
        return Plan.published_objects.filter(is_default_free=True).first()

    @staticmethod
    def has_active_subscribers(plan: Plan) -> bool:
        return Subscription.objects.filter(
            status__in=Subscription.ACTIVE_STATUSES,
            items__price__product__plan=plan,
        ).exists()

    @staticmethod
    def list_public_with_pricing() -> QuerySet[Plan]:
        """Public plans with checkout-ready products or the default free plan, with marketing features."""
        checkout_prices = Price.checkout_objects.all()
        display_products = Product.published_objects.subscriptions().filter(
            Exists(checkout_prices.filter(product=OuterRef("pk")))
            | Q(plan__is_default_free=True)
        )
        return Plan.published_objects.filter(
            Exists(display_products.filter(plan=OuterRef("pk")))
            | Q(is_default_free=True)
        ).prefetch_related(
            "limits",
            Prefetch(
                "products",
                queryset=display_products.prefetch_related(
                    Prefetch("prices", queryset=Price.display_objects.all()),
                    "productmarketingfeature_set__marketing_feature",
                ),
            ),
        )
