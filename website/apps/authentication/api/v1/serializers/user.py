from allauth.account.models import EmailAddress
from auth_kit.serializers.user import UserSerializer as BaseUserSerializer
from rest_framework import serializers

from apps.payments.models import StripeCustomer
from apps.payments.services.stripe.customer_service import StripeCustomerService

from .email import EmailAddressSerializer


class UserSerializer(BaseUserSerializer):
    is_trial_eligible = serializers.SerializerMethodField()
    pending_email = serializers.SerializerMethodField()

    class Meta(BaseUserSerializer.Meta):
        fields = [*BaseUserSerializer.Meta.fields, "is_trial_eligible", "pending_email"]

    def get_is_trial_eligible(self, obj):
        try:
            return StripeCustomerService.is_trial_eligible(obj)
        except StripeCustomer.DoesNotExist:
            return True

    def get_pending_email(self, obj):
        pending = EmailAddress.objects.get_new(obj)
        return EmailAddressSerializer(pending).data if pending else None
