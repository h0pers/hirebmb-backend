from rest_framework.views import exception_handler as drf_default_handler

from apps.payments.api.exceptions import (
    QuotaExceededAPIError,
    SubscriptionAPIError,
)
from apps.payments.exceptions import QuotaExceeded, SubscriptionError


def api_exception_handler(exc, context):
    """Translate domain exceptions into DRF-rendered API exceptions, then defer to the default handler."""
    if isinstance(exc, QuotaExceeded):
        exc = QuotaExceededAPIError(exc)
    elif isinstance(exc, SubscriptionError):
        exc = SubscriptionAPIError(detail=str(exc) or None)

    return drf_default_handler(exc, context)
