from rest_framework import serializers

from apps.payments.api.v1.serializers.price import PriceSerializer
from apps.payments.api.v1.serializers.products import ProductMarketingFeatureSerializer
from apps.payments.models import Plan, PlanLimit, Product


class PlanLimitSerializer(serializers.ModelSerializer):
    """One PlanLimit row (metric/period/limit). Absent row means unlimited."""

    class Meta:
        model = PlanLimit
        fields = [
            "metric",
            "period",
            "limit",
        ]


class PlanProductSerializer(serializers.ModelSerializer):
    """Product nested under a Plan. Plan owns naming - no name/description here."""

    prices = PriceSerializer(many=True, read_only=True)
    features = ProductMarketingFeatureSerializer(
        source="productmarketingfeature_set", many=True, read_only=True
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "is_active",
            "is_popular",
            "prices",
            "features",
        ]


class PlanInlineSerializer(serializers.ModelSerializer):
    """Plan identity fields embedded inside Subscription or User payloads."""

    class Meta:
        model = Plan
        fields = [
            "slug",
            "name",
            "description",
            "is_default_free",
        ]


class PlanSerializer(serializers.ModelSerializer):
    """Full Plan payload for /plans/ - identity + limits + displayable products."""

    limits = PlanLimitSerializer(many=True, read_only=True)
    products = PlanProductSerializer(many=True, read_only=True)

    class Meta:
        model = Plan
        fields = [
            "slug",
            "name",
            "description",
            "is_default_free",
            "limits",
            "products",
        ]
