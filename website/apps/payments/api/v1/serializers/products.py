from rest_framework import serializers

from apps.payments.models import ProductMarketingFeature


class ProductMarketingFeatureSerializer(serializers.ModelSerializer):
    text = serializers.CharField(source="marketing_feature.text")

    class Meta:
        model = ProductMarketingFeature
        fields = [
            "text",
            "is_included",
        ]
