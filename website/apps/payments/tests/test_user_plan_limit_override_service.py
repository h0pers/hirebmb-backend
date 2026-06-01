from datetime import UTC, datetime, timedelta

import pytest

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import UserPlanLimitOverrideFactory
from apps.payments.models import PlanLimit, UserPlanLimitOverride
from apps.payments.services import UserPlanLimitOverrideService

pytestmark = pytest.mark.django_db


class TestApply:
    def test_creates_when_missing(self):
        user = UserFactory()
        expires = datetime.now(UTC) + timedelta(days=7)
        row = UserPlanLimitOverrideService.apply(
            user=user,
            metric="tracker.reports",
            limit=50,
            period=PlanLimit.Period.MONTH,
            period_count=1,
            expires_at=expires,
        )
        assert row.pk is not None
        assert row.user == user
        assert row.metric == "tracker.reports"
        assert row.limit == 50
        assert row.period == PlanLimit.Period.MONTH
        assert row.period_count == 1
        assert row.expires_at == expires

    def test_updates_existing(self):
        user = UserFactory()
        existing = UserPlanLimitOverrideFactory(
            user=user,
            metric="tracker.reports",
            limit=10,
            period=PlanLimit.Period.MONTH,
            period_count=1,
        )
        row = UserPlanLimitOverrideService.apply(
            user=user,
            metric="tracker.reports",
            limit=999,
            period=PlanLimit.Period.YEAR,
            period_count=2,
            expires_at=None,
        )
        assert row.pk == existing.pk
        assert row.limit == 999
        assert row.period == PlanLimit.Period.YEAR
        assert row.period_count == 2
        assert row.expires_at is None
        assert UserPlanLimitOverride.objects.filter(user=user).count() == 1

    def test_separate_metric_creates_new_row(self):
        user = UserFactory()
        UserPlanLimitOverrideFactory(user=user, metric="tracker.reports", limit=10)
        UserPlanLimitOverrideService.apply(
            user=user,
            metric="ai.generations",
            limit=5,
            period=PlanLimit.Period.DAY,
            period_count=1,
            expires_at=None,
        )
        assert UserPlanLimitOverride.objects.filter(user=user).count() == 2


class TestRemove:
    def test_deletes_existing(self):
        user = UserFactory()
        UserPlanLimitOverrideFactory(user=user, metric="tracker.reports")
        deleted = UserPlanLimitOverrideService.remove(
            user=user, metric="tracker.reports"
        )
        assert deleted == 1
        assert not UserPlanLimitOverride.objects.filter(
            user=user, metric="tracker.reports"
        ).exists()

    def test_returns_zero_when_missing(self):
        user = UserFactory()
        deleted = UserPlanLimitOverrideService.remove(
            user=user, metric="tracker.reports"
        )
        assert deleted == 0

    def test_scoped_to_user_and_metric(self):
        user_a = UserFactory()
        user_b = UserFactory()
        UserPlanLimitOverrideFactory(user=user_a, metric="tracker.reports")
        UserPlanLimitOverrideFactory(user=user_b, metric="tracker.reports")
        UserPlanLimitOverrideFactory(user=user_a, metric="ai.generations")
        deleted = UserPlanLimitOverrideService.remove(
            user=user_a, metric="tracker.reports"
        )
        assert deleted == 1
        assert UserPlanLimitOverride.objects.filter(user=user_a).count() == 1
        assert UserPlanLimitOverride.objects.filter(user=user_b).count() == 1
