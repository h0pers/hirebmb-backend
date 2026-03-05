import stripe
from django.contrib.auth.models import AbstractUser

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

    @staticmethod
    def sync_customer_with_user(user: AbstractUser):
        stripe_customer, created = StripeCustomerService.get_or_create_customer(user)
        if not created:
            stripe.Customer.modify(
                stripe_customer.stripe_customer_id,
                name=user.get_full_name(),
                email=user.email,
            )

    @staticmethod
    def get_or_create_customer(user: AbstractUser) -> tuple[StripeCustomer, bool]:
        try:
            return user.stripe_customer, False
        except StripeCustomer.DoesNotExist:
            return StripeCustomerService.create_customer(user), True

    @staticmethod
    def get_active_subscription(user: AbstractUser) -> Subscription | None:
        try:
            stripe_customer = user.stripe_customer
        except StripeCustomer.DoesNotExist:
            return None
        return Subscription.objects.active(stripe_customer).first()
