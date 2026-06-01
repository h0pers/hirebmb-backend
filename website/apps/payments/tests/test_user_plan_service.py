import pytest

from apps.authentication.factories.user import UserFactory
from apps.payments.factories import PlanFactory
from apps.payments.services import UserPlanService

pytestmark = pytest.mark.django_db


class TestGetPlan:
    def test_returns_user_plan_when_set(self):
        plan = PlanFactory(slug="pro")
        user = UserFactory(plan=plan)
        assert UserPlanService.get_plan(user) == plan

    def test_falls_back_to_default_free(self):
        free = PlanFactory(slug="free", is_default_free=True)
        user = UserFactory(plan=None)
        assert UserPlanService.get_plan(user) == free
