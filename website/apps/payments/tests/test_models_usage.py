from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, transaction

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import UsageCounterFactory, UserQuotaResetFactory

pytestmark = pytest.mark.django_db


class TestUsageCounter:
    def test_str_format(self):
        user = UserFactory(email="alice@example.com")
        period = datetime(2026, 5, 1, tzinfo=UTC)
        counter = UsageCounterFactory(
            user=user,
            metric="tracker.reports",
            period_start=period,
            count=3,
        )
        rendered = str(counter)
        assert rendered.startswith(f"{user} - tracker.reports - 2026-05-01 00:00")
        assert rendered.endswith("= 3")

    def test_unique_user_metric_period_constraint(self):
        user = UserFactory()
        period = datetime(2026, 5, 1, tzinfo=UTC)
        UsageCounterFactory(user=user, metric="tracker.reports", period_start=period)
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                UsageCounterFactory(
                    user=user,
                    metric="tracker.reports",
                    period_start=period,
                )

    def test_count_defaults_zero(self):
        counter = UsageCounterFactory()
        assert counter.count == 0


class TestUserQuotaReset:
    def test_str_format(self):
        user = UserFactory(email="bob@example.com")
        anchor = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
        reset = UserQuotaResetFactory(
            user=user, metric="tracker.reports", next_reset_at=anchor
        )
        rendered = str(reset)
        assert rendered.startswith(f"{user} - tracker.reports -> 2026-06-01 12:00")

    def test_unique_user_quota_reset_constraint(self):
        user = UserFactory()
        UserQuotaResetFactory(user=user, metric="tracker.reports")
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                UserQuotaResetFactory(user=user, metric="tracker.reports")
