from datetime import UTC, datetime

import factory
from factory.django import DjangoModelFactory

from apps.authentication.factories.user import UserFactory
from apps.payments.models import (
    PlanLimit,
    UsageCounter,
    UserPlanLimitOverride,
    UserQuotaReset,
)


class UsageCounterFactory(DjangoModelFactory):
    class Meta:
        model = UsageCounter

    user = factory.SubFactory(UserFactory)
    metric = "tracker.reports"
    period_start = factory.LazyFunction(lambda: datetime.now(UTC))
    count = 0


class UserQuotaResetFactory(DjangoModelFactory):
    class Meta:
        model = UserQuotaReset

    user = factory.SubFactory(UserFactory)
    metric = "tracker.reports"
    next_reset_at = factory.LazyFunction(lambda: datetime.now(UTC))


class UserPlanLimitOverrideFactory(DjangoModelFactory):
    class Meta:
        model = UserPlanLimitOverride

    user = factory.SubFactory(UserFactory)
    metric = "tracker.reports"
    period = PlanLimit.Period.MONTH
    period_count = 1
    limit = 100
    expires_at = None
