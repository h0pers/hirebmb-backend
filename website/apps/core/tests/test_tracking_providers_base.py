from unittest.mock import MagicMock, patch

import httpx
import pytest

from apps.core.tracking.exceptions import TrackingError
from apps.core.tracking.providers.base import (
    BaseTrackingProvider,
    HttpProviderMixin,
    ProviderName,
)


class _ConcreteHttpProvider(HttpProviderMixin):
    _base_url = "https://example.test"

    def _get_headers(self):
        return {"Authorization": "Bearer x"}


class TestProviderName:
    def test_enum_values(self):
        assert ProviderName.LOOPS.value == "loops"
        assert ProviderName.POSTHOG.value == "posthog"


class TestBaseTrackingProviderDuplicateGuard:
    def test_duplicate_name_subclass_rejected(self):
        # ProviderName.LOOPS already claimed by LoopsProvider via app load.
        with pytest.raises(TypeError, match="already used"):

            class _Dup(BaseTrackingProvider):
                name = ProviderName.LOOPS

                def track(self, event):
                    pass

                def identify(self, event):
                    pass

    def test_subclass_without_name_attr_ok(self):
        class _NoName(BaseTrackingProvider):
            @property
            def name(self):
                return ProviderName.POSTHOG

            def track(self, event):
                pass

            def identify(self, event):
                pass

        assert _NoName.__name__ == "_NoName"


class TestHttpProviderMixin:
    def test_client_uses_configured_base_url_and_headers(self):
        provider = _ConcreteHttpProvider()
        client = provider._client
        assert isinstance(client, httpx.Client)
        assert str(client.base_url).rstrip("/") == "https://example.test"
        assert client.headers["Authorization"] == "Bearer x"

    def test_client_is_cached(self):
        provider = _ConcreteHttpProvider()
        assert provider._client is provider._client

    def test_build_body_default_passthrough(self):
        provider = _ConcreteHttpProvider()
        assert provider._build_body({"a": 1}) == {"a": 1}

    def test_post_success_makes_request(self):
        provider = _ConcreteHttpProvider()
        mock_resp = MagicMock(is_success=True)
        with patch.object(provider, "_client") as client:
            client.request.return_value = mock_resp
            provider._post("/v1/events", {"a": 1})
            client.request.assert_called_once_with("POST", "/v1/events", json={"a": 1})

    def test_put_success_makes_request(self):
        provider = _ConcreteHttpProvider()
        mock_resp = MagicMock(is_success=True)
        with patch.object(provider, "_client") as client:
            client.request.return_value = mock_resp
            provider._put("/v1/c", {"b": 2})
            client.request.assert_called_once_with("PUT", "/v1/c", json={"b": 2})

    def test_http_error_wrapped_in_tracking_error(self):
        provider = _ConcreteHttpProvider()
        with patch.object(provider, "_client") as client:
            client.request.side_effect = httpx.ConnectError("dns")
            with pytest.raises(TrackingError, match="request failed"):
                provider._post("/x", {})

    def test_non_success_status_wrapped_in_tracking_error(self):
        provider = _ConcreteHttpProvider()
        mock_resp = MagicMock(is_success=False, status_code=500, text="boom")
        with patch.object(provider, "_client") as client:
            client.request.return_value = mock_resp
            with pytest.raises(TrackingError, match="500"):
                provider._post("/x", {})

    def test_build_body_invoked_before_sending(self):
        class _Camel(_ConcreteHttpProvider):
            def _build_body(self, body):
                return {f"x_{k}": v for k, v in body.items()}

        provider = _Camel()
        mock_resp = MagicMock(is_success=True)
        with patch.object(provider, "_client") as client:
            client.request.return_value = mock_resp
            provider._post("/p", {"a": 1})
            client.request.assert_called_once_with("POST", "/p", json={"x_a": 1})
