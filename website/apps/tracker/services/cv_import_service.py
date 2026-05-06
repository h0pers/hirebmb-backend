from collections import defaultdict

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Max
from django.utils.dateparse import parse_date
from django.utils.text import slugify
from taggit.models import Tag, TaggedItem

from apps.tracker.models import Achievement, CareerEvent
from apps.tracker.services.cv_parser_service import AchievementDTO, CVParseResultDTO

_AchievementPair = tuple[AchievementDTO, CareerEvent | None]
_BATCH_SIZE = 500


class CVImportService:
    @staticmethod
    def _parse_date(value: str | None):
        """Parse ISO date string (YYYY-MM-DD or YYYY-MM). Returns None for blank input."""
        if not value:
            return None
        if len(value) == 7:
            value = f"{value}-01"
        return parse_date(value)

    @staticmethod
    def _apply_invariants(achievement: Achievement) -> None:
        """Enforce model invariants that bulk_create bypasses (clean() is not called)."""
        if achievement.status != Achievement.Status.COMPLETED:
            achievement.completion_date = None

    @classmethod
    def _bulk_create_career_events(
        cls, user, result: CVParseResultDTO
    ) -> list[CareerEvent]:
        return CareerEvent.objects.bulk_create(
            [
                CareerEvent(
                    user=user,
                    title=dto.title,
                    organization=dto.organization,
                    type=dto.type,
                    start_date=cls._parse_date(dto.start_date),
                    end_date=cls._parse_date(dto.end_date),
                )
                for dto in result.career_events
            ],
            batch_size=_BATCH_SIZE,
        )

    @staticmethod
    def _collect_pairs(
        career_events: list[CareerEvent], result: CVParseResultDTO
    ) -> list[_AchievementPair]:
        return [
            (ach_dto, career_event)
            for career_event, event_dto in zip(
                career_events, result.career_events, strict=True
            )
            for ach_dto in event_dto.achievements
        ] + [(ach_dto, None) for ach_dto in result.unassigned_achievements]

    @staticmethod
    def _compute_next_orders(
        user, pairs: list[_AchievementPair]
    ) -> dict[int | None, int]:
        """Return a mapping of career_event_id (or None) → next available order value."""
        # OrderedModel tracks order within order_with_respect_to = ("user", "career_event")
        career_event_ids = {ce.pk for _, ce in pairs if ce is not None}
        next_order: dict[int | None, int] = defaultdict(int)

        if career_event_ids:
            for row in (
                Achievement.objects.filter(
                    user=user, career_event_id__in=career_event_ids
                )
                .values("career_event_id")
                .annotate(max_order=Max("order"))
            ):
                next_order[row["career_event_id"]] = row["max_order"] + 1

        unassigned_max = Achievement.objects.filter(
            user=user, career_event__isnull=True
        ).aggregate(max_order=Max("order"))["max_order"]
        if unassigned_max is not None:
            next_order[None] = unassigned_max + 1

        return next_order

    @classmethod
    def _build_achievement_instances(
        cls,
        user,
        pairs: list[_AchievementPair],
        next_order: dict[int | None, int],
    ) -> tuple[list[Achievement], list[list[str]]]:
        # Use a local copy so the caller's mapping is not mutated
        order_counter: dict[int | None, int] = defaultdict(int, next_order)

        achievements: list[Achievement] = []
        tags_per_idx: list[list[str]] = []

        for ach_dto, career_event in pairs:
            group_key = career_event.pk if career_event else None
            achievement = Achievement(
                user=user,
                career_event=career_event,
                name=ach_dto.name,
                description=ach_dto.description,
                type=ach_dto.type,
                status=ach_dto.status,
                completion_date=cls._parse_date(ach_dto.completion_date),
                order=order_counter[group_key],
            )
            cls._apply_invariants(achievement)
            achievements.append(achievement)
            order_counter[group_key] += 1
            tags_per_idx.append(ach_dto.tags)

        return achievements, tags_per_idx

    @staticmethod
    def _bulk_insert_tags(
        created: list[Achievement], tags_per_idx: list[list[str]]
    ) -> None:
        """Bulk-insert tags via taggit internals to avoid N per-instance tag.set() calls."""
        all_tag_names = {name for tags in tags_per_idx for name in tags}
        if not all_tag_names:
            return

        # Compute slugs once; skip names that produce an empty slug (e.g. pure non-ASCII)
        slug_map = {name: slug for name in all_tag_names if (slug := slugify(name))}
        if not slug_map:
            return

        Tag.objects.bulk_create(
            [Tag(name=name, slug=slug) for name, slug in slug_map.items()],
            ignore_conflicts=True,
            batch_size=_BATCH_SIZE,
        )
        tag_objects = {
            t.slug: t for t in Tag.objects.filter(slug__in=slug_map.values())
        }

        ct = ContentType.objects.get_for_model(Achievement)
        tagged_items = [
            TaggedItem(
                content_type=ct,
                object_id=achievement.pk,
                tag=tag_objects[slug_map[tag_name]],
            )
            for achievement, tags in zip(created, tags_per_idx, strict=True)
            for tag_name in tags
            if tag_name in slug_map and slug_map[tag_name] in tag_objects
        ]
        if tagged_items:
            TaggedItem.objects.bulk_create(
                tagged_items, ignore_conflicts=True, batch_size=_BATCH_SIZE
            )

    @classmethod
    @transaction.atomic
    def import_cv(cls, user, result: CVParseResultDTO) -> int:
        """Bulk-import parsed CV data. Returns total number of achievements created."""
        career_events = cls._bulk_create_career_events(user, result)
        pairs = cls._collect_pairs(career_events, result)

        if not pairs:
            return 0

        next_order = cls._compute_next_orders(user, pairs)
        achievements, tags_per_idx = cls._build_achievement_instances(
            user, pairs, next_order
        )
        created = Achievement.objects.bulk_create(achievements, batch_size=_BATCH_SIZE)
        cls._bulk_insert_tags(created, tags_per_idx)

        return len(created)
