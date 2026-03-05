from django.utils.translation import gettext_lazy as _
from rest_framework import status

from apps.core.exceptions import AppError


class PaymentError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "payment_error"
    default_detail = _("Payment error")
