from rest_framework import serializers

from apps.payments.models import Price


class PriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Price
        fields = [
            "id",
            "stripe_price_id",
            "nickname",
            "currency",
            "unit_amount",
            "recurring_interval",
            "recurring_interval_count",
        ]
