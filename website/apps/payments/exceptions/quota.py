from .base import PaymentError


class QuotaError(PaymentError):
    """Base for quota-domain exceptions."""


class QuotaExceeded(QuotaError):
    """A metered action would exceed the user's plan quota."""

    def __init__(self, metric: str, limit: int, used: int):
        self.metric = metric
        self.limit = limit
        self.used = used
        super().__init__(f"Quota exceeded for {metric}: {used}/{limit}")


class MetricNotResettable(QuotaError):
    """Attempted to reset a metric whose count is not stored as a UsageCounter (live/lifetime)."""

    def __init__(self, metric: str):
        self.metric = metric
        super().__init__(f"Metric '{metric}' is not resettable (live/lifetime count).")


class MetricNotAdjustable(QuotaError):
    """Attempted to set a metric's used count, but it is derived from a live row count."""

    def __init__(self, metric: str):
        self.metric = metric
        super().__init__(f"Metric '{metric}' is not adjustable (live/lifetime count).")
