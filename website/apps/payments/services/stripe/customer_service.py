import stripe
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ObjectDoesNotExist

from apps.payments.models import StripeCustomer, Subscription


class StripeCustomerService:
    @staticmethod
    def create_customer(user: AbstractUser) -> StripeCustomer:
        customer = stripe.Customer.create(
            name=user.get_full_name(),
            email=user.email,
            metadata={
                "user_id": str(user.pk),
            },
        )
        return StripeCustomer.objects.create(
            stripe_customer_id=customer.id,
            user=user,
        )

    @staticmethod
    def sync_customer_with_user(user: AbstractUser):
        stripe_customer, created = StripeCustomerService.get_or_create_customer(user)
        if not created:
            stripe_customer_id = stripe_customer.stripe_customer_id
            stripe.Customer.modify(
                stripe_customer_id,
                name=user.get_full_name(),
                email=user.email,
            )

    @staticmethod
    def get_or_create_customer(user: AbstractUser) -> tuple[StripeCustomer, bool]:
        try:
            stripe_customer = user.stripe_customer
            created = False

        except ObjectDoesNotExist:
            stripe_customer = StripeCustomerService.create_customer(user)
            created = True

        return stripe_customer, created

    @staticmethod
    def get_active_subscription(user: AbstractUser) -> Subscription | None:
        stripe_customer, _ = StripeCustomerService.get_or_create_customer(user)
        return Subscription.objects.active(stripe_customer).first()
