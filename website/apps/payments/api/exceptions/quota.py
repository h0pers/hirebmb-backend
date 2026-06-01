from django.utils.translation import gettext_lazy as _
from rest_framework import status

from apps.payments.exceptions import QuotaExceeded

from .base import PaymentAPIError


class QuotaExceededAPIError(PaymentAPIError):
    """DRF render for QuotaExceeded; exposes metric/limit/used in the body."""

    status_code = status.HTTP_403_FORBIDDEN
    default_code = "quota_exceeded"
    default_detail = _("Quota exceeded")

    def __init__(self, source: QuotaExceeded):
        self.detail = {
            "detail": str(self.default_detail),
            "metric": source.metric,
            "limit": source.limit,
            "used": source.used,
        }
