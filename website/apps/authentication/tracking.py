from django.contrib.auth.models import AbstractUser

from apps.core.tracking.events import EventName
from apps.core.tracking.service import TrackingService


def _identify(user: AbstractUser, traits: dict) -> None:
    TrackingService.identify(
        user_id=str(user.pk),
        email=user.email,
        traits=traits,
    )


def track_user_registered(user: AbstractUser) -> None:
    TrackingService.track(
        name=EventName.USER_REGISTERED,
        user_id=str(user.pk),
        email=user.email,
    )
    _identify(
        user,
        traits={
            "firstName": user.first_name,
            "lastName": user.last_name,
            "createdAt": user.date_joined.isoformat(),
        },
    )


def identify_user_profile(user: AbstractUser) -> None:
    _identify(
        user,
        traits={
            "firstName": user.first_name,
            "lastName": user.last_name,
        },
    )
