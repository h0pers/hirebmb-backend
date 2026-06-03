import stripe
from django.contrib.auth.models import AbstractUser
from django.db import transaction

from apps.payments.models import StripeCustomer, Subscription


class StripeCustomerService:
    @staticmethod
    def create_customer(user: AbstractUser) -> StripeCustomer:
        customer = stripe.Customer.create(
            name=user.get_full_name(),
            email=user.email,
            metadata={"user_id": str(user.pk)},
        )
        return StripeCustomer.objects.create(
            stripe_customer_id=customer.id,
            user=user,
        )

    @classmethod
    def sync_customer_with_user(cls, user: AbstractUser):
        stripe_customer, created = cls.get_or_create_customer(user)
        if not created:
            stripe.Customer.modify(
                stripe_customer.stripe_customer_id,
                name=user.get_full_name(),
                email=user.email,
            )

    @classmethod
    @transaction.atomic
    def get_or_create_customer(cls, user: AbstractUser) -> tuple[StripeCustomer, bool]:
        # Lock the user row to serialize concurrent requests for the same user.
        # Without this, two concurrent checkouts could both see DoesNotExist
        # and create duplicate Stripe customers.
        user.__class__.objects.select_for_update().get(pk=user.pk)
        try:
            return StripeCustomer.objects.get(user=user), False
        except StripeCustomer.DoesNotExist:
            return cls.create_customer(user), True

    @staticmethod
    def mark_trial_used(user: AbstractUser) -> None:
        user.stripe_customer.has_used_trial = True
        user.stripe_customer.save(update_fields=["has_used_trial"])

    @staticmethod
    def is_trial_eligible(user: AbstractUser) -> bool:
        try:
            return not user.stripe_customer.has_used_trial
        except StripeCustomer.DoesNotExist:
            return True

    @staticmethod
    def get_active_subscription(user: AbstractUser) -> Subscription | None:
        try:
            stripe_customer = user.stripe_customer
        except StripeCustomer.DoesNotExist:
            return None
        return Subscription.objects.active(stripe_customer).first()
