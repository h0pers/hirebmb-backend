from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.tracker.models import Achievement

User = get_user_model()


@dataclass(frozen=True)
class AchievementReorderDTO:
    achievements: list[Achievement]
    user: User


class AchievementReorderService:
    @staticmethod
    def reorder(dto: AchievementReorderDTO) -> None:
        """
        Bulk-reorder achievements based on the order of the provided list.

        Raises ValueError if any achievement does not belong to the user.
        """
        if (
            Achievement.objects.filter(pk__in=[a.pk for a in dto.achievements])
            .filter(~Q(user=dto.user))
            .exists()
        ):
            raise ValueError("Some achievements do not belong to the user.")

        for order, achievement in enumerate(dto.achievements):
            achievement.order = order

        Achievement.objects.bulk_update(dto.achievements, ["order"])
