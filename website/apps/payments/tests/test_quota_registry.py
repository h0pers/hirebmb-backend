import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.payments.registry import QuotaRegistry


class TestQuotaRegistry:
    def test_register_metric_is_idempotent_for_same_label(self):
        original = dict(QuotaRegistry.metrics)
        try:
            QuotaRegistry.metrics = {}
            QuotaRegistry.register_metric("app.metric", "Metric")
            QuotaRegistry.register_metric("app.metric", "Metric")
            assert QuotaRegistry.choices() == (("app.metric", "Metric"),)
        finally:
            QuotaRegistry.metrics = original

    def test_register_metric_rejects_conflicting_label(self):
        original = dict(QuotaRegistry.metrics)
        try:
            QuotaRegistry.metrics = {}
            QuotaRegistry.register_metric("app.metric", "Metric")
            with pytest.raises(ImproperlyConfigured):
                QuotaRegistry.register_metric("app.metric", "Other metric")
        finally:
            QuotaRegistry.metrics = original
