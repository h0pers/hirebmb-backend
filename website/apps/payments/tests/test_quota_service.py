from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.authentication.factories.user import UserFactory
from apps.payments.exceptions import MetricNotResettable, QuotaExceeded
from apps.payments.factories import (
    PlanFactory,
    PlanLimitFactory,
    UsageCounterFactory,
    UserQuotaResetFactory,
)
from apps.payments.models import PlanLimit, UsageCounter, UserQuotaReset
from apps.payments.registry import QuotaRegistry
from apps.payments.services import QuotaService
from apps.payments.services.quota_service import (
    LIVE_TOTAL_METRICS,
    RESETTABLE_METRICS,
    TOTAL_BUCKET,
    MetricUsageDTO,
    PlanLimitConfig,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def user_with_plan():
    plan = PlanFactory(slug="pro")
    user = UserFactory()
    user.plan = plan
    user.save(update_fields=["plan"])
    return user, plan


class TestCheckAndConsume:
    def test_raises_when_user_has_no_plan(self):
        user = UserFactory()
        user.plan = None
        user.save(update_fields=["plan"])
        with pytest.raises(QuotaExceeded):
            QuotaService.check_and_consume(user, "tracker.reports")

    def test_unlimited_when_metric_not_in_plan_limits(self, user_with_plan):
        user, _ = user_with_plan
        for _ in range(50):
            QuotaService.check_and_consume(user, "tracker.reports")
        counter = UsageCounter.objects.get(user=user, metric="tracker.reports")
        assert counter.count == 50

    def test_consumes_up_to_limit(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            period_count=1,
            limit=5,
        )
        for _ in range(4):
            QuotaService.check_and_consume(user, "tracker.reports")
        QuotaService.check_and_consume(user, "tracker.reports")
        counter = UsageCounter.objects.get(user=user, metric="tracker.reports")
        assert counter.count == 5

    def test_raises_and_does_not_increment_when_amount_exceeds(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            period_count=1,
            limit=5,
        )
        for _ in range(4):
            QuotaService.check_and_consume(user, "tracker.reports")
        with pytest.raises(QuotaExceeded) as info:
            QuotaService.check_and_consume(user, "tracker.reports", amount=2)
        assert info.value.limit == 5
        assert info.value.used == 4
        counter = UsageCounter.objects.get(user=user, metric="tracker.reports")
        assert counter.count == 4

    def test_uses_select_for_update(self, mocker, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            limit=5,
        )
        spy = mocker.spy(UsageCounter.objects, "select_for_update")
        QuotaService.check_and_consume(user, "tracker.reports")
        spy.assert_called_once()


class TestCheckTotal:
    def test_superuser_exempt(self):
        user = UserFactory(email="admin@example.com", is_superuser=True)
        QuotaService.check_total(user, "tracker.achievements", 9_999)

    def test_raises_when_at_limit(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.achievements",
            period=PlanLimit.Period.TOTAL,
            limit=10,
        )
        with pytest.raises(QuotaExceeded):
            QuotaService.check_total(user, "tracker.achievements", 10)

    def test_noop_when_below_limit(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.achievements",
            period=PlanLimit.Period.TOTAL,
            limit=10,
        )
        QuotaService.check_total(user, "tracker.achievements", 9)

    def test_noop_when_limit_unlimited(self, user_with_plan):
        user, _ = user_with_plan
        QuotaService.check_total(user, "tracker.achievements", 1_000_000)


class TestUsageFor:
    def test_returns_count_when_counter_exists(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            limit=10,
        )
        UsageCounterFactory(
            user=user,
            metric="tracker.reports",
            period_start=TOTAL_BUCKET,
            count=3,
        )
        assert QuotaService.usage_for(user, "tracker.reports") == 3

    def test_returns_zero_when_no_counter(self, user_with_plan):
        user, _ = user_with_plan
        assert QuotaService.usage_for(user, "tracker.reports") == 0


class TestResetCounter:
    def test_deletes_counter_rows_for_metric(self, user_with_plan):
        user, _ = user_with_plan
        UsageCounterFactory(user=user, metric="tracker.reports", count=5)
        UsageCounterFactory(
            user=user,
            metric="tracker.reports",
            period_start=datetime(2026, 1, 1, tzinfo=UTC),
            count=2,
        )
        deleted = QuotaService.reset_counter(user, "tracker.reports")
        assert deleted == 2
        assert (
            UsageCounter.objects.filter(user=user, metric="tracker.reports").count()
            == 0
        )

    def test_raises_for_non_resettable_metric(self, user_with_plan):
        user, _ = user_with_plan
        with pytest.raises(MetricNotResettable):
            QuotaService.reset_counter(user, "tracker.achievements")

    def test_leaves_other_metrics_alone(self, user_with_plan):
        user, _ = user_with_plan
        UsageCounterFactory(user=user, metric="tracker.reports", count=1)
        keep = UsageCounterFactory(user=user, metric="ai.generations", count=4)
        QuotaService.reset_counter(user, "tracker.reports")
        assert UsageCounter.objects.filter(pk=keep.pk).exists()


class TestResetAll:
    def test_deletes_resettable_metrics_only(self, user_with_plan):
        user, _ = user_with_plan
        for metric in RESETTABLE_METRICS:
            UsageCounterFactory(
                user=user,
                metric=metric,
                period_start=datetime(2026, 5, 1, tzinfo=UTC),
            )
        deleted = QuotaService.reset_all(user)
        assert deleted == len(RESETTABLE_METRICS)
        assert (
            UsageCounter.objects.filter(
                user=user, metric__in=RESETTABLE_METRICS
            ).count()
            == 0
        )

    def test_does_not_touch_live_total_metrics_rows(self, user_with_plan):
        user, _ = user_with_plan
        for metric in LIVE_TOTAL_METRICS:
            UsageCounterFactory(
                user=user,
                metric=metric,
                period_start=datetime(2026, 5, 1, tzinfo=UTC),
            )
        QuotaService.reset_all(user)
        assert UsageCounter.objects.filter(
            user=user, metric__in=LIVE_TOTAL_METRICS
        ).count() == len(LIVE_TOTAL_METRICS)


class TestResetOverride:
    def test_apply_creates_row(self, user_with_plan):
        user, _ = user_with_plan
        anchor = datetime(2026, 6, 1, tzinfo=UTC)
        row = QuotaService.apply_reset_override(user, "tracker.reports", anchor)
        assert row.next_reset_at == anchor
        assert UserQuotaReset.objects.filter(pk=row.pk).exists()

    def test_apply_updates_existing(self, user_with_plan):
        user, _ = user_with_plan
        UserQuotaResetFactory(
            user=user,
            metric="tracker.reports",
            next_reset_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
        new_anchor = datetime(2026, 7, 1, tzinfo=UTC)
        QuotaService.apply_reset_override(user, "tracker.reports", new_anchor)
        row = UserQuotaReset.objects.get(user=user, metric="tracker.reports")
        assert row.next_reset_at == new_anchor

    def test_remove_deletes_row(self, user_with_plan):
        user, _ = user_with_plan
        UserQuotaResetFactory(user=user, metric="tracker.reports")
        deleted = QuotaService.remove_reset_override(user, "tracker.reports")
        assert deleted == 1
        assert not UserQuotaReset.objects.filter(
            user=user, metric="tracker.reports"
        ).exists()


class TestSnapshot:
    def test_superuser_unlimited_across_all_metrics(self):
        user = UserFactory(email="root@example.com", is_superuser=True)
        snapshot = QuotaService.snapshot(user)
        assert {m.metric for m in snapshot.metrics} == set(QuotaRegistry.values())
        assert all(m.limit is None for m in snapshot.metrics)

    def test_user_with_no_plan_empty_limits(self):
        user = UserFactory()
        user.plan = None
        user.save(update_fields=["plan"])
        snapshot = QuotaService.snapshot(user)
        metric_set = {m.metric for m in snapshot.metrics}
        assert metric_set == set(QuotaRegistry.values())

    def test_user_with_plan_includes_metric_dto(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            limit=10,
        )
        snapshot = QuotaService.snapshot(user)
        reports = next(m for m in snapshot.metrics if m.metric == "tracker.reports")
        assert reports.limit == 10

    def test_live_total_metrics_use_related_count(self, user_with_plan, mocker):
        user, _ = user_with_plan
        mocker.patch.object(
            type(user.tracker_achievements),
            "count",
            return_value=7,
            autospec=True,
        )
        snapshot = QuotaService.snapshot(user)
        achievements = next(
            m for m in snapshot.metrics if m.metric == "tracker.achievements"
        )
        assert achievements.used == 7

    def test_counter_backed_metric_reads_usage_counter(self, user_with_plan):
        user, plan = user_with_plan
        PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            limit=10,
        )
        UsageCounterFactory(
            user=user,
            metric="tracker.reports",
            period_start=TOTAL_BUCKET,
            count=3,
        )
        snapshot = QuotaService.snapshot(user)
        reports = next(m for m in snapshot.metrics if m.metric == "tracker.reports")
        assert reports.used == 3

    def test_server_time_close_to_now(self, user_with_plan):
        user, _ = user_with_plan
        before = timezone.now()
        snapshot = QuotaService.snapshot(user)
        after = timezone.now()
        assert before <= snapshot.server_time <= after


class TestInvalidatePlanCache:
    def test_clears_cached_limits(self):
        plan = PlanFactory(slug="cached")
        cache.set(QuotaService.cache_key(plan.pk), {"x": "y"}, timeout=60)
        QuotaService.invalidate_plan_cache(plan.pk)
        assert cache.get(QuotaService.cache_key(plan.pk)) is None

    def test_signal_triggers_on_plan_limit_save(self, mocker):
        spy = mocker.spy(QuotaService, "invalidate_plan_cache")
        plan = PlanFactory(slug="signal-save")
        PlanLimitFactory(plan=plan, metric="tracker.reports")
        spy.assert_called()

    def test_signal_triggers_on_plan_limit_delete(self, mocker):
        plan = PlanFactory(slug="signal-del")
        limit = PlanLimitFactory(plan=plan, metric="tracker.reports")
        spy = mocker.spy(QuotaService, "invalidate_plan_cache")
        limit.delete()
        spy.assert_called()


class TestMetricUsageDTO:
    @staticmethod
    def _dto(**overrides):
        now = timezone.now()
        defaults = {
            "metric": "tracker.reports",
            "period": PlanLimit.Period.MONTH,
            "period_count": 1,
            "limit": 10,
            "used": 3,
            "period_start": now - timedelta(days=10),
            "period_end": now + timedelta(days=20),
            "server_time": now,
        }
        defaults.update(overrides)
        return MetricUsageDTO(**defaults)

    def test_remaining_unlimited_returns_none(self):
        assert self._dto(limit=None).remaining is None

    def test_remaining_blocked_returns_zero(self):
        assert self._dto(limit=0, used=0).remaining == 0

    def test_remaining_normal(self):
        assert self._dto(limit=10, used=3).remaining == 7

    def test_percent_used_unlimited_is_none(self):
        assert self._dto(limit=None).percent_used is None

    def test_percent_used_blocked_is_none(self):
        assert self._dto(limit=0).percent_used is None

    def test_percent_used_capped_at_100(self):
        assert self._dto(limit=10, used=999).percent_used == 100

    def test_percent_used_rounds(self):
        assert self._dto(limit=3, used=1).percent_used == 33

    def test_is_exhausted_boundary(self):
        assert self._dto(limit=5, used=5).is_exhausted is True
        assert self._dto(limit=5, used=4).is_exhausted is False
        assert self._dto(limit=None, used=999).is_exhausted is False

    def test_seconds_until_reset_none_period_end(self):
        assert self._dto(period_end=None).seconds_until_reset is None

    def test_seconds_until_reset_future(self):
        now = timezone.now()
        dto = self._dto(server_time=now, period_end=now + timedelta(seconds=60))
        assert dto.seconds_until_reset == 60

    def test_seconds_until_reset_past_clamped_to_zero(self):
        now = timezone.now()
        dto = self._dto(server_time=now, period_end=now - timedelta(seconds=30))
        assert dto.seconds_until_reset == 0


class TestPlanLimitConfig:
    def test_dataclass_frozen(self):
        config = PlanLimitConfig(limit=5, period="month", period_count=1)
        with pytest.raises(FrozenInstanceError):
            config.limit = 10
