import pytest
from allauth.account.signals import user_signed_up
from django.contrib.auth import get_user_model

from apps.authentication.factories.user import UserFactory
from apps.payments import signals
from apps.payments.factories import PlanFactory, PlanLimitFactory

User = get_user_model()

pytestmark = pytest.mark.django_db


class TestBustPlanLimitsCache:
    def test_post_save_invalidates(self, mocker):
        invalidate = mocker.patch(
            "apps.payments.signals.QuotaService.invalidate_plan_cache"
        )
        plan = PlanFactory(slug="pro")
        PlanLimitFactory(plan=plan, metric="tracker.reports", limit=5)
        invalidate.assert_called_with(plan.id)

    def test_post_delete_invalidates(self, mocker):
        plan = PlanFactory(slug="pro")
        limit = PlanLimitFactory(plan=plan, metric="tracker.reports", limit=5)
        invalidate = mocker.patch(
            "apps.payments.signals.QuotaService.invalidate_plan_cache"
        )
        limit.delete()
        invalidate.assert_called_with(plan.id)


class TestAssignDefaultPlanOnUserCreate:
    def test_assigns_when_default_plan_exists(self):
        plan = PlanFactory(slug="free", is_default_free=True)
        user = UserFactory()
        user.refresh_from_db()
        assert user.plan == plan

    def test_noop_when_no_default_plan(self):
        user = UserFactory()
        user.refresh_from_db()
        assert user.plan is None

    def test_noop_on_update(self):
        plan = PlanFactory(slug="free", is_default_free=True)
        user = UserFactory()
        other_plan = PlanFactory(slug="pro")
        User.objects.filter(pk=user.pk).update(plan=other_plan)
        user.refresh_from_db()
        user.first_name = "Changed"
        user.save()
        user.refresh_from_db()
        assert user.plan == other_plan
        assert user.plan != plan

    def test_noop_when_plan_already_set(self, mocker):
        plan = PlanFactory(slug="free", is_default_free=True)
        other = PlanFactory(slug="pro")
        # Manually create user with pre-set plan
        user = User.objects.create_user(
            email="pre@example.com", password="x", plan=other
        )
        assert user.plan == other
        # Default plan not overwritten
        user.refresh_from_db()
        assert user.plan == other
        assert user.plan != plan


class TestCreateStripeCustomerOnSignup:
    def test_connect_signup_signal_registers_receiver(self, mocker):
        user_signed_up.disconnect(
            dispatch_uid="payments.create_stripe_customer_on_signup"
        )
        create = mocker.patch(
            "apps.payments.signals.StripeCustomerService.create_customer"
        )
        user = UserFactory()

        try:
            signals.connect_signup_signal()
            user_signed_up.send(sender=User, request=None, user=user)
            create.assert_called_once_with(user)
        finally:
            signals.connect_signup_signal()

    def test_creates_customer_on_signup(self, mocker):
        create = mocker.patch(
            "apps.payments.signals.StripeCustomerService.create_customer"
        )
        user = UserFactory()
        user_signed_up.send(sender=User, request=None, user=user)
        create.assert_called_once_with(user)

    def test_swallows_exception(self, mocker, caplog):
        mocker.patch(
            "apps.payments.signals.StripeCustomerService.create_customer",
            side_effect=RuntimeError("boom"),
        )
        user = UserFactory()
        with caplog.at_level("ERROR"):
            user_signed_up.send(sender=User, request=None, user=user)
        assert "Failed to create Stripe customer" in caplog.text
