import dataclasses
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import mean

from django.core.files.base import ContentFile
from django.db.models import Q
from django.template.loader import render_to_string
from django.utils import timezone
from weasyprint import HTML

from apps.tracker.models import Achievement, CareerEvent, Report

TOP_TAGS_LIMIT = 10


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
    start_date: date | None
    end_date: date | None
    is_current: bool
    achievements: tuple[AchievementSnapshotDTO, ...]


@dataclass(frozen=True)
class SnapshotSummaryDTO:
    total: int
    completed: int
    in_progress: int
    draft: int
    completion_rate: float
    avg_completion_time_days: float | None
    by_type: dict[str, int]
    top_tags: tuple[str, ...]


@dataclass(frozen=True)
class TimelineItemDTO:
    period: str
    created: int
    completed: int
    created_cumulative: int
    completed_cumulative: int
    completion_rate: float


@dataclass(frozen=True)
class SnapshotTimelineDTO:
    grouping: str
    items: tuple[TimelineItemDTO, ...]


@dataclass(frozen=True)
class ReportSnapshotDTO:
    summary: SnapshotSummaryDTO
    timeline: SnapshotTimelineDTO
    career_events: tuple[CareerEventSnapshotDTO, ...]
    unassigned: tuple[AchievementSnapshotDTO, ...]


