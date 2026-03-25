import django_filters.rest_framework as filters
from django.db.models import F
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
    owned = filters.BooleanFilter(method="filter_owned")
    status = filters.MultipleChoiceFilter(choices=Achievement.Status.choices)
    type = filters.MultipleChoiceFilter(choices=Achievement.Type.choices)
    other_type_name = filters.CharFilter(method="filter_other_type_name")
    order_by = filters.OrderingFilter(
        method="filter_order_by",
        fields=(
            ("created_at", "created_at"),
            ("completion_date", "completion_date"),
        ),
    )

    class Meta:
        model = Achievement
        fields = [
            "search",
            "order_by",
            "type",
            "other_type_name",
            "status",
            "completion_date",
            "career_event",
            "career_event__isnull",
        ]

    def filter_owned(self, queryset, _, value):
        user = self.request.user

        if user and user.is_authenticated:
            if value:
                return queryset.filter(user=user)
            else:
                return queryset.exclude(user=user)

        return queryset

    def filter_other_type_name(self, queryset, _, value):
        return AchievementSearchService.search_by_other_type_name(value, queryset)

    def filter_search(self, queryset, _, value):
        return DescriptiveSearchService.search(value, queryset)

    def filter_order_by(self, qs, _, value):
        ordering = []

        for param in value:
            desc = param.startswith("-")
            field = param[1:] if desc else param

            if field == "completion_date":
                expr = F("completion_date")
                expr = expr.desc(nulls_last=True) if desc else expr.asc(nulls_last=True)
                ordering.append(expr)
            else:
                ordering.append(param)

        return qs.order_by(*ordering)


class CareerEventFilterSet(filters.FilterSet):
    owned = filters.BooleanFilter(method="filter_owned")
    type = filters.MultipleChoiceFilter(choices=CareerEvent.Type.choices)
    is_current = filters.BooleanFilter(method="filter_is_current")

    class Meta:
        model = CareerEvent
        fields = ["type"]

    def filter_owned(self, queryset, _, value):
        user = self.request.user

        if user and user.is_authenticated:
            if value:
                return queryset.filter(user=user)
            else:
                return queryset.exclude(user=user)

        return queryset

    def filter_is_current(self, queryset, _, value):
        if value:
            return queryset.current()
        return queryset.past()
