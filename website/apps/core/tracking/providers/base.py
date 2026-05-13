import logging
from abc import ABC, abstractmethod
from functools import cached_property
from typing import Any

import httpx

from apps.core.tracking.events import IdentifyEvent, TrackingEvent
from apps.core.tracking.exceptions import TrackingError

logger = logging.getLogger(__name__)


class BaseTrackingProvider(ABC):
    @abstractmethod
    def track(self, event: TrackingEvent) -> None: ...

    @abstractmethod
    def identify(self, event: IdentifyEvent) -> None: ...


class HttpProviderMixin:
    """
    Mixin for providers that communicate with external APIs over HTTP.

    Subclasses must set `_base_url` and override `_get_headers()` to supply
    provider-specific auth (ApiKey, Bearer, Basic, etc.). Override `_build_body()`
    to reshape request bodies (key casing, field renaming, etc.). Values are
    expected to be JSON-safe primitives (callers serialize via Pydantic).
    """

    _base_url: str = ""
    _timeout: int = 5

    def _get_headers(self) -> dict[str, str]:
        return {}

    def _build_body(self, body: dict[str, Any]) -> dict[str, Any]:
        return body

    @cached_property
    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self._base_url,
            headers=self._get_headers(),
            timeout=self._timeout,
        )

    def _request(self, method: str, path: str, body: dict[str, Any]) -> None:
        try:
            resp = self._client.request(method, path, json=self._build_body(body))
        except httpx.HTTPError as exc:
            raise TrackingError(
                f"{self.__class__.__name__} request failed: {exc}"
            ) from exc
        if not resp.is_success:
            raise TrackingError(
                f"{self.__class__.__name__} {method} {path} returned {resp.status_code}: {resp.text}"
            )

    def _post(self, path: str, body: dict[str, Any]) -> None:
        self._request("POST", path, body)

    def _put(self, path: str, body: dict[str, Any]) -> None:
        self._request("PUT", path, body)
