from dataclasses import dataclass, field

from django.db import transaction

from apps.tracker.models import Achievement

UPDATE_FIELDS = [
    "name",
    "description",
    "status",
    "type",
    "other_type_name",
    "completion_date",
    "career_event_id",
]


@dataclass(frozen=True)
class AchievementBatchDTO:
    update: list[Achievement] = field(default_factory=list)
    delete: list[int] = field(default_factory=list)


@dataclass(frozen=True)
class AchievementBatchResultDTO:
    updated: list[Achievement]
    deleted: int


class AchievementBatchService:
    @staticmethod
    def _apply_updates(items: list[Achievement]) -> list[Achievement]:
        Achievement.objects.bulk_update(items, UPDATE_FIELDS)
        return items

    @staticmethod
    def _apply_deletes(ids: list[int]) -> int:
        count, _ = Achievement.objects.filter(pk__in=ids).delete()
        return count

    @classmethod
    @transaction.atomic
    def apply(cls, dto: AchievementBatchDTO) -> AchievementBatchResultDTO:
        updated = cls._apply_updates(dto.update) if dto.update else []
        deleted = cls._apply_deletes(dto.delete) if dto.delete else 0
        return AchievementBatchResultDTO(updated=updated, deleted=deleted)
