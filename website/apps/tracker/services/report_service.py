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
    Builds the denormalized snapshot stored in Report.snapshot.

    The snapshot freezes the state of the user's achievements and career events
    at generation time so the report page remains consistent even if the
    underlying data changes later.
    """

    @staticmethod
    def build(report: Report) -> ReportSnapshotDTO:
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

        career_event_dtos = tuple(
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
        )

        return ReportSnapshotDTO(
            summary=ReportSnapshotService._build_summary(achievements),
            timeline=ReportSnapshotService._build_timeline(
                achievements, period_start, period_end
            ),
            career_events=career_event_dtos,
            unassigned=tuple(
                ReportSnapshotService._achievement_dto(a) for a in unassigned
            ),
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
    def generate_pdf(report: Report, snapshot: ReportSnapshotDTO) -> ContentFile:
        completion_rate = round(snapshot.summary.completion_rate * 100)
        html_string = render_to_string(
            "tracker/reports/pdf_report.html",
            {
                "report": report,
                "snapshot": snapshot,
                "completion_rate": completion_rate,
                "generated_at": timezone.now(),
            },
        )
        pdf_bytes = HTML(string=html_string).write_pdf()
        filename = f"report_{report.pk}.pdf"
        return ContentFile(pdf_bytes, name=filename)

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
        durations: list[float] = []

        for ach in achievements:
            by_type[ach.type] += 1
            for tag in ach.tags.all():
                tag_counts[tag.name] += 1

        for ach in completed:
            if ach.completion_date:
                delta = ach.completion_date - ach.created_at.date()
                durations.append(delta.days)

        top_tags = tuple(sorted(tag_counts, key=lambda t: -tag_counts[t])[:10])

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

    @staticmethod
    def _build_timeline(
        achievements: list[Achievement], period_start: date, period_end: date
    ) -> SnapshotTimelineDTO:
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
