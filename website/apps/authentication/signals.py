from allauth.account.signals import user_signed_up
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.authentication.tracking import identify_user_profile, track_user_registered

User = get_user_model()


@receiver(user_signed_up)
def on_user_signed_up(sender, request, user, **kwargs):
    track_user_registered(user)


@receiver(post_save, sender=User)
def on_user_updated(sender, instance, created, **kwargs):
    if not created:
        identify_user_profile(instance)
