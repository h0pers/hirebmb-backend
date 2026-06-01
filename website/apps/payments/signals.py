import logging

from django.contrib.auth import get_user_model
from django.db.models.signals import post_delete, post_save
from django.dispatch import Signal, receiver

from apps.payments.models import PlanLimit
from apps.payments.services.plan_service import PlanService
from apps.payments.services.quota_service import QuotaService
from apps.payments.services.stripe.customer_service import StripeCustomerService
from apps.payments.tracking import (
    track_subscription_cancelled,
    track_subscription_renewed,
    track_subscription_started,
    track_subscription_switched,
)

subscription_started = Signal()
subscription_cancelled = Signal()
subscription_switched = Signal()
subscription_renewed = Signal()

User = get_user_model()
logger = logging.getLogger(__name__)


@receiver([post_save, post_delete], sender=PlanLimit)
def bust_plan_limits_cache(sender, instance, **kwargs):
    QuotaService.invalidate_plan_cache(instance.plan_id)


@receiver(post_save, sender=User)
def assign_default_plan_on_user_create(sender, instance, created, **kwargs):
    if not created or instance.plan_id is not None:
        return
    plan = PlanService.get_default_free_plan()
    if plan is None:
        return
    User.objects.filter(pk=instance.pk).update(plan=plan)
    instance.plan = plan


def create_stripe_customer_on_signup(sender, request, user, **kwargs):
    try:
        StripeCustomerService.create_customer(user)
    except Exception:
        logger.exception("Failed to create Stripe customer for user %s", user.pk)


def connect_signup_signal() -> None:
    from allauth.account.signals import user_signed_up

    user_signed_up.connect(
        create_stripe_customer_on_signup,
        dispatch_uid="payments.create_stripe_customer_on_signup",
    )


@receiver(subscription_started)
def on_subscription_started(sender, subscription, **kwargs):
    track_subscription_started(subscription)


@receiver(subscription_cancelled)
def on_subscription_cancelled(sender, subscription, **kwargs):
    track_subscription_cancelled(subscription)


@receiver(subscription_switched)
def on_subscription_switched(sender, subscription, new_price, **kwargs):
    track_subscription_switched(subscription, new_price)


@receiver(subscription_renewed)
def on_subscription_renewed(sender, subscription, **kwargs):
    track_subscription_renewed(subscription)
