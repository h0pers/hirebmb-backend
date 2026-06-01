from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.models import AbstractUser

from apps.payments.services import UserPlanService


class PlanPermissionsBackend(BaseBackend):
    """Auth backend that contributes perms from user.plan.permissions into has_perm."""

    # Per-request cache on the user instance. Django rebuilds the user fresh
    # on each request, so this attribute's lifetime matches the request.
    CACHE_ATTR = "_plan_perm_cache"

    def get_all_permissions(self, user_obj: AbstractUser, obj=None) -> set[str]:
        if not user_obj.is_active or user_obj.is_anonymous or obj is not None:
            return set()
        if user_obj.is_superuser:
            # Superusers already receives every perm from ModelBackend. Skip the DB hit.
            return set()
        cached = getattr(user_obj, self.CACHE_ATTR, None)
        if cached is not None:
            return cached
        plan = UserPlanService.get_plan(user_obj)
        if plan is None:
            perms: set[str] = set()
        else:
            perms = {
                f"{p.content_type.app_label}.{p.codename}"
                for p in plan.permissions.select_related("content_type").all()
            }
        setattr(user_obj, self.CACHE_ATTR, perms)
        return perms
