from allauth.account.models import EmailAddress
from auth_kit.serializers.user import UserSerializer as BaseUserSerializer
from rest_framework import serializers

from apps.authentication.services import UserSubscriptionFeaturesService
from apps.payments.models import StripeCustomer
from apps.payments.services.stripe import StripeCustomerService

from .email import EmailAddressSerializer


class UserSerializer(BaseUserSerializer):
    is_trial_eligible = serializers.SerializerMethodField()
    pending_email = serializers.SerializerMethodField()
    subscription_features = serializers.SerializerMethodField()

    class Meta(BaseUserSerializer.Meta):
        fields = [
            *BaseUserSerializer.Meta.fields,
            "is_trial_eligible",
            "pending_email",
            "subscription_features",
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
        features = UserSubscriptionFeaturesService.get_features(obj)
        return features.to_dict()
