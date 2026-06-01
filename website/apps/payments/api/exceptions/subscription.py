from django.utils.translation import gettext_lazy as _
from rest_framework import status

from .base import PaymentAPIError


class SubscriptionAPIError(PaymentAPIError):
    """DRF render for SubscriptionError."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "subscription_error"
    default_detail = _("Subscription error")
