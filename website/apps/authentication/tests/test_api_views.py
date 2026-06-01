import pytest
from allauth.account.models import EmailAddress
from django.urls import reverse
from rest_framework.test import APIClient

from apps.authentication.factories.user import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return UserFactory(email="me@example.com")


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture(autouse=True)
def _no_email_send(mocker):
    mocker.patch(
        "apps.authentication.services.email_service.send_verification_email_to_address"
    )


class TestChangeEmailAddressView:
    @pytest.fixture
    def url(self):
        return reverse("api:authentication:v1:email-change")

    def test_requires_auth(self, url):
        response = APIClient().post(url, data={"email": "x@y.com"})
        assert response.status_code in (401, 403)

    def test_creates_pending_and_returns_201(self, auth_client, user, url):
        response = auth_client.post(url, data={"email": "new@example.com"})
        assert response.status_code == 201
        body = response.data
        assert body["email"] == "new@example.com"
        assert body["verified"] is False
        assert body["primary"] is False
        assert EmailAddress.objects.filter(
            user=user, email="new@example.com", verified=False, primary=False
        ).exists()

    def test_rejects_invalid_email(self, auth_client, url):
        response = auth_client.post(url, data={"email": "not-an-email"})
        assert response.status_code == 400

    def test_rejects_missing_email(self, auth_client, url):
        response = auth_client.post(url, data={})
        assert response.status_code == 400

    def test_rejects_current_email(self, auth_client, user, url):
        response = auth_client.post(url, data={"email": user.email})
        assert response.status_code == 400

    def test_replaces_prior_pending(self, auth_client, user, url):
        old = EmailAddress.objects.create(
            user=user, email="old-pending@example.com", verified=False, primary=False
        )
        response = auth_client.post(url, data={"email": "newer@example.com"})
        assert response.status_code == 201
        assert not EmailAddress.objects.filter(pk=old.pk).exists()


class TestCancelEmailChangeView:
    def _url(self, pk):
        return reverse("api:authentication:v1:email-cancel", args=[pk])

    def test_requires_auth(self):
        response = APIClient().delete(self._url(1))
        assert response.status_code in (401, 403)

    def test_deletes_pending(self, auth_client, user):
        pending = EmailAddress.objects.create(
            user=user, email="pending@example.com", verified=False, primary=False
        )
        response = auth_client.delete(self._url(pending.pk))
        assert response.status_code == 204
        assert not EmailAddress.objects.filter(pk=pending.pk).exists()

    def test_cannot_delete_verified(self, auth_client, user):
        verified = EmailAddress.objects.create(
            user=user, email="v@example.com", verified=True, primary=False
        )
        response = auth_client.delete(self._url(verified.pk))
        assert response.status_code == 404
        assert EmailAddress.objects.filter(pk=verified.pk).exists()

    def test_cannot_delete_primary(self, auth_client, user):
        primary = EmailAddress.objects.create(
            user=user, email=user.email, verified=False, primary=True
        )
        response = auth_client.delete(self._url(primary.pk))
        assert response.status_code == 404
        assert EmailAddress.objects.filter(pk=primary.pk).exists()

    def test_cannot_delete_other_users(self, auth_client):
        other = UserFactory()
        pending = EmailAddress.objects.create(
            user=other, email="them@example.com", verified=False, primary=False
        )
        response = auth_client.delete(self._url(pending.pk))
        assert response.status_code == 404
        assert EmailAddress.objects.filter(pk=pending.pk).exists()

    def test_404_for_missing(self, auth_client):
        response = auth_client.delete(self._url(999999))
        assert response.status_code == 404
