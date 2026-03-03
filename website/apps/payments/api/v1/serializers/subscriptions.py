from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.payments.models import Price, Subscription
from apps.payments.services.stripe.customer_service import StripeCustomerService


class BaseActiveSubscriptionSerializer(serializers.Serializer):
    """
    Base serializer that ensures the user has an active subscription and
    exposes it as `current_subscription` in validated data.
    """

    subscription_attr_name = "current_subscription"

    def validate(self, attrs):
        attrs = super().validate(attrs)

        request = self.context.get("request")
        if request is None or not hasattr(request, "user"):
            raise AssertionError(
                "BaseActiveSubscriptionSerializer requires `request` in context."
            )

        user = request.user
        current_subscription = StripeCustomerService.get_active_subscription(user)

        if current_subscription is None:
            raise ValidationError(_("User does not have any active subscription."))

        attrs[self.subscription_attr_name] = current_subscription
        return attrs


class SubscriptionSerializer(serializers.ModelSerializer):
    product = serializers.SerializerMethodField()
    price = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = [
            "stripe_subscription_id",
            "status",
            "current_period_start",
            "current_period_end",
            "cancel_at_period_end",
            "canceled_at",
            "trial_start",
            "trial_end",
            "product",
            "price",
        ]

    def get_product(self, obj):
        item = obj.items.select_related("price__product").first()
        if not item or not item.price or not item.price.product:
            return None
        product = item.price.product
        return {
            "id": product.id,
            "name": product.name,
            "description": product.description,
        }

    def get_price(self, obj):
        item = obj.items.select_related("price").first()
        if not item or not item.price:
            return None
        price = item.price
        return {
            "id": price.id,
            "stripe_price_id": price.stripe_price_id,
            "nickname": price.nickname,
            "currency": price.currency,
            "unit_amount": price.unit_amount,
        }


class SubscriptionSwitchSerializer(BaseActiveSubscriptionSerializer):
    price_id = serializers.SlugRelatedField(
        slug_field="stripe_price_id",
        queryset=Price.objects.all(),
    )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        new_price = attrs["price_id"]
        current_subscription = attrs["current_subscription"]

        if current_subscription.items.filter(price=new_price).exists():
            raise ValidationError(
                {"price_id": _("Can not change subscription to the same")}
            )

        return attrs


class SubscriptionSwitchOutSerializer(serializers.Serializer):
    pass


class ProrationLineSerializer(serializers.Serializer):
    # type = serializers.ChoiceField(choices=("credit", "debit"))
    amount = serializers.IntegerField()
    description = serializers.CharField()

    period_start = serializers.IntegerField(source="period.start")
    period_end = serializers.IntegerField(source="period.end")


class PreviewSubscriptionSwitchSerializer(SubscriptionSwitchSerializer):
    pass


class PreviewSubscriptionSwitchOutSerializer(serializers.Serializer):
    currency = serializers.CharField()
    amount_due = serializers.IntegerField()
    total = serializers.IntegerField()
    starting_balance = serializers.IntegerField()
    ending_balance = serializers.IntegerField()

    will_charge_now = serializers.SerializerMethodField()
    proration_lines = ProrationLineSerializer(many=True, read_only=True)

    def get_will_charge_now(self, obj):
        """
        True, если Stripe реально что-то спишет сейчас.
        """
        return (obj.get("amount_due") or 0) > 0

    def get_proration_lines(self, obj):
        """
        Собираем только праорейшен-строки из invoice["lines"]["data"].
        """
        lines = (obj.get("lines") or {}).get("data", [])
        proration_lines_raw = [
            line
            for line in lines
            if (line.get("subscription_item_details") or {}).get("proration")
        ]

        return ProrationLineSerializer(proration_lines_raw, many=True).data


class CancelSubscriptionSerializer(BaseActiveSubscriptionSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        current_subscription = attrs["current_subscription"]
        if current_subscription.cancel_at_period_end:
            raise ValidationError(_("Subscription already canceled"))
        return attrs


class RenewSubscriptionSerializer(BaseActiveSubscriptionSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        current_subscription = attrs["current_subscription"]
        if not current_subscription.cancel_at_period_end:
            raise ValidationError(_("Subscription is active"))
        return attrs
