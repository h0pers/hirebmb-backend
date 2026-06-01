import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.authentication.factories.user import UserFactory
from apps.authentication.models import CustomUser, CustomUserManager
from apps.payments.factories import PlanFactory

pytestmark = pytest.mark.django_db


class TestCustomUserModel:
    def test_str_returns_email(self):
        user = UserFactory(email="alice@example.com")
        assert str(user) == "alice@example.com"

    def test_email_is_unique(self):
        UserFactory(email="dup@example.com")
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                CustomUser.objects.create_user(email="dup@example.com", password="x")

    def test_username_field_is_email(self):
        assert CustomUser.USERNAME_FIELD == "email"
        assert CustomUser.REQUIRED_FIELDS == []

    def test_username_attribute_is_none(self):
        user = UserFactory()
        assert user.username is None

    def test_plan_optional(self):
        user = UserFactory()
        assert user.plan is None

    def test_plan_set_via_fk(self):
        plan = PlanFactory(slug="pro")
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        user.refresh_from_db()
        assert user.plan == plan

    def test_plan_set_null_on_plan_delete(self):
        plan = PlanFactory(slug="del-me")
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        plan.delete()
        user.refresh_from_db()
        assert user.plan is None

    def test_users_related_name_on_plan(self):
        plan = PlanFactory(slug="x")
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        assert user in plan.users.all()


class TestCustomUserManager:
    def test_objects_is_custom_manager(self):
        assert isinstance(CustomUser.objects, CustomUserManager)

    def test_get_user_model_returns_custom(self):
        assert get_user_model() is CustomUser

    def test_create_user_normalizes_email(self):
        user = CustomUser.objects.create_user(email="Foo@EXAMPLE.com", password="pw")
        assert user.email == "Foo@example.com"

    def test_create_user_hashes_password(self):
        user = CustomUser.objects.create_user(email="a@b.com", password="pw")
        assert user.password != "pw"
        assert user.check_password("pw")

    def test_create_user_defaults_not_staff_not_superuser(self):
        user = CustomUser.objects.create_user(email="a@b.com", password="pw")
        assert user.is_staff is False
        assert user.is_superuser is False

    def test_create_user_requires_email(self):
        with pytest.raises(ValueError, match="email must be set"):
            CustomUser.objects.create_user(email="", password="pw")

    def test_create_user_without_password(self):
        user = CustomUser.objects.create_user(email="a@b.com")
        assert user.has_usable_password() is False

    def test_create_superuser_sets_flags(self):
        user = CustomUser.objects.create_superuser(
            email="root@example.com", password="pw"
        )
        assert user.is_staff is True
        assert user.is_superuser is True

    def test_create_superuser_rejects_is_staff_false(self):
        with pytest.raises(ValueError, match="is_staff=True"):
            CustomUser.objects.create_superuser(
                email="r@e.com", password="pw", is_staff=False
            )

    def test_create_superuser_rejects_is_superuser_false(self):
        with pytest.raises(ValueError, match="is_superuser=True"):
            CustomUser.objects.create_superuser(
                email="r@e.com", password="pw", is_superuser=False
            )
