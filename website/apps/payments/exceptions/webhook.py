from django.utils.translation import gettext_lazy as _
from rest_framework import status

from .base import PaymentError


class WebhookError(PaymentError):
    # Always respond 200 to Stripe, even on errors.
    # Stripe retries any non-2xx response for up to 3 days, which is
    # undesirable for business logic errors (e.g. missing subscription,
    # unknown price). Returning 200 tells Stripe the event was received
    # and will not be retried. Errors are logged for investigation.
    status_code = status.HTTP_200_OK
    default_code = "webhook_error"
    default_detail = _("Webhook error")
