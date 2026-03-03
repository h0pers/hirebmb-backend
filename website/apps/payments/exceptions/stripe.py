from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.exceptions import APIException


class StripeAPIException(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "stripe_error"
    default_detail = _("Payment provider error")
