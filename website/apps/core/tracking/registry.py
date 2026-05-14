from apps.core.tracking.providers.base import BaseTrackingProvider, ProviderName

_providers: dict[ProviderName, BaseTrackingProvider] = {}


def register_provider(provider: BaseTrackingProvider) -> None:
    _providers[provider.name] = provider


def get_provider(name: ProviderName | str) -> BaseTrackingProvider | None:
    return _providers.get(ProviderName(name))


def get_active_providers() -> list[BaseTrackingProvider]:
    return list(_providers.values())
