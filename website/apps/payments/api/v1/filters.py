from django_filters import rest_framework as filters

from apps.payments.models import Plan


class PlanFilter(filters.FilterSet):
    class Meta:
        model = Plan
        fields = ["is_default_free"]
