from django.contrib.auth.models import AbstractUser

from apps.payments.api.permissions import Feature
from apps.payments.services.user_plan_service import UserPlanService


class UserSubscriptionFeaturesService:
    @staticmethod
    def get_features(user: AbstractUser) -> dict[str, bool]:
        plan = UserPlanService.get_plan(user)
        if plan is None:
            return {feature.name.lower(): False for feature in Feature}
        granted = set(plan.permissions.values_list("codename", flat=True))
        return {
            feature.name.lower(): feature.value.split(".", maxsplit=1)[1] in granted
            for feature in Feature
        }
