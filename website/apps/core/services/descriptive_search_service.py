from django.contrib.postgres.search import (
    SearchQuery,
    SearchRank,
    SearchVector,
    TrigramSimilarity,
)
from django.db.models import F, Q, QuerySet
from django.db.models.functions import Greatest

from apps.core.models import DescriptiveModel


class DescriptiveSearchService:
    @staticmethod
    def search(
        query: str,
        queryset: QuerySet[DescriptiveModel],
    ) -> QuerySet[DescriptiveModel]:
        if not query:
            return queryset.none()

        vector = SearchVector("name", weight="A", config="simple") + SearchVector(
            "description", weight="B", config="simple"
        )

        search_query = SearchQuery(query)

        return (
            queryset.annotate(
                search_vector=vector,
                search_rank=SearchRank(F("search_vector"), search_query),
                trigram_name=TrigramSimilarity("name", query),
                trigram_description=TrigramSimilarity("description", query),
            )
            .annotate(
                trigram_score=Greatest(
                    "trigram_name",
                    "trigram_description",
                ),
                total_score=F("search_rank") * 0.7 + F("trigram_score") * 0.3,
            )
            .filter(Q(search_rank__gt=0.0) | Q(trigram_score__gt=0.1))
            .order_by("-total_score")
            .distinct()
        )
