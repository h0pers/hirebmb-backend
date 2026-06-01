from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from asgiref.sync import sync_to_async
from dateutil.relativedelta import relativedelta
from django.contrib.auth.models import AbstractUser
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from apps.payments.exceptions import (
    MetricNotAdjustable,
    MetricNotResettable,
    QuotaExceeded,
)
from apps.payments.models import (
    Plan,
    PlanLimit,
    UsageCounter,
    UserPlanLimitOverride,
    UserQuotaReset,
)
from apps.payments.registry import QuotaRegistry
from apps.payments.services.user_plan_service import UserPlanService

SCHEMA_FIELDS: tuple[str, ...] = ("limit", "period", "period_count")
SCHEMA_FINGERPRINT: str = ",".join(SCHEMA_FIELDS)
PLAN_LIMITS_CACHE_TTL: int = 60 * 60

LIVE_TOTAL_METRICS = QuotaRegistry.live_counters


class ResettableMetrics:
    def __contains__(self, metric: str) -> bool:
        return str(metric) in self._values()

    def __iter__(self):
        return iter(self._values())

    def __len__(self) -> int:
        return len(self._values())

    @staticmethod
    def _values() -> frozenset[str]:
        return frozenset(set(QuotaRegistry.values()) - set(LIVE_TOTAL_METRICS))


RESETTABLE_METRICS = ResettableMetrics()

TOTAL_BUCKET: datetime = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass(frozen=True, slots=True)
class PlanLimitConfig:
    """Cached projection of one PlanLimit row. Fields must match SCHEMA_FIELDS."""

    limit: int | None
    period: str
    period_count: int


UNLIMITED_DEFAULT = PlanLimitConfig(
    limit=None, period=PlanLimit.Period.TOTAL, period_count=1
)
NO_PLAN_DEFAULT = PlanLimitConfig(
    limit=0, period=PlanLimit.Period.TOTAL, period_count=1
)

PlanLimits = dict[str, PlanLimitConfig]


@dataclass
class MetricUsageDTO:
    """Per-metric usage state. Derived display fields live on this DTO as @property so every presenter agrees."""

    metric: str
    period: str
    period_count: int
    limit: int | None
    used: int
    period_start: datetime | None
    period_end: datetime | None
    server_time: datetime
    is_overridden: bool = False
    override_expires_at: datetime | None = None

    @property
    def metric_label(self) -> str:
        return QuotaRegistry.label(self.metric)

    @property
    def period_label(self) -> str:
        return str(PlanLimit.Period(self.period).label)

    @property
    def is_unlimited(self) -> bool:
        return self.limit is None

    @property
    def is_blocked(self) -> bool:
        return self.limit == 0

    @property
    def remaining(self) -> int | None:
        if self.is_unlimited:
            return None
        return max(self.limit - self.used, 0)

    @property
    def percent_used(self) -> int | None:
        if self.is_unlimited or self.is_blocked:
            return None
        return min(round((self.used / self.limit) * 100), 100)

    @property
    def is_exhausted(self) -> bool:
        return not self.is_unlimited and self.used >= self.limit

    @property
    def seconds_until_reset(self) -> int | None:
        if self.period_end is None:
            return None
        return max(int((self.period_end - self.server_time).total_seconds()), 0)


@dataclass
class QuotaSnapshotDTO:
    """Full quota state for one user at one point in time."""

    server_time: datetime
    metrics: list[MetricUsageDTO]


