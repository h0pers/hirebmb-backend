import pytest
from allauth.account.models import EmailAddress
from django.test import RequestFactory

from apps.authentication.factories.user import UserFactory
from apps.authentication.services import request_email_change

pytestmark = pytest.mark.django_db


@pytest.fixture
def request_obj():
    return RequestFactory().post("/")


class TestRequestEmailChange:
    def test_creates_pending_address(self, request_obj, mocker):
        send = mocker.patch(
            "apps.authentication.services.email_service.send_verification_email_to_address"
        )
        user = UserFactory(email="old@example.com")
        pending = request_email_change(request_obj, user, "new@example.com")
        assert pending.user == user
        assert pending.email == "new@example.com"
        assert pending.verified is False
        assert pending.primary is False
        send.assert_called_once_with(request_obj, pending)

    def test_lowercases_new_email(self, request_obj, mocker):
        mocker.patch(
            "apps.authentication.services.email_service.send_verification_email_to_address"
        )
        user = UserFactory()
        pending = request_email_change(request_obj, user, "MIXED@Case.COM")
        assert pending.email == "mixed@case.com"

    def test_deletes_prior_pending_change(self, request_obj, mocker):
        mocker.patch(
            "apps.authentication.services.email_service.send_verification_email_to_address"
        )
        user = UserFactory()
        old_pending = EmailAddress.objects.create(
            user=user, email="prev@example.com", verified=False, primary=False
        )
        new_pending = request_email_change(request_obj, user, "fresh@example.com")
        assert not EmailAddress.objects.filter(pk=old_pending.pk).exists()
        assert EmailAddress.objects.filter(pk=new_pending.pk).exists()

    def test_does_not_touch_primary_address(self, request_obj, mocker):
        mocker.patch(
            "apps.authentication.services.email_service.send_verification_email_to_address"
        )
        user = UserFactory(email="primary@example.com")
        primary = EmailAddress.objects.create(
            user=user, email="primary@example.com", verified=False, primary=True
        )
        request_email_change(request_obj, user, "next@example.com")
        assert EmailAddress.objects.filter(pk=primary.pk).exists()

    def test_does_not_touch_verified_address(self, request_obj, mocker):
        mocker.patch(
            "apps.authentication.services.email_service.send_verification_email_to_address"
        )
        user = UserFactory()
        verified = EmailAddress.objects.create(
            user=user, email="verified@example.com", verified=True, primary=False
        )
        request_email_change(request_obj, user, "another@example.com")
        assert EmailAddress.objects.filter(pk=verified.pk).exists()

    def test_does_not_touch_other_users_pending(self, request_obj, mocker):
        mocker.patch(
            "apps.authentication.services.email_service.send_verification_email_to_address"
        )
        user_a = UserFactory()
        user_b = UserFactory()
        other_pending = EmailAddress.objects.create(
            user=user_b, email="other@example.com", verified=False, primary=False
        )
        request_email_change(request_obj, user_a, "new@example.com")
        assert EmailAddress.objects.filter(pk=other_pending.pk).exists()
