from django.contrib.auth.models import AbstractUser

from apps.core.tracking.events import EventName
from apps.core.tracking.service import TrackingService
from apps.tracker.models import Achievement


def track_achievement_created(user: AbstractUser, achievement: Achievement) -> None:
    TrackingService.track(
        name=EventName.ACHIEVEMENT_CREATED,
        user_id=str(user.pk),
        email=user.email,
        properties={"type": achievement.type},
    )


def track_report_generated(user: AbstractUser) -> None:
    TrackingService.track(
        name=EventName.REPORT_GENERATED,
        user_id=str(user.pk),
        email=user.email,
    )
