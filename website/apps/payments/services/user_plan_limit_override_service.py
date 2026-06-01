from datetime import datetime

from django.contrib.auth.models import AbstractUser

from apps.payments.models import UserPlanLimitOverride


class UserPlanLimitOverrideService:
    """Mutate UserPlanLimitOverride rows. Reads go through the model's QuerySet directly."""

    @classmethod
    def apply(
        cls,
        user: AbstractUser,
        metric: str,
        limit: int,
        period: str,
        period_count: int,
        expires_at: datetime | None,
    ) -> UserPlanLimitOverride:
        row, _ = UserPlanLimitOverride.objects.update_or_create(
            user=user,
            metric=metric,
            defaults={
                "limit": limit,
                "period": period,
                "period_count": period_count,
                "expires_at": expires_at,
            },
        )
        return row

    @classmethod
    def remove(cls, user: AbstractUser, metric: str) -> int:
        deleted, _ = UserPlanLimitOverride.objects.filter(
            user=user, metric=metric
        ).delete()
        return deleted
