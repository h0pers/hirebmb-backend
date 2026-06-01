import pytest

from apps.core.services import DescriptiveSearchService
from apps.tracker.factories import AchievementFactory
from apps.tracker.models import Achievement

pytestmark = pytest.mark.django_db


def test_empty_query_returns_empty_queryset():
    AchievementFactory(name="Mastered async patterns")
    result = DescriptiveSearchService.search("", Achievement.objects.all())
    assert list(result) == []


def test_exact_name_match_returned():
    target = AchievementFactory(name="Mastered async patterns")
    AchievementFactory(name="Built dashboard")
    result = DescriptiveSearchService.search("async", Achievement.objects.all())
    assert target in result


def test_trigram_fuzzy_name_match():
    target = AchievementFactory(name="Kubernetes")
    AchievementFactory(name="Totally unrelated thing")
    result = DescriptiveSearchService.search("kubernates", Achievement.objects.all())
    assert target in result


def test_description_matches_lower_priority():
    name_hit = AchievementFactory(
        name="Postgres tuning",
        description="other content",
    )
    desc_hit = AchievementFactory(
        name="Random",
        description="Postgres tuning notes",
    )
    result = list(
        DescriptiveSearchService.search("postgres", Achievement.objects.all())
    )
    assert name_hit in result
    assert desc_hit in result
    assert result.index(name_hit) < result.index(desc_hit)


def test_no_matches_returns_empty():
    AchievementFactory(name="React hooks", description="Frontend work")
    result = DescriptiveSearchService.search("qqqqqqqq", Achievement.objects.all())
    assert list(result) == []


def test_queryset_scope_respected():
    AchievementFactory(name="Outside scope async")
    in_scope = AchievementFactory(name="In scope async")
    queryset = Achievement.objects.filter(pk=in_scope.pk)
    result = DescriptiveSearchService.search("async", queryset)
    assert list(result) == [in_scope]
