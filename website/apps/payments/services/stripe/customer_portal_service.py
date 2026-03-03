import stripe
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from stripe.billing_portal import Session

from apps.payments.services.stripe.customer_service import StripeCustomerService


class StripeCustomerPortalService:
    @staticmethod
    def create_customer_portal_session(
        user: AbstractUser,
        return_url: str = settings.STRIPE_CUSTOMER_PORTAL_RETURN_URL,
    ) -> Session:
        stripe_customer, _ = StripeCustomerService.get_or_create_customer(user)
        stripe_customer_id = stripe_customer.stripe_customer_id
        session = stripe.billing_portal.Session.create(
            customer=stripe_customer_id,
            return_url=return_url,
        )
        return session
