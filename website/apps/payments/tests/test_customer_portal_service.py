import pytest

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import StripeCustomerFactory
from apps.payments.services.stripe.customer_portal_service import (
    CreateCustomerPortalDTO,
    StripeCustomerPortalService,
)

pytestmark = pytest.mark.django_db


def test_creates_portal_session_for_existing_customer(mocker):
    user = UserFactory()
    StripeCustomerFactory(user=user, stripe_customer_id="cus_abc")
    session = mocker.Mock()
    create = mocker.patch("stripe.billing_portal.Session.create", return_value=session)
    dto = CreateCustomerPortalDTO(user=user, return_url="https://x/account")

    result = StripeCustomerPortalService.create_customer_portal_session(dto)

    create.assert_called_once_with(customer="cus_abc", return_url="https://x/account")
    assert result is session


def test_creates_customer_when_missing(mocker):
    user = UserFactory()
    stripe_customer = mocker.Mock(id="cus_new")
    mocker.patch("stripe.Customer.create", return_value=stripe_customer)
    session = mocker.Mock()
    create = mocker.patch("stripe.billing_portal.Session.create", return_value=session)
    dto = CreateCustomerPortalDTO(user=user, return_url="https://x/account")

    result = StripeCustomerPortalService.create_customer_portal_session(dto)

    create.assert_called_once_with(customer="cus_new", return_url="https://x/account")
    assert result is session
