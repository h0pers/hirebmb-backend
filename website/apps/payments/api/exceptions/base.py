from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.exceptions import APIException


class PaymentAPIError(APIException):
    """Base DRF-rendered exception for the payments API layer."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "payment_error"
    default_detail = _("Payment error")
