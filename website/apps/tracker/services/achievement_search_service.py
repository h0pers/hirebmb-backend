from django.contrib.postgres.search import TrigramSimilarity
from django.db.models import QuerySet

from apps.tracker.models import Achievement


class AchievementSearchService:
    @staticmethod
    def search_by_other_type_name(
        query: str, queryset: QuerySet[Achievement] = None
    ) -> QuerySet[Achievement]:
        if not query:
            return Achievement.objects.none()

        if queryset is None:
            queryset = Achievement.objects.all()

        return (
            queryset.annotate(
                trigram_score=TrigramSimilarity("other_type_name", query),
            )
            .filter(
                trigram_score__gt=0.1,
            )
            .order_by("-trigram_score")
        )
