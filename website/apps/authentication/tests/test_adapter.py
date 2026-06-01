import pytest
from auth_kit.app_settings import auth_kit_settings

from apps.authentication.adapter import AccountAdapter

pytestmark = pytest.mark.django_db


class _FakeConfirmation:
    def __init__(self, key):
        self.key = key


class TestAccountAdapter:
    def test_get_email_confirmation_url_uses_auth_kit(self, mocker):
        build = mocker.patch(
            "apps.authentication.adapter.build_frontend_url",
            return_value="https://example.com/verify?key=abc",
        )
        adapter = AccountAdapter()
        url = adapter.get_email_confirmation_url(
            request=None, emailconfirmation=_FakeConfirmation(key="abc")
        )
        assert url == "https://example.com/verify?key=abc"
        build.assert_called_once_with(
            auth_kit_settings.FRONTEND_BASE_URL,
            auth_kit_settings.REGISTER_EMAIL_CONFIRM_PATH,
            {"key": "abc"},
        )

    def test_subclasses_default_adapter(self):
        from allauth.account.adapter import DefaultAccountAdapter

        assert issubclass(AccountAdapter, DefaultAccountAdapter)
