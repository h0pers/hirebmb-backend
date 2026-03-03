from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.payments.models import Price, Subscription
from apps.payments.services.stripe.customer_service import StripeCustomerService


class CheckoutSerializer(serializers.Serializer):
    price_id = serializers.SlugRelatedField(
        slug_field="stripe_price_id",
        queryset=Price.objects.all(),
    )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        user = self.context["request"].user
        stripe_customer, created = StripeCustomerService.get_or_create_customer(user)
        active_subscriptions = Subscription.objects.active(stripe_customer)

        if active_subscriptions.exists():
            raise ValidationError(
                _(
                    "You already have an active subscription. Consider switch subscription plan"
                )
            )

        attrs["stripe_customer"] = stripe_customer
        attrs["active_subscriptions"] = active_subscriptions

        return attrs


class CheckoutOutSerializer(serializers.Serializer):
    session_id = serializers.CharField(max_length=255)
