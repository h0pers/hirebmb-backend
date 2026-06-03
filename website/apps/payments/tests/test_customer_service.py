import pytest

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import (
    StripeCustomerFactory,
    SubscriptionFactory,
)
from apps.payments.models import StripeCustomer, Subscription
from apps.payments.services.stripe.customer_service import StripeCustomerService

pytestmark = pytest.mark.django_db


class TestCreateCustomer:
    def test_calls_stripe_and_creates_local_row(self, mocker):
        user = UserFactory(email="alice@example.com")
        stripe_customer = mocker.Mock(id="cus_new")
        create = mocker.patch("stripe.Customer.create", return_value=stripe_customer)

        local = StripeCustomerService.create_customer(user)

        create.assert_called_once()
        kwargs = create.call_args.kwargs
        assert kwargs["email"] == "alice@example.com"
        assert kwargs["metadata"] == {"user_id": str(user.pk)}
        assert local.stripe_customer_id == "cus_new"
        assert local.user == user


class TestGetOrCreateCustomer:
    def test_returns_existing_with_false(self, mocker):
        mocker.patch("stripe.Customer.create")
        user = UserFactory()
        existing = StripeCustomerFactory(user=user, stripe_customer_id="cus_x")

        got, created = StripeCustomerService.get_or_create_customer(user)

        assert got == existing
        assert created is False

    def test_creates_when_missing(self, mocker):
        user = UserFactory()
        stripe_customer = mocker.Mock(id="cus_new")
        mocker.patch("stripe.Customer.create", return_value=stripe_customer)

        got, created = StripeCustomerService.get_or_create_customer(user)

        assert created is True
        assert got.stripe_customer_id == "cus_new"
        assert StripeCustomer.objects.filter(user=user).exists()

    def test_uses_select_for_update_on_user(self, mocker):
        user = UserFactory()
        StripeCustomerFactory(user=user, stripe_customer_id="cus_x")
        mocker.patch("stripe.Customer.create")
        spy = mocker.spy(user.__class__.objects, "select_for_update")

        StripeCustomerService.get_or_create_customer(user)

        spy.assert_called_once()


class TestSyncCustomerWithUser:
    def test_modifies_when_customer_existed(self, mocker):
        user = UserFactory(email="alice@example.com")
        StripeCustomerFactory(user=user, stripe_customer_id="cus_abc")
        modify = mocker.patch("stripe.Customer.modify")

        StripeCustomerService.sync_customer_with_user(user)

        modify.assert_called_once()
        args, kwargs = modify.call_args
        assert args == ("cus_abc",)
        assert kwargs["email"] == "alice@example.com"

    def test_does_not_modify_when_customer_just_created(self, mocker):
        user = UserFactory()
        mocker.patch("stripe.Customer.create", return_value=mocker.Mock(id="cus_new"))
        modify = mocker.patch("stripe.Customer.modify")

        StripeCustomerService.sync_customer_with_user(user)

        modify.assert_not_called()


class TestMarkTrialUsed:
    def test_sets_flag_and_persists(self):
        user = UserFactory()
        StripeCustomerFactory(user=user, has_used_trial=False)
        StripeCustomerService.mark_trial_used(user)
        user.stripe_customer.refresh_from_db()
        assert user.stripe_customer.has_used_trial is True


class TestIsTrialEligible:
    def test_true_when_not_used(self):
        user = UserFactory()
        StripeCustomerFactory(user=user, has_used_trial=False)
        assert StripeCustomerService.is_trial_eligible(user) is True

    def test_false_when_used(self):
        user = UserFactory()
        StripeCustomerFactory(user=user, has_used_trial=True)
        assert StripeCustomerService.is_trial_eligible(user) is False

    def test_true_when_no_stripe_customer(self):
        user = UserFactory()
        assert StripeCustomerService.is_trial_eligible(user) is True


class TestGetActiveSubscription:
    def test_returns_first_active(self):
        user = UserFactory()
        customer = StripeCustomerFactory(user=user, stripe_customer_id="cus_x")
        sub = SubscriptionFactory(
            stripe_subscription_id="sub_active",
            customer=customer,
            status=Subscription.Status.ACTIVE,
        )
        assert StripeCustomerService.get_active_subscription(user) == sub

    def test_returns_none_when_no_stripe_customer(self):
        user = UserFactory()
        assert StripeCustomerService.get_active_subscription(user) is None


@pytest.fixture
def _silence_stripe_listings(mocker):
    yield
