import pytest
from allauth.account.models import EmailAddress as AllauthEmailAddress
from allauth.socialaccount.models import SocialAccount as AllauthSocialAccount
from django.contrib.auth.models import Group as DjangoGroup

from apps.authentication.factories.user import UserFactory
from apps.authentication.models import EmailAddress, Group, SocialAccount

pytestmark = pytest.mark.django_db


class TestEmailAddressProxy:
    def test_is_proxy(self):
        assert EmailAddress._meta.proxy is True

    def test_inherits_from_allauth(self):
        assert issubclass(EmailAddress, AllauthEmailAddress)

    def test_app_label(self):
        assert EmailAddress._meta.app_label == "authentication"

    def test_verbose_name(self):
        assert str(EmailAddress._meta.verbose_name) == "email address"
        assert str(EmailAddress._meta.verbose_name_plural) == "email addresses"

    def test_writes_visible_via_parent(self):
        user = UserFactory()
        proxy = EmailAddress.objects.create(user=user, email="x@y.com")
        assert AllauthEmailAddress.objects.filter(pk=proxy.pk).exists()


class TestGroupProxy:
    def test_is_proxy(self):
        assert Group._meta.proxy is True

    def test_inherits_from_django(self):
        assert issubclass(Group, DjangoGroup)

    def test_app_label(self):
        assert Group._meta.app_label == "authentication"

    def test_verbose_name(self):
        assert str(Group._meta.verbose_name) == "group"
        assert str(Group._meta.verbose_name_plural) == "groups"


class TestSocialAccountProxy:
    def test_is_proxy(self):
        assert SocialAccount._meta.proxy is True

    def test_inherits_from_allauth(self):
        assert issubclass(SocialAccount, AllauthSocialAccount)

    def test_app_label(self):
        assert SocialAccount._meta.app_label == "authentication"

    def test_verbose_name(self):
        assert str(SocialAccount._meta.verbose_name) == "social account"
        assert str(SocialAccount._meta.verbose_name_plural) == "social accounts"
