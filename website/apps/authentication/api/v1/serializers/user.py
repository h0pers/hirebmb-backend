from allauth.account.models import EmailAddress
from auth_kit.serializers.user import UserSerializer as BaseUserSerializer
from rest_framework import serializers

from apps.payments.api.v1.serializers.plan import PlanInlineSerializer
from apps.payments.models import StripeCustomer
from apps.payments.services import UserPlanService, UserSubscriptionFeaturesService
from apps.payments.services.stripe import StripeCustomerService

from .email import EmailAddressSerializer


class UserSerializer(BaseUserSerializer):
    is_trial_eligible = serializers.SerializerMethodField()
    pending_email = serializers.SerializerMethodField()
    subscription_features = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()

    class Meta(BaseUserSerializer.Meta):
        fields = [
            *BaseUserSerializer.Meta.fields,
            "is_trial_eligible",
            "pending_email",
            "subscription_features",
            "plan",
        ]

    def get_is_trial_eligible(self, obj):
        try:
            return StripeCustomerService.is_trial_eligible(obj)
        except StripeCustomer.DoesNotExist:
            return True

    def get_pending_email(self, obj):
        pending = EmailAddress.objects.get_new(obj)
        return EmailAddressSerializer(pending).data if pending else None

    def get_subscription_features(self, obj):
        return UserSubscriptionFeaturesService.get_features(obj)

    def get_plan(self, obj):
        plan = UserPlanService.get_plan(obj)
        return PlanInlineSerializer(plan).data if plan else None
