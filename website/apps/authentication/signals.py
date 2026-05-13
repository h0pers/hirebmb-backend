from allauth.account.signals import user_signed_up
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.core.tracking import EventName, TrackingService

User = get_user_model()


@receiver(user_signed_up)
def on_user_signed_up(sender, request, user, **kwargs):
    TrackingService.track(
        name=EventName.USER_REGISTERED,
        user_id=str(user.pk),
        email=user.email,
    )
    TrackingService.identify(
        user_id=str(user.pk),
        email=user.email,
        traits={
            "firstName": user.first_name,
            "lastName": user.last_name,
            "createdAt": user.date_joined.isoformat(),
        },
    )


@receiver(post_save, sender=User)
def on_user_updated(sender, instance, created, **kwargs):
    if not created:
        TrackingService.identify(
            user_id=str(instance.pk),
            email=instance.email,
            traits={
                "firstName": instance.first_name,
                "lastName": instance.last_name,
            },
        )