class QuotaService:
    """Per-user quota enforcement and reporting against PlanLimit rows."""

    @staticmethod
    def cache_key(plan_id: int) -> str:
        """Cache key for one plan's limits mapping. Fingerprint pins the value shape."""
        return f"plan_limits:{plan_id}:{SCHEMA_FINGERPRINT}"

    @classmethod
    def check_and_consume(
        cls, user: AbstractUser, metric: str, amount: int = 1
    ) -> None:
        """Increment the metric's period counter; raise QuotaExceeded if it would pass the limit."""
        config = cls._limit_for(user, metric)
        with transaction.atomic():
            counter, _ = UsageCounter.objects.select_for_update().get_or_create(
                user=user,
                metric=metric,
                period_start=cls._storage_key(user, metric, config),
            )
            if config.limit is not None and counter.count + amount > config.limit:
                raise QuotaExceeded(metric, config.limit, counter.count)
            counter.count += amount
            counter.save(update_fields=["count"])

    @classmethod
    async def acheck_and_consume(
        cls, user: AbstractUser, metric: str, amount: int = 1
    ) -> None:
        """Async wrapper around check_and_consume for async views."""
        await sync_to_async(cls.check_and_consume)(user, metric, amount)

    @classmethod
    def refund(cls, user: AbstractUser, metric: str, amount: int = 1) -> None:
        """Decrement the metric's period counter. No-op for live-total or missing rows. Floor at 0."""
        if QuotaRegistry.is_live_total(metric):
            return
        config = cls._limit_for(user, metric)
        with transaction.atomic():
            counter = (
                UsageCounter.objects.select_for_update()
                .filter(
                    user=user,
                    metric=metric,
                    period_start=cls._storage_key(user, metric, config),
                )
                .first()
            )
            if counter is None:
                return
            counter.count = max(counter.count - amount, 0)
            counter.save(update_fields=["count"])

    @classmethod
    async def arefund(cls, user: AbstractUser, metric: str, amount: int = 1) -> None:
        """Async wrapper around refund for async views."""
        await sync_to_async(cls.refund)(user, metric, amount)

    @classmethod
    def check_total(cls, user: AbstractUser, metric: str, current_count: int) -> None:
        """Raise QuotaExceeded when a lifetime-cap metric is at or above its limit. Superusers exempt."""
        if user.is_superuser:
            return
        config = cls._limit_for(user, metric)
        if config.limit is not None and current_count >= config.limit:
            raise QuotaExceeded(metric, config.limit, current_count)

    @classmethod
    def usage_for(cls, user: AbstractUser, metric: str) -> int:
        """Return the current period's counter for a metric, or 0 if none yet."""
        config = cls._limit_for(user, metric)
        counter = UsageCounter.objects.filter(
            user=user,
            metric=metric,
            period_start=cls._storage_key(user, metric, config),
        ).first()
        return counter.count if counter else 0

    @classmethod
    def set_usage(cls, user: AbstractUser, metric: str, count: int) -> None:
        """Force the current period's counter to `count`. Rejects metrics whose used is a live row count."""
        if QuotaRegistry.is_live_total(metric):
            raise MetricNotAdjustable(metric)
        config = cls._limit_for(user, metric)
        storage_key = cls._storage_key(user, metric, config)
        with transaction.atomic():
            UsageCounter.objects.update_or_create(
                user=user,
                metric=metric,
                period_start=storage_key,
                defaults={"count": count},
            )

    @classmethod
    def reset_counter(cls, user: AbstractUser, metric: str) -> int:
        """Delete every UsageCounter row for a user+metric across all periods. Returns rows deleted."""
        if metric not in RESETTABLE_METRICS:
            raise MetricNotResettable(metric)
        deleted, _ = UsageCounter.objects.filter(user=user, metric=metric).delete()
        return deleted

    @classmethod
    def reset_all(cls, user: AbstractUser) -> int:
        """Delete every UsageCounter row for a user across all resettable metrics. Returns rows deleted."""
        deleted, _ = UsageCounter.objects.filter(
            user=user, metric__in=RESETTABLE_METRICS
        ).delete()
        return deleted

    @classmethod
    def apply_reset_override(
        cls, user: AbstractUser, metric: str, anchor: datetime
    ) -> UserQuotaReset:
        """Create or update the per-user, per-metric quota cycle anchor."""
        row, _ = UserQuotaReset.objects.update_or_create(
            user=user, metric=metric, defaults={"next_reset_at": anchor}
        )
        return row

    @classmethod
    def remove_reset_override(cls, user: AbstractUser, metric: str) -> int:
        """Delete the override row so the user falls back to date_joined-based anchor."""
        deleted, _ = UserQuotaReset.objects.filter(user=user, metric=metric).delete()
        return deleted

    @classmethod
    def snapshot(cls, user: AbstractUser) -> QuotaSnapshotDTO:
        """Build the full quota state for a user: server time and every metric's usage."""
        now = timezone.now()
        # Superusers have no limits.
        if user.is_superuser:
            plan_limits: PlanLimits = {}
        else:
            plan = UserPlanService.get_plan(user)
            plan_limits = cls._plan_limits(plan) if plan else {}

        override_configs: dict[str, PlanLimitConfig] = {}
        override_expiry: dict[str, datetime | None] = {}
        if not user.is_superuser:
            for row in UserPlanLimitOverride.objects.active(now=now).filter(user=user):
                override_configs[row.metric] = PlanLimitConfig(
                    limit=row.limit,
                    period=row.period,
                    period_count=row.period_count,
                )
                override_expiry[row.metric] = row.expires_at

        reset_overrides: dict[str, datetime] = dict(
            UserQuotaReset.objects.filter(user=user).values_list(
                "metric", "next_reset_at"
            )
        )
        live_totals = QuotaRegistry.live_totals(user)
        counters_by_key: dict[tuple[str, datetime], int] = {
            (m, ps): c
            for m, ps, c in UsageCounter.objects.filter(user=user).values_list(
                "metric", "period_start", "count"
            )
        }
        metrics: list[MetricUsageDTO] = []
        for metric in QuotaRegistry.values():
            if metric in override_configs:
                config = override_configs[metric]
                is_overridden = True
            else:
                config = plan_limits.get(metric, UNLIMITED_DEFAULT)
                is_overridden = False
            storage_key = cls._storage_key(
                user, metric, config, prefetched_resets=reset_overrides
            )
            period_start = (
                None if config.period == PlanLimit.Period.TOTAL else storage_key
            )
            period_end = cls._period_end(
                config.period, config.period_count, period_start
            )

            if QuotaRegistry.is_live_total(metric):
                used = live_totals.get(metric, 0)
            else:
                used = counters_by_key.get((metric, storage_key), 0)

            metrics.append(
                MetricUsageDTO(
                    metric=metric,
                    period=config.period,
                    period_count=config.period_count,
                    limit=config.limit,
                    used=used,
                    period_start=period_start,
                    period_end=period_end,
                    server_time=now,
                    is_overridden=is_overridden,
                    override_expires_at=override_expiry.get(metric),
                )
            )
        return QuotaSnapshotDTO(server_time=now, metrics=metrics)

    @classmethod
    def usage_summary(cls, user: AbstractUser) -> list[MetricUsageDTO]:
        """Back-compat shim: return only the per-metric list from snapshot()."""
        return cls.snapshot(user).metrics

    @classmethod
    def _limit_for(cls, user: AbstractUser, metric: str) -> PlanLimitConfig:
        """Resolve PlanLimitConfig for a user+metric. Active override wins over plan; no plan -> deny."""
        override = (
            UserPlanLimitOverride.objects.active()
            .filter(user=user, metric=metric)
            .values("limit", "period", "period_count")
            .first()
        )
        if override is not None:
            return PlanLimitConfig(**override)
        plan = UserPlanService.get_plan(user)
        if plan is None:
            return NO_PLAN_DEFAULT
        return cls._plan_limits(plan).get(metric, UNLIMITED_DEFAULT)

    @classmethod
    def invalidate_plan_cache(cls, plan_id: int) -> None:
        """Drop the cached limits mapping for one plan (called from PlanLimit save/delete signal)."""
        cache.delete(cls.cache_key(plan_id))

    @classmethod
    def _plan_limits(cls, plan: Plan) -> PlanLimits:
        """Return the cached {metric: PlanLimitConfig} mapping for one plan."""
        key = cls.cache_key(plan.pk)
        cached = cache.get(key)
        if cached is not None:
            return cached
        limits: PlanLimits = {
            pl.metric: PlanLimitConfig(**{f: getattr(pl, f) for f in SCHEMA_FIELDS})
            for pl in plan.limits.all()
        }
        cache.set(key, limits, timeout=PLAN_LIMITS_CACHE_TTL)
        return limits

    @classmethod
    def _storage_key(
        cls,
        user: AbstractUser,
        metric: str,
        config: PlanLimitConfig,
        *,
        prefetched_resets: dict[str, datetime] | None = None,
    ) -> datetime:
        """DB-storable period_start for UsageCounter. TOTAL uses a fixed sentinel (non-null required)."""
        if config.period == PlanLimit.Period.TOTAL:
            return TOTAL_BUCKET
        if prefetched_resets is not None:
            override = prefetched_resets.get(metric)
        else:
            override = (
                UserQuotaReset.objects.filter(user=user, metric=metric)
                .values_list("next_reset_at", flat=True)
                .first()
            )
        anchor = (
            override if override is not None else cls._anchor_for(user, config.period)
        )
        now = (
            timezone.now()
            if config.period == PlanLimit.Period.HOUR
            else timezone.localtime()
        )
        return cls._bucket_start(config.period, config.period_count, anchor, now)

    @staticmethod
    def _period_end(
        period: str,
        period_count: int,
        period_start: datetime | None,
    ) -> datetime | None:
        """When the current bucket rolls over. None for TOTAL."""
        if period == PlanLimit.Period.TOTAL or period_start is None:
            return None
        if period == PlanLimit.Period.HOUR:
            return period_start + timedelta(hours=period_count)
        if period == PlanLimit.Period.DAY:
            return period_start + timedelta(days=period_count)
        if period == PlanLimit.Period.WEEK:
            return period_start + timedelta(days=7 * period_count)
        if period == PlanLimit.Period.MONTH:
            return period_start + relativedelta(months=period_count)
        if period == PlanLimit.Period.YEAR:
            return period_start + relativedelta(years=period_count)
        return None

    @staticmethod
    def _anchor_for(user: AbstractUser, period: str) -> datetime:
        """Per-user anchor for a period, derived from date_joined (truncated to the period grain)."""
        joined = user.date_joined
        if period == PlanLimit.Period.HOUR:
            return joined.replace(minute=0, second=0, microsecond=0)
        local = timezone.localtime(joined)
        midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
        if period == PlanLimit.Period.WEEK:
            return midnight - timedelta(days=midnight.weekday())
        return midnight

    @staticmethod
    def _bucket_start(
        period: str,
        period_count: int,
        anchor: datetime,
        now: datetime,
    ) -> datetime:
        """Floor `now` to the start of its bucket (anchor + N * period_count units)."""
        if period == PlanLimit.Period.HOUR:
            elapsed = int((now - anchor).total_seconds() // 3600)
            bucket = elapsed // period_count
            return anchor + timedelta(hours=bucket * period_count)
        if period == PlanLimit.Period.DAY:
            elapsed = (now - anchor).days
            bucket = elapsed // period_count
            return anchor + timedelta(days=bucket * period_count)
        if period == PlanLimit.Period.WEEK:
            elapsed = (now - anchor).days // 7
            bucket = elapsed // period_count
            return anchor + timedelta(weeks=bucket * period_count)
        if period == PlanLimit.Period.MONTH:
            elapsed = (now.year - anchor.year) * 12 + (now.month - anchor.month)
            if (now.day, now.time()) < (anchor.day, anchor.time()):
                elapsed -= 1
            bucket = elapsed // period_count
            return anchor + relativedelta(months=bucket * period_count)
        if period == PlanLimit.Period.YEAR:
            elapsed = now.year - anchor.year
            if (now.month, now.day, now.time()) < (
                anchor.month,
                anchor.day,
                anchor.time(),
            ):
                elapsed -= 1
            bucket = elapsed // period_count
            return anchor + relativedelta(years=bucket * period_count)
        return anchor
