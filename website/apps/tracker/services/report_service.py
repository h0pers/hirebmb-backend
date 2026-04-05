import dataclasses
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import mean

from django.db.models import Q

from apps.tracker.models import Achievement, CareerEvent, Report


@dataclass(frozen=True)
class AchievementSnapshotDTO:
    id: int
    name: str
    description: str
    type: str
    type_label: str
    status: str
    status_label: str
    completion_date: date | None
    tags: tuple[str, ...]


@dataclass(frozen=True)
class CareerEventSnapshotDTO:
    id: int
    title: str
    organization: str
    type: str
    type_label: str
    start_date: date
    end_date: date | None
    is_current: bool
    achievements: tuple[AchievementSnapshotDTO, ...]


class ReportSnapshotService:
    """
    Builds the denormalized snapshot dict stored in Report.snapshot.

    The snapshot freezes the state of the user's achievements and career events
    at generation time so the report page remains consistent even if the
    underlying data changes later.

    Call ReportSnapshotService.build(report) and store the result in
    report.snapshot before marking the report as ready.
    """

    @staticmethod
    def build(report: Report) -> dict:
        """
        Query achievements and career events for the report period, then
        assemble the full snapshot structure:

        - summary: aggregate stats for the period
        - timeline: monthly created/completed counts
        - career_events: events active during the period with their achievements
        - unassigned: achievements not linked to any career event
        """
        period_start = report.period_start
        period_end = report.period_end

        # Include achievements created OR completed within the period so that
        # in-progress and draft items logged during the period are captured too.
        achievements = list(
            Achievement.objects.filter(user=report.user)
            .filter(
                Q(created_at__date__gte=period_start, created_at__date__lte=period_end)
                | Q(completion_date__gte=period_start, completion_date__lte=period_end)
            )
            .select_related("career_event")
            .prefetch_related("tags")
        )

        # Career events that overlapped with the report period, even if they
        # have no achievements, so the report reflects the full career context.
        career_events = list(
            CareerEvent.objects.filter(
                user=report.user,
                start_date__lte=period_end,
            ).filter(Q(end_date__isnull=True) | Q(end_date__gte=period_start))
        )

        achievements_by_event: dict[int, list[Achievement]] = defaultdict(list)
        unassigned: list[Achievement] = []

        for ach in achievements:
            if ach.career_event_id is not None:
                achievements_by_event[ach.career_event_id].append(ach)
            else:
                unassigned.append(ach)

        career_event_dtos = [
            CareerEventSnapshotDTO(
                id=event.pk,
                title=event.title,
                organization=event.organization,
                type=event.type,
                type_label=event.get_type_display(),
                start_date=event.start_date,
                end_date=event.end_date,
                is_current=event.is_current,
                achievements=tuple(
                    ReportSnapshotService._achievement_dto(a)
                    for a in achievements_by_event.get(event.pk, [])
                ),
            )
            for event in career_events
        ]

        return {
            "summary": ReportSnapshotService._build_summary(achievements),
            "timeline": ReportSnapshotService._build_timeline(
                achievements, period_start, period_end
            ),
            "career_events": [
                ReportSnapshotService._career_event_dto_to_dict(e)
                for e in career_event_dtos
            ],
            "unassigned": [
                ReportSnapshotService._achievement_dto_to_dict(
                    ReportSnapshotService._achievement_dto(a)
                )
                for a in unassigned
            ],
        }

    @staticmethod
    def _achievement_dto(ach: Achievement) -> AchievementSnapshotDTO:
        return AchievementSnapshotDTO(
            id=ach.pk,
            name=ach.name,
            description=ach.description,
            type=ach.type,
            type_label=ach.get_type_display(),
            status=ach.status,
            status_label=ach.get_status_display(),
            completion_date=ach.completion_date,
            tags=tuple(sorted(tag.name for tag in ach.tags.all())),
        )

    @staticmethod
    def _achievement_dto_to_dict(dto: AchievementSnapshotDTO) -> dict:
        d = dataclasses.asdict(dto)
        d["tags"] = list(d["tags"])
        return d

    @staticmethod
    def _career_event_dto_to_dict(dto: CareerEventSnapshotDTO) -> dict:
        d = dataclasses.asdict(dto)
        d["achievements"] = [{**a, "tags": list(a["tags"])} for a in d["achievements"]]
        return d

    @staticmethod
    def mark_ready(report: Report, snapshot: dict) -> None:
        report.snapshot = snapshot
        report.status = Report.Status.READY
        report.save(update_fields=["snapshot", "status", "updated_at"])

    @staticmethod
    def mark_failed(report: Report) -> None:
        report.status = Report.Status.FAILED
        report.save(update_fields=["status", "updated_at"])

    @staticmethod
    def _build_summary(achievements: list[Achievement]) -> dict:
        """Compute aggregate stats over the given achievement list."""
        total = len(achievements)
        completed = [
            a for a in achievements if a.status == Achievement.Status.COMPLETED
        ]
        in_progress = sum(
            1 for a in achievements if a.status == Achievement.Status.IN_PROGRESS
        )
        draft = sum(1 for a in achievements if a.status == Achievement.Status.DRAFT)

        by_type: dict[str, int] = defaultdict(int)
        tag_counts: dict[str, int] = defaultdict(int)
        durations: list[float] = []

        for ach in achievements:
            by_type[ach.type] += 1
            for tag in ach.tags.all():
                tag_counts[tag.name] += 1

        for ach in completed:
            if ach.completion_date:
                delta = ach.completion_date - ach.created_at.date()
                durations.append(delta.days)

        top_tags = sorted(tag_counts, key=lambda t: -tag_counts[t])[:10]

        return {
            "total": total,
            "completed": len(completed),
            "in_progress": in_progress,
            "draft": draft,
            "completion_rate": len(completed) / total if total > 0 else 0.0,
            "avg_completion_time_days": mean(durations) if durations else None,
            "by_type": dict(by_type),
            "top_tags": top_tags,
        }

    @staticmethod
    def _build_timeline(
        achievements: list[Achievement], period_start: date, period_end: date
    ) -> dict:
        """
        Build a monthly timeline of created and completed achievements within
        the period. Every month between period_start and period_end is included
        even if it has zero activity, so the frontend chart has a continuous axis.
        """
        created_per_month: dict[date, int] = defaultdict(int)
        completed_per_month: dict[date, int] = defaultdict(int)

        for ach in achievements:
            created_date = ach.created_at.date()
            if period_start <= created_date <= period_end:
                created_per_month[created_date.replace(day=1)] += 1

            if ach.status == Achievement.Status.COMPLETED and ach.completion_date:
                if period_start <= ach.completion_date <= period_end:
                    completed_per_month[ach.completion_date.replace(day=1)] += 1

        # Generate every month key in the range so gaps appear as zeros.
        month_keys: list[date] = []
        cur = period_start.replace(day=1)
        end = period_end.replace(day=1)
        while cur <= end:
            month_keys.append(cur)
            cur = cur.replace(
                month=cur.month % 12 + 1, year=cur.year + (cur.month // 12)
            )

        items = []
        created_cum = 0
        completed_cum = 0
        for key in month_keys:
            created = created_per_month.get(key, 0)
            completed = completed_per_month.get(key, 0)
            created_cum += created
            completed_cum += completed
            items.append(
                {
                    "period": f"{key.year}-{key.month:02d}",
                    "created": created,
                    "completed": completed,
                    "created_cumulative": created_cum,
                    "completed_cumulative": completed_cum,
                    "completion_rate": completed / created if created > 0 else 0.0,
                }
            )

        return {"grouping": "month", "items": items}
