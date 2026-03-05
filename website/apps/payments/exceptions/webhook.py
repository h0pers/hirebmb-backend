from django.utils.translation import gettext_lazy as _
from rest_framework import status

from .base import PaymentError


class WebhookError(PaymentError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "webhook_error"
    default_detail = _("Webhook error")
