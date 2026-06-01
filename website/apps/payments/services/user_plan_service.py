from django.contrib.auth.models import AbstractUser

from apps.payments.models import Plan
from apps.payments.services.plan_service import PlanService


class UserPlanService:
    @classmethod
    def get_plan(cls, user: AbstractUser) -> Plan | None:
        if user.plan_id:
            return user.plan
        return PlanService.get_default_free_plan()
