from apps.core.tracking.providers.base import BaseTrackingProvider

_providers: list[BaseTrackingProvider] = []


def register_provider(provider: BaseTrackingProvider) -> None:
    _providers.append(provider)


def get_active_providers() -> list[BaseTrackingProvider]:
    return _providers
