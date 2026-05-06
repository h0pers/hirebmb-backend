import django_filters.rest_framework as filters
from taggit.models import Tag

from apps.core.services.descriptive_search_service import DescriptiveSearchService
from apps.tracker.models import Achievement, CareerEvent
from apps.tracker.services import AchievementSearchService


class AchievementFilterSet(filters.FilterSet):
    completion_date = filters.DateTimeFromToRangeFilter()
    search = filters.CharFilter(method="filter_search")
    career_event = filters.NumberFilter(field_name="career_event", lookup_expr="exact")
    career_event__isnull = filters.BooleanFilter(
        field_name="career_event", lookup_expr="isnull"
    )
    tags_any = filters.ModelMultipleChoiceFilter(
        field_name="tags__slug",
        to_field_name="slug",
        queryset=Tag.objects.all(),
    )
    tags_all = filters.ModelMultipleChoiceFilter(
        field_name="tags__slug",
        to_field_name="slug",
        queryset=Tag.objects.all(),
        conjoined=True,
    )
    status = filters.MultipleChoiceFilter(choices=Achievement.Status.choices)
    type = filters.MultipleChoiceFilter(choices=Achievement.Type.choices)
    other_type_name = filters.CharFilter(method="filter_other_type_name")

    class Meta:
        model = Achievement
        fields = [
            "search",
            "type",
            "other_type_name",
            "status",
            "completion_date",
            "career_event",
            "career_event__isnull",
        ]

    def filter_other_type_name(self, queryset, _, value):
        return AchievementSearchService.search_by_other_type_name(value, queryset)

    def filter_search(self, queryset, _, value):
        return DescriptiveSearchService.search(value, queryset)


class CareerEventFilterSet(filters.FilterSet):
    type = filters.MultipleChoiceFilter(choices=CareerEvent.Type.choices)
    is_current = filters.BooleanFilter(method="filter_is_current")

    class Meta:
        model = CareerEvent
        fields = ["type"]

    def filter_is_current(self, queryset, _, value):
        if value:
            return queryset.current()
        return queryset.past()
