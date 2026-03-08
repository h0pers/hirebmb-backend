from rest_framework import serializers

from apps.payments.api.v1.serializers.price import PriceSerializer
from apps.payments.models import Product


class ProductInlineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "description"]


class ProductSerializer(serializers.ModelSerializer):
    prices = PriceSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "description", "is_active", "prices"]
