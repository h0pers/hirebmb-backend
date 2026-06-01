import pytest
from rest_framework.test import APIRequestFactory

from apps.authentication.api.throttling import ManageEmailThrottle
from apps.authentication.factories.user import UserFactory

pytestmark = pytest.mark.django_db


class TestAllauthActionThrottle:
    def test_manage_email_action(self):
        assert ManageEmailThrottle.action == "manage_email"

    def test_allow_request_calls_ratelimit_consume(self, mocker):
        consume = mocker.patch(
            "apps.authentication.api.throttling.ratelimit.consume",
            return_value=True,
        )
        user = UserFactory()
        request = APIRequestFactory().post("/")
        request.user = user
        throttle = ManageEmailThrottle()
        assert throttle.allow_request(request, view=None) is True
        consume.assert_called_once_with(request, action="manage_email", user=user)

    def test_allow_request_passes_none_for_anonymous(self, mocker):
        from django.contrib.auth.models import AnonymousUser

        consume = mocker.patch(
            "apps.authentication.api.throttling.ratelimit.consume",
            return_value=True,
        )
        request = APIRequestFactory().post("/")
        request.user = AnonymousUser()
        throttle = ManageEmailThrottle()
        throttle.allow_request(request, view=None)
        kwargs = consume.call_args.kwargs
        assert kwargs["user"] is None

    def test_allow_request_false_when_consume_returns_falsy(self, mocker):
        mocker.patch(
            "apps.authentication.api.throttling.ratelimit.consume",
            return_value=None,
        )
        user = UserFactory()
        request = APIRequestFactory().post("/")
        request.user = user
        throttle = ManageEmailThrottle()
        assert throttle.allow_request(request, view=None) is False
