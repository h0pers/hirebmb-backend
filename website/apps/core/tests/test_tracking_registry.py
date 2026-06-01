from unittest.mock import patch

import pytest

from apps.core.tracking import registry
from apps.core.tracking.providers.base import BaseTrackingProvider, ProviderName


class _StubProvider(BaseTrackingProvider):
    def __init__(self, name: ProviderName):
        self._name = name

    @property
    def name(self) -> ProviderName:
        return self._name

    def track(self, event):
        pass

    def identify(self, event):
        pass


@pytest.fixture
def empty_registry():
    with patch.object(registry, "_providers", {}) as fake:
        yield fake


def test_register_provider_stores_by_name(empty_registry):
    provider = _StubProvider(ProviderName.LOOPS)
    registry.register_provider(provider)
    assert empty_registry == {ProviderName.LOOPS: provider}


def test_register_provider_replaces_existing(empty_registry):
    first = _StubProvider(ProviderName.POSTHOG)
    second = _StubProvider(ProviderName.POSTHOG)
    registry.register_provider(first)
    registry.register_provider(second)
    assert empty_registry[ProviderName.POSTHOG] is second


def test_get_provider_with_enum(empty_registry):
    provider = _StubProvider(ProviderName.LOOPS)
    registry.register_provider(provider)
    assert registry.get_provider(ProviderName.LOOPS) is provider


def test_get_provider_with_string(empty_registry):
    provider = _StubProvider(ProviderName.LOOPS)
    registry.register_provider(provider)
    assert registry.get_provider("loops") is provider


def test_get_provider_missing_returns_none(empty_registry):
    assert registry.get_provider(ProviderName.LOOPS) is None


def test_get_provider_unknown_string_raises():
    with pytest.raises(ValueError):
        registry.get_provider("not-a-provider")


def test_get_active_providers_returns_list(empty_registry):
    loops = _StubProvider(ProviderName.LOOPS)
    posthog = _StubProvider(ProviderName.POSTHOG)
    registry.register_provider(loops)
    registry.register_provider(posthog)
    active = registry.get_active_providers()
    assert set(active) == {loops, posthog}


def test_get_active_providers_empty(empty_registry):
    assert registry.get_active_providers() == []