class ReportSnapshotService:
    """
    Builds the denormalized snapshot stored in Report.snapshot field

    Freezes the user's achievements and career events at generation time so
    the report page stays consistent even if the underlying data changes.
    """

    @classmethod
    def build(cls, report: Report) -> ReportSnapshotDTO:
        period_start = report.period_start
        period_end = report.period_end

        career_events = cls._fetch_career_events(
            report.user_id, period_start, period_end
        )
        achievements = cls._fetch_achievements(
            report.user_id,
            period_start,
            period_end,
            event_ids=[e.pk for e in career_events],
        )

        grouped, unassigned = cls._group_by_career_event(achievements)

        return ReportSnapshotDTO(
            summary=cls._build_summary(achievements),
            timeline=cls._build_timeline(achievements, period_start, period_end),
            career_events=tuple(
                cls._career_event_dto(event, grouped.get(event.pk, []))
                for event in career_events
            ),
            unassigned=tuple(cls._achievement_dto(a) for a in unassigned),
        )

    @staticmethod
    def _fetch_career_events(
        user_id: int, period_start: date, period_end: date
    ) -> list[CareerEvent]:
        return list(
            CareerEvent.objects.filter(user_id=user_id).overlapping(
                period_start, period_end
            )
        )

    @staticmethod
    def _fetch_achievements(
        user_id: int,
        period_start: date,
        period_end: date,
        event_ids: list[int],
    ) -> list[Achievement]:
        """
        Achievements created OR completed within the period, plus any attached
        to a career event overlapping the period. The career-event branch keeps
        the event's full body of work in the report even when individual items
        fall outside the period window.
        """
        date_filter = Q(
            created_at__date__gte=period_start, created_at__date__lte=period_end
        ) | Q(completion_date__gte=period_start, completion_date__lte=period_end)
        if event_ids:
            date_filter |= Q(career_event_id__in=event_ids)

        return list(
            Achievement.objects.filter(user_id=user_id)
            .filter(date_filter)
            .select_related("career_event")
            .prefetch_related("tags")
        )

    @staticmethod
    def _group_by_career_event(
        achievements: list[Achievement],
    ) -> tuple[dict[int, list[Achievement]], list[Achievement]]:
        grouped: dict[int, list[Achievement]] = defaultdict(list)
        unassigned: list[Achievement] = []
        for ach in achievements:
            if ach.career_event_id is None:
                unassigned.append(ach)
            else:
                grouped[ach.career_event_id].append(ach)
        return grouped, unassigned

    @classmethod
    def _career_event_dto(
        cls, event: CareerEvent, achievements: list[Achievement]
    ) -> CareerEventSnapshotDTO:
        return CareerEventSnapshotDTO(
            id=event.pk,
            title=event.title,
            organization=event.organization,
            type=event.type,
            type_label=event.get_type_display(),
            start_date=event.start_date,
            end_date=event.end_date,
            is_current=event.is_current,
            achievements=tuple(cls._achievement_dto(a) for a in achievements),
        )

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
    def _build_summary(achievements: list[Achievement]) -> SnapshotSummaryDTO:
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
        for ach in achievements:
            by_type[ach.type] += 1
            for tag in ach.tags.all():
                tag_counts[tag.name] += 1

        durations = [
            (a.completion_date - a.created_at.date()).days
            for a in completed
            if a.completion_date
        ]

        top_tags = tuple(
            sorted(tag_counts, key=lambda t: -tag_counts[t])[:TOP_TAGS_LIMIT]
        )

        return SnapshotSummaryDTO(
            total=total,
            completed=len(completed),
            in_progress=in_progress,
            draft=draft,
            completion_rate=len(completed) / total if total > 0 else 0.0,
            avg_completion_time_days=mean(durations) if durations else None,
            by_type=dict(by_type),
            top_tags=top_tags,
        )

    @classmethod
    def _build_timeline(
        cls,
        achievements: list[Achievement],
        period_start: date,
        period_end: date,
    ) -> SnapshotTimelineDTO:
        """
        Monthly created/completed counts. Every month in the period is emitted
        even with zero activity so the frontend chart has a continuous axis.
        """
        created_per_month: dict[date, int] = defaultdict(int)
        completed_per_month: dict[date, int] = defaultdict(int)

        for ach in achievements:
            created = ach.created_at.date()
            if period_start <= created <= period_end:
                created_per_month[created.replace(day=1)] += 1
            if (
                ach.status == Achievement.Status.COMPLETED
                and ach.completion_date
                and period_start <= ach.completion_date <= period_end
            ):
                completed_per_month[ach.completion_date.replace(day=1)] += 1

        items: list[TimelineItemDTO] = []
        created_cum = 0
        completed_cum = 0
        for key in cls._month_keys(period_start, period_end):
            created = created_per_month.get(key, 0)
            completed = completed_per_month.get(key, 0)
            created_cum += created
            completed_cum += completed
            items.append(
                TimelineItemDTO(
                    period=f"{key.year}-{key.month:02d}",
                    created=created,
                    completed=completed,
                    created_cumulative=created_cum,
                    completed_cumulative=completed_cum,
                    completion_rate=completed / created if created > 0 else 0.0,
                )
            )

        return SnapshotTimelineDTO(grouping="month", items=tuple(items))

    @staticmethod
    def _month_keys(period_start: date, period_end: date) -> list[date]:
        keys: list[date] = []
        cur = period_start.replace(day=1)
        end = period_end.replace(day=1)
        while cur <= end:
            keys.append(cur)
            cur = cur.replace(
                month=cur.month % 12 + 1, year=cur.year + (cur.month // 12)
            )
        return keys

    @staticmethod
    def generate_pdf(report: Report, snapshot: ReportSnapshotDTO) -> ContentFile:
        html_string = render_to_string(
            "tracker/reports/pdf_report.html",
            {
                "report": report,
                "snapshot": snapshot,
                "completion_rate": round(snapshot.summary.completion_rate * 100),
                "generated_at": timezone.now(),
            },
        )
        pdf_bytes = HTML(string=html_string).write_pdf()
        return ContentFile(pdf_bytes, name=f"report_{report.pk}.pdf")

    @staticmethod
    def mark_generating(report: Report) -> None:
        report.status = Report.Status.GENERATING
        report.snapshot = None
        report.save(update_fields=["status", "snapshot", "updated_at"])

    @staticmethod
    def mark_ready(
        report: Report, snapshot: ReportSnapshotDTO, pdf_file: ContentFile
    ) -> None:
        report.snapshot = dataclasses.asdict(snapshot)
        report.status = Report.Status.READY
        report.pdf_file = pdf_file
        report.save(update_fields=["snapshot", "status", "pdf_file", "updated_at"])

    @staticmethod
    def mark_failed(report: Report) -> None:
        report.status = Report.Status.FAILED
        report.save(update_fields=["status", "updated_at"])
