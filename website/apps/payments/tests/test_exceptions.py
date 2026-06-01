from types import SimpleNamespace

import pytest

from apps.core.exceptions import AppError
from apps.payments.exceptions import (
    MetricNotResettable,
    PaymentError,
    QuotaError,
    QuotaExceeded,
    SubscriptionError,
    SubscriptionsNoItemsError,
)


def test_payment_error_inherits_app_error():
    assert issubclass(PaymentError, AppError)


def test_quota_error_inherits_payment_error():
    assert issubclass(QuotaError, PaymentError)


def test_subscription_error_inherits_payment_error():
    assert issubclass(SubscriptionError, PaymentError)


def test_quota_exceeded_payload():
    exc = QuotaExceeded(metric="reports", limit=5, used=5)
    assert exc.metric == "reports"
    assert exc.limit == 5
    assert exc.used == 5
    assert str(exc) == "Quota exceeded for reports: 5/5"


def test_quota_exceeded_is_quota_error():
    exc = QuotaExceeded(metric="reports", limit=1, used=2)
    assert isinstance(exc, QuotaError)
    assert isinstance(exc, PaymentError)


def test_metric_not_resettable_payload():
    exc = MetricNotResettable(metric="achievements")
    assert exc.metric == "achievements"
    assert "achievements" in str(exc)
    assert "not resettable" in str(exc)


def test_metric_not_resettable_is_quota_error():
    exc = MetricNotResettable(metric="achievements")
    assert isinstance(exc, QuotaError)


def test_subscriptions_no_items_error_payload():
    fake_subscription = SimpleNamespace(stripe_subscription_id="sub_abc")
    exc = SubscriptionsNoItemsError(subscription=fake_subscription)
    assert exc.subscription is fake_subscription
    assert "sub_abc" in str(exc)
    assert "no items" in str(exc)


def test_subscriptions_no_items_error_is_subscription_error():
    fake_subscription = SimpleNamespace(stripe_subscription_id="sub_xyz")
    exc = SubscriptionsNoItemsError(subscription=fake_subscription)
    assert isinstance(exc, SubscriptionError)


def test_quota_exceeded_raisable():
    with pytest.raises(QuotaExceeded) as info:
        raise QuotaExceeded(metric="ai_generations", limit=10, used=10)
    assert info.value.metric == "ai_generations"


def test_metric_not_resettable_raisable():
    with pytest.raises(MetricNotResettable) as info:
        raise MetricNotResettable(metric="career_events")
    assert info.value.metric == "career_events"
