from collections.abc import Callable
from typing import Any

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ImproperlyConfigured

LiveCounter = Callable[[AbstractUser], int]


class QuotaRegistry:
    metrics: dict[str, Any] = {}
    live_counters: dict[str, LiveCounter] = {}

    @classmethod
    def register_metric(cls, metric: str, label: Any) -> None:
        metric = str(metric)
        existing = cls.metrics.get(metric)
        if existing is not None and existing != label:
            raise ImproperlyConfigured(
                f"Quota metric {metric!r} is already registered "
                f"with label {existing!r}."
            )
        cls.metrics[metric] = label

    @classmethod
    def register_live_counter(cls, metric: str, counter: LiveCounter) -> None:
        metric = str(metric)
        existing = cls.live_counters.get(metric)
        if existing is not None and existing is not counter:
            raise ImproperlyConfigured(
                f"Live counter for quota metric {metric!r} is already registered."
            )
        cls.live_counters[metric] = counter

    @classmethod
    def values(cls) -> tuple[str, ...]:
        return tuple(cls.metrics)

    @classmethod
    def choices(cls) -> tuple[tuple[str, Any], ...]:
        return tuple((metric, label) for metric, label in cls.metrics.items())

    @classmethod
    def is_metric(cls, metric: str) -> bool:
        return str(metric) in cls.metrics

    @classmethod
    def label(cls, metric: str) -> str:
        return str(cls.metrics.get(str(metric), metric))

    @classmethod
    def is_live_total(cls, metric: str) -> bool:
        return str(metric) in cls.live_counters

    @classmethod
    def live_totals(cls, user: AbstractUser) -> dict[str, int]:
        return {metric: counter(user) for metric, counter in cls.live_counters.items()}
