from types import SimpleNamespace
from unittest.mock import patch

from rest_framework import status
from rest_framework.exceptions import NotFound

from apps.core.api.exception_handler import api_exception_handler
from apps.payments.api.exceptions import QuotaExceededAPIError, SubscriptionAPIError
from apps.payments.exceptions import QuotaExceeded, SubscriptionError


def _context():
    return {"view": SimpleNamespace(), "request": SimpleNamespace()}


class TestQuotaExceededTranslation:
    def test_translates_to_api_error(self):
        exc = QuotaExceeded(metric="reports", limit=3, used=3)
        with patch(
            "apps.core.api.exception_handler.drf_default_handler"
        ) as default_handler:
            api_exception_handler(exc, _context())
        forwarded = default_handler.call_args.args[0]
        assert isinstance(forwarded, QuotaExceededAPIError)

    def test_response_body_carries_metric(self):
        exc = QuotaExceeded(metric="ai_messages", limit=10, used=10)
        resp = api_exception_handler(exc, _context())
        assert resp.status_code == status.HTTP_403_FORBIDDEN
        assert resp.data["metric"] == "ai_messages"
        assert resp.data["limit"] == 10
        assert resp.data["used"] == 10


class TestSubscriptionErrorTranslation:
    def test_translates_to_api_error(self):
        exc = SubscriptionError("nothing to renew")
        with patch(
            "apps.core.api.exception_handler.drf_default_handler"
        ) as default_handler:
            api_exception_handler(exc, _context())
        forwarded = default_handler.call_args.args[0]
        assert isinstance(forwarded, SubscriptionAPIError)
        assert "nothing to renew" in str(forwarded.detail)

    def test_empty_message_uses_default_detail(self):
        exc = SubscriptionError("")
        with patch(
            "apps.core.api.exception_handler.drf_default_handler"
        ) as default_handler:
            api_exception_handler(exc, _context())
        forwarded = default_handler.call_args.args[0]
        assert isinstance(forwarded, SubscriptionAPIError)
        assert str(forwarded.detail) == str(SubscriptionAPIError.default_detail)


class TestPassthrough:
    def test_unhandled_exception_forwarded_unchanged(self):
        exc = NotFound("missing")
        with patch(
            "apps.core.api.exception_handler.drf_default_handler",
            return_value="handled",
        ) as default_handler:
            result = api_exception_handler(exc, _context())
        assert result == "handled"
        assert default_handler.call_args.args[0] is exc
