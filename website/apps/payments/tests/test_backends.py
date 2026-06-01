import pytest
from django.contrib.auth.models import AnonymousUser, Permission

from apps.authentication.factories.user import UserFactory
from apps.payments.backends import PlanPermissionsBackend
from apps.payments.factories import PlanFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def backend():
    return PlanPermissionsBackend()


@pytest.fixture
def perm():
    return Permission.objects.first()


class TestGetAllPermissions:
    def test_anonymous_returns_empty(self, backend):
        assert backend.get_all_permissions(AnonymousUser()) == set()

    def test_inactive_returns_empty(self, backend):
        user = UserFactory(is_active=False)
        assert backend.get_all_permissions(user) == set()

    def test_with_obj_returns_empty(self, backend, perm):
        user = UserFactory()
        plan = PlanFactory(slug="pro")
        plan.permissions.add(perm)
        user.plan = plan
        user.save()
        assert backend.get_all_permissions(user, obj=object()) == set()

    def test_superuser_returns_empty(self, backend, perm):
        user = UserFactory(is_superuser=True)
        plan = PlanFactory(slug="pro")
        plan.permissions.add(perm)
        user.plan = plan
        user.save()
        assert backend.get_all_permissions(user) == set()

    def test_no_plan_returns_empty(self, backend):
        user = UserFactory()
        result = backend.get_all_permissions(user)
        assert result == set()

    def test_plan_permissions_returned(self, backend, perm):
        user = UserFactory()
        plan = PlanFactory(slug="pro")
        plan.permissions.add(perm)
        user.plan = plan
        user.save()
        result = backend.get_all_permissions(user)
        codename = f"{perm.content_type.app_label}.{perm.codename}"
        assert codename in result

    def test_cached_on_user(self, backend, perm, mocker):
        user = UserFactory()
        plan = PlanFactory(slug="pro")
        plan.permissions.add(perm)
        user.plan = plan
        user.save()
        backend.get_all_permissions(user)
        get_plan = mocker.patch("apps.payments.backends.UserPlanService.get_plan")
        backend.get_all_permissions(user)
        get_plan.assert_not_called()
