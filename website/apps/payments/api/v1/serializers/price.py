from rest_framework import serializers

from apps.payments.models import Price


class PriceSerializer(serializers.ModelSerializer):
    price_id = serializers.CharField(source="stripe_price_id")

    class Meta:
        model = Price
        fields = [
            "price_id",
            "nickname",
            "amount",
            "amount_currency",
            "recurring_interval",
            "recurring_interval_count",
            "trial_period_days",
        ]
