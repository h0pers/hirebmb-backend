from rest_framework import serializers

from apps.payments.api.v1.serializers.price import PriceSerializer
from apps.payments.models import Product, ProductFeature


class ProductFeatureSerializer(serializers.ModelSerializer):
    text = serializers.CharField(source="feature.text")

    class Meta:
        model = ProductFeature
        fields = [
            "text",
            "is_included",
        ]


class ProductInlineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
        ]


class ProductSerializer(serializers.ModelSerializer):
    prices = PriceSerializer(many=True, read_only=True)
    features = ProductFeatureSerializer(
        source="productfeature_set", many=True, read_only=True
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "is_popular",
            "prices",
            "features",
        ]
