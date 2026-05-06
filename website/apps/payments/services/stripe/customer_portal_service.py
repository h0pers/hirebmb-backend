from dataclasses import dataclass

import stripe
from django.contrib.auth.models import AbstractUser
from stripe.billing_portal import Session

from apps.payments.services.stripe.customer_service import StripeCustomerService


@dataclass
class CreateCustomerPortalDTO:
    user: AbstractUser
    return_url: str


class StripeCustomerPortalService:
    @staticmethod
    def create_customer_portal_session(data: CreateCustomerPortalDTO) -> Session:
        stripe_customer, _ = StripeCustomerService.get_or_create_customer(data.user)
        session = stripe.billing_portal.Session.create(
            customer=stripe_customer.stripe_customer_id,
            return_url=data.return_url,
        )
        return session
