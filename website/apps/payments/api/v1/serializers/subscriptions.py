from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.payments.models import Price, Subscription
from apps.payments.services.stripe.customer_service import StripeCustomerService

from .plan import PlanInlineSerializer
from .price import PriceSerializer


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
    plan = serializers.SerializerMethodField()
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
            "plan",
            "price",
        ]

    def _get_first_item(self, obj):
        if not hasattr(self, "_first_item"):
            self._first_item = obj.items.select_related("price__product__plan").first()
        return self._first_item

    def get_plan(self, obj):
        item = self._get_first_item(obj)
        if not item or not item.price or not item.price.product:
            return None
        plan = item.price.product.plan
        if plan is None:
            return None
        return PlanInlineSerializer(plan).data

    def get_price(self, obj):
        item = self._get_first_item(obj)
        if not item or not item.price:
            return None
        return PriceSerializer(item.price).data


class SubscriptionSwitchSerializer(BaseActiveSubscriptionSerializer):
    price_id = serializers.SlugRelatedField(
        slug_field="stripe_price_id",
        queryset=Price.checkout_objects.all(),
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


class ProrationLineSerializer(serializers.Serializer):
    # Stripe line type is e.g. "invoiceitem" - not exposed for now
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
    proration_lines = serializers.SerializerMethodField()

    def get_will_charge_now(self, obj):
        """True if Stripe will charge the customer immediately."""
        return (obj.get("amount_due") or 0) > 0

    def get_proration_lines(self, obj):
        """Filters only proration lines from the invoice lines data."""
        lines = (obj.get("lines") or {}).get("data", [])
        proration_lines = [
            line
            for line in lines
            if (line.get("subscription_item_details") or {}).get("proration")
        ]
        return ProrationLineSerializer(proration_lines, many=True).data


class SubscriptionSwitchOutSerializer(SubscriptionSerializer):
    client_secret = serializers.SerializerMethodField(
        help_text=(
            "Stripe PaymentIntent client secret. Present only when the plan switch "
            "requires 3D Secure authentication. Pass to stripe.handleNextAction()."
        )
    )

    class Meta(SubscriptionSerializer.Meta):
        fields = SubscriptionSerializer.Meta.fields + ["client_secret"]

    def get_client_secret(self, _obj):
        return self.context.get("client_secret")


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
        if not current_subscription.items.renewable().exists():
            raise ValidationError(
                _("This plan is no longer available. Pick a new plan.")
            )
        return attrs
