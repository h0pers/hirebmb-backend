from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean, median

from django.db.models import Count, QuerySet
from django.utils import timezone

from apps.tracker.models import Achievement


@dataclass(frozen=True)
class PeriodSummary:
    start_date: date
    end_date: date
    created: int
    completed: int
    completion_rate: float
    avg_completion_time_days: float | None


class TrackerAnalyticService:
    @staticmethod
    def get_overview_analytics(user) -> dict:
        today = timezone.localdate()

        qs = Achievement.objects.filter(user=user)

        total = qs.count()
        draft = qs.filter(status=Achievement.Status.DRAFT).count()
        in_progress = qs.filter(status=Achievement.Status.IN_PROGRESS).count()
        completed_qs = qs.filter(status=Achievement.Status.COMPLETED)

        completed = completed_qs.count()
        completion_rate = float(completed) / total if total > 0 else 0.0

        durations: list[int] = []
        for created_at, completion_date in completed_qs.values_list(
            "created_at", "completion_date"
        ):
            if completion_date:
                durations.append((completion_date - created_at.date()).days)

        avg_completion_time_days = mean(durations) if durations else None
        median_completion_time_days = median(durations) if durations else None

        first_achievement = (
            completed_qs.order_by("completion_date")
            .values_list("completion_date", flat=True)
            .first()
        )
        last_achievement = (
            completed_qs.order_by("-completion_date")
            .values_list("completion_date", flat=True)
            .first()
        )

        completion_dates = sorted(
            {d for d in completed_qs.values_list("completion_date", flat=True) if d}
        )

        current_streak = TrackerAnalyticService._calculate_current_streak(
            completion_dates, today=today
        )
        max_streak = TrackerAnalyticService._calculate_max_streak(completion_dates)

        active_days = set()
        for created_at, completion_date in qs.values_list(
            "created_at", "completion_date"
        ):
            created_date = created_at.date()
            active_days.add(created_date)
            if completion_date:
                active_days.add(completion_date)
        active_days_count = len(active_days)

        completed_last_7_days = completed_qs.filter(
            completion_date__gte=today - timedelta(days=6)
        ).count()
        completed_last_30_days = completed_qs.filter(
            completion_date__gte=today - timedelta(days=29)
        ).count()

        velocity_7d = completed_last_7_days / 7.0
        velocity_30d = completed_last_30_days / 30.0

        return {
            "total": total,
            "draft": draft,
            "in_progress": in_progress,
            "completed": completed,
            "completion_rate": completion_rate,
            "avg_completion_time_days": avg_completion_time_days,
            "median_completion_time_days": median_completion_time_days,
            "first_achievement_date": first_achievement,
            "last_achievement_date": last_achievement,
            "streak_days": current_streak,
            "max_streak_days": max_streak,
            "completed_last_7_days": completed_last_7_days,
            "completed_last_30_days": completed_last_30_days,
            "velocity_7d": velocity_7d,
            "velocity_30d": velocity_30d,
            "active_days_count": active_days_count,
        }

    @staticmethod
    def _calculate_current_streak(dates: list[date], today: date) -> int:
        if not dates:
            return 0
        dates_set = set(dates)

        streak = 0
        day = today
        while day in dates_set:
            streak += 1
            day = day - timedelta(days=1)
        return streak

    @staticmethod
    def _calculate_max_streak(dates: list[date]) -> int:
        if not dates:
            return 0
        dates_set = set(dates)
        max_streak = 0

        for d in dates_set:
            if d - timedelta(days=1) not in dates_set:
                streak = 1
                cur = d + timedelta(days=1)
                while cur in dates_set:
                    streak += 1
                    cur += timedelta(days=1)
                max_streak = max(max_streak, streak)
        return max_streak

    @staticmethod
    def get_skill_tags_analytics(*, user) -> list[dict]:
        today = timezone.localdate()
        days7_ago = today - timedelta(days=7)
        days14_ago = today - timedelta(days=14)
        days30_ago = today - timedelta(days=30)
        days60_ago = today - timedelta(days=60)

        achievements = (
            Achievement.objects.filter(user=user)
            .select_related("user")
            .prefetch_related("tags")
        )

        stats = defaultdict(
            lambda: {
                "tag": None,
                "name": None,
                "total": 0,
                "completed": 0,
                "in_progress": 0,
                "draft": 0,
                "last_completed": None,
                "durations": [],
                "recent_activity_date": None,
                "completed_curr_7": 0,
                "completed_prev_7": 0,
                "completed_curr_30": 0,
                "completed_prev_30": 0,
            }
        )

        for ach in achievements:
            created_date = ach.created_at.date()
            completion_date = ach.completion_date

            for tag in ach.tags.all():
                s = stats[tag.id]
                if s["tag"] is None:
                    s["tag"] = tag
                    s["name"] = tag.name

                s["total"] += 1
                if ach.status == Achievement.Status.COMPLETED:
                    s["completed"] += 1
                elif ach.status == Achievement.Status.IN_PROGRESS:
                    s["in_progress"] += 1
                elif ach.status == Achievement.Status.DRAFT:
                    s["draft"] += 1

                # last_completed
                if completion_date:
                    if (
                        s["last_completed"] is None
                        or completion_date > s["last_completed"]
                    ):
                        s["last_completed"] = completion_date
                    # duration
                    delta = completion_date - created_date
                    s["durations"].append(delta.days)

                    if completion_date >= days7_ago:
                        s["completed_curr_7"] += 1
                    elif days14_ago <= completion_date < days7_ago:
                        s["completed_prev_7"] += 1

                    if completion_date >= days30_ago:
                        s["completed_curr_30"] += 1
                    elif days60_ago <= completion_date < days30_ago:
                        s["completed_prev_30"] += 1

                # recent_activity_date
                activity_date = completion_date or created_date
                if (
                    s["recent_activity_date"] is None
                    or activity_date > s["recent_activity_date"]
                ):
                    s["recent_activity_date"] = activity_date

        result = []
        for s in stats.values():
            total = s["total"]
            completed = s["completed"]
            completion_rate = float(completed) / total if total > 0 else 0.0
            avg_completion_time_days = mean(s["durations"]) if s["durations"] else None

            trend_7d = TrackerAnalyticService._calculate_trend_percent(
                s["completed_prev_7"], s["completed_curr_7"]
            )
            trend_30d = TrackerAnalyticService._calculate_trend_percent(
                s["completed_prev_30"], s["completed_curr_30"]
            )

            result.append(
                {
                    "name": s["name"],
                    "total": total,
                    "completed": completed,
                    "in_progress": s["in_progress"],
                    "draft": s["draft"],
                    "last_completed": s["last_completed"],
                    "completion_rate": completion_rate,
                    "avg_completion_time_days": avg_completion_time_days,
                    "recent_activity_date": s["recent_activity_date"],
                    "trend_7d": trend_7d,
                    "trend_30d": trend_30d,
                }
            )

        result.sort(key=lambda x: (-x["completed"], x["name"]))
        return result

    @staticmethod
    def _calculate_trend_percent(prev: int, curr: int) -> float:
        if prev == 0:
            return 100.0 if curr > 0 else 0.0
        return (curr - prev) / prev * 100.0

    @staticmethod
    def get_timeline_analytics(*, user, params) -> dict:
        grouping = params.get("grouping", "month")
        if grouping not in {"day", "week", "month"}:
            grouping = "month"

        def parse_date_param(name: str) -> date | None:
            value = params.get(name)
            if not value:
                return None
            try:
                return date.fromisoformat(value)
            except ValueError:
                return None

        start_date = parse_date_param("start_date")
        end_date = parse_date_param("end_date")

        qs = Achievement.objects.filter(user=user)

        if start_date is None or end_date is None:
            min_created = (
                qs.order_by("created_at").values_list("created_at", flat=True).first()
            )
            max_created = (
                qs.order_by("-created_at").values_list("created_at", flat=True).first()
            )
            min_completed = (
                qs.order_by("completion_date")
                .values_list("completion_date", flat=True)
                .first()
            )
            max_completed = (
                qs.order_by("-completion_date")
                .values_list("completion_date", flat=True)
                .first()
            )

            candidates = [d.date() for d in [min_created, max_created] if d is not None]
            if min_completed:
                candidates.append(min_completed)
            if max_completed:
                candidates.append(max_completed)

            if candidates:
                min_all = min(candidates)
                max_all = max(candidates)
            else:
                return {
                    "grouping": grouping,
                    "items": [],
                }

            start_date = start_date or min_all
            end_date = end_date or max_all

        if end_date < start_date:
            start_date, end_date = end_date, start_date

        created_per_period: dict[date, int] = defaultdict(int)
        completed_per_period: dict[date, int] = defaultdict(int)

        def norm_to_period(d: date) -> date:
            if grouping == "day":
                return d
            if grouping == "week":
                # понедельник текущей недели
                return d - timedelta(days=d.weekday())
            if grouping == "month":
                return d.replace(day=1)
            return d

        for created_at, completion_date, status in qs.values_list(
            "created_at", "completion_date", "status"
        ):
            created_date = created_at.date()
            if start_date <= created_date <= end_date:
                p = norm_to_period(created_date)
                created_per_period[p] += 1

            if status == Achievement.Status.COMPLETED and completion_date:
                if start_date <= completion_date <= end_date:
                    p = norm_to_period(completion_date)
                    completed_per_period[p] += 1

        period_keys = []
        cur = start_date
        seen = set()
        while cur <= end_date:
            p = norm_to_period(cur)
            if p not in seen:
                seen.add(p)
                period_keys.append(p)
            cur += timedelta(days=1)

        period_keys.sort()

        items = []
        created_cum = 0
        completed_cum = 0

        for p in period_keys:
            created = created_per_period.get(p, 0)
            completed = completed_per_period.get(p, 0)
            created_cum += created
            completed_cum += completed
            completion_rate = float(completed) / created if created > 0 else 0.0

            period_label = TrackerAnalyticService._period_label(p, grouping)

            items.append(
                {
                    "period": period_label,
                    "created": created,
                    "completed": completed,
                    "created_cumulative": created_cum,
                    "completed_cumulative": completed_cum,
                    "completion_rate": completion_rate,
                }
            )

        return {
            "grouping": grouping,
            "items": items,
        }

    @staticmethod
    def _period_label(p: date, grouping: str) -> str:
        if grouping == "day":
            return p.isoformat()
        if grouping == "week":
            iso_year, iso_week, _ = p.isocalendar()
            return f"{iso_year}-W{iso_week:02d}"
        if grouping == "month":
            return f"{p.year}-{p.month:02d}"
        return p.isoformat()

    @staticmethod
    def get_portfolio_overview_analytics(user) -> dict:
        from django.db.models import Count

        completed_qs = (
            Achievement.objects.filter(
                user=user,
                status=Achievement.Status.COMPLETED,
            )
            .annotate(
                proofs_count=Count("proofs", distinct=True),
                links_count=Count("links", distinct=True),
            )
            .select_related("user")
        )

        total_completed = completed_qs.count()

        with_docs_only = completed_qs.filter(
            proofs_count__gt=0,
            links_count=0,
        ).count()

        with_links_only = completed_qs.filter(
            proofs_count=0,
            links_count__gt=0,
        ).count()

        with_both = completed_qs.filter(
            proofs_count__gt=0,
            links_count__gt=0,
        ).count()

        without_any = completed_qs.filter(
            proofs_count=0,
            links_count=0,
        ).count()

        with_any_proof = with_docs_only + with_links_only + with_both

        # считаем portfolio_ready как "есть и документы, и ссылки"
        portfolio_ready_count = with_both
        portfolio_ready_share = (
            float(portfolio_ready_count) / total_completed
            if total_completed > 0
            else 0.0
        )

        proof_coverage_rate = (
            float(with_any_proof) / total_completed if total_completed > 0 else 0.0
        )
        ready_from_proof_rate = (
            float(portfolio_ready_count) / with_any_proof if with_any_proof > 0 else 0.0
        )

        funnel = {
            "completed_total": total_completed,
            "with_any_proof": with_any_proof,
            "portfolio_ready": portfolio_ready_count,
            "proof_coverage_rate": proof_coverage_rate,
            "ready_from_proof_rate": ready_from_proof_rate,
        }

        by_type_items = []

        for type_value, type_label in Achievement.Type.choices:
            type_qs = completed_qs.filter(type=type_value)
            type_completed = type_qs.count()
            type_portfolio_ready = type_qs.filter(
                proofs_count__gt=0, links_count__gt=0
            ).count()

            completed_share = (
                float(type_completed) / total_completed if total_completed > 0 else 0.0
            )
            portfolio_ready_share_by_type = (
                float(type_portfolio_ready) / type_completed
                if type_completed > 0
                else 0.0
            )

            by_type_items.append(
                {
                    "type": type_value,
                    "label": type_label,
                    "completed": type_completed,
                    "portfolio_ready": type_portfolio_ready,
                    "completed_share": completed_share,
                    "portfolio_ready_share": portfolio_ready_share_by_type,
                }
            )

        return {
            "total_completed": total_completed,
            "portfolio_ready_count": portfolio_ready_count,
            "portfolio_ready_share": portfolio_ready_share,
            "proofs": {
                "with_documents_only": with_docs_only,
                "with_links_only": with_links_only,
                "with_both": with_both,
                "without_any": without_any,
            },
            "funnel": funnel,
            "by_type": by_type_items,
        }

    @staticmethod
    def get_period_comparison_analytics(user, params) -> dict:
        days_str = params.get("days")
        try:
            days = int(days_str) if days_str else 30
        except ValueError:
            days = 30

        today = timezone.localdate()
        current_end = today
        current_start = today - timedelta(days=days - 1)

        previous_end = current_start - timedelta(days=1)
        previous_start = previous_end - timedelta(days=days - 1)

        current_summary = TrackerAnalyticService._build_period_summary(
            user=user,
            start_date=current_start,
            end_date=current_end,
        )
        previous_summary = TrackerAnalyticService._build_period_summary(
            user=user,
            start_date=previous_start,
            end_date=previous_end,
        )

        completed_diff = current_summary.completed - previous_summary.completed
        if previous_summary.completed == 0:
            completed_diff_percent = 100.0 if current_summary.completed > 0 else 0.0
        else:
            completed_diff_percent = (
                (current_summary.completed - previous_summary.completed)
                / previous_summary.completed
                * 100.0
            )

        completion_rate_diff = (
            current_summary.completion_rate - previous_summary.completion_rate
        )

        return {
            "current": {
                "start_date": current_summary.start_date,
                "end_date": current_summary.end_date,
                "created": current_summary.created,
                "completed": current_summary.completed,
                "completion_rate": current_summary.completion_rate,
                "avg_completion_time_days": current_summary.avg_completion_time_days,
            },
            "previous": {
                "start_date": previous_summary.start_date,
                "end_date": previous_summary.end_date,
                "created": previous_summary.created,
                "completed": previous_summary.completed,
                "completion_rate": previous_summary.completion_rate,
                "avg_completion_time_days": previous_summary.avg_completion_time_days,
            },
            "completed_diff": completed_diff,
            "completed_diff_percent": completed_diff_percent,
            "completion_rate_diff": completion_rate_diff,
        }

    @staticmethod
    def get_achievement_stats(queryset: QuerySet[Achievement]) -> dict:
        # Single GROUP BY query: {status: count} from the already-filtered queryset.
        counts_by_status = {
            item["status"]: item["count"]
            for item in queryset.values("status").annotate(count=Count("id"))
        }
        return {
            "total": queryset.count(),
            "completed": counts_by_status.get(Achievement.Status.COMPLETED, 0),
            "in_progress": counts_by_status.get(Achievement.Status.IN_PROGRESS, 0),
            "draft": counts_by_status.get(Achievement.Status.DRAFT, 0),
        }

    @staticmethod
    def _build_period_summary(
        *, user, start_date: date, end_date: date
    ) -> PeriodSummary:
        qs = Achievement.objects.filter(user=user)

        created_qs = qs.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
        )
        completed_qs = qs.filter(
            status=Achievement.Status.COMPLETED,
            completion_date__gte=start_date,
            completion_date__lte=end_date,
        )

        created = created_qs.count()
        completed = completed_qs.count()
        completion_rate = float(completed) / created if created > 0 else 0.0

        durations: list[int] = []
        for created_at, completion_date in completed_qs.values_list(
            "created_at", "completion_date"
        ):
            if completion_date:
                durations.append((completion_date - created_at.date()).days)

        avg_completion_time_days = mean(durations) if durations else None

        return PeriodSummary(
            start_date=start_date,
            end_date=end_date,
            created=created,
            completed=completed,
            completion_rate=completion_rate,
            avg_completion_time_days=avg_completion_time_days,
        )
