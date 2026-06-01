import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.payments.factories import PlanFactory, PlanLimitFactory
from apps.payments.models import Plan, PlanLimit

pytestmark = pytest.mark.django_db


class TestPlan:
    def test_str_returns_name(self):
        plan = PlanFactory(name="Pro")
        assert str(plan) == "Pro"

    def test_queryset_published_filters(self):
        published = PlanFactory(slug="pro", is_active=True, is_public=True)
        PlanFactory(slug="legacy", is_active=False)
        PlanFactory(slug="internal", is_active=True, is_public=False)
        assert list(Plan.objects.published()) == [published]

    def test_unique_default_free_plan_constraint(self):
        PlanFactory(slug="free", is_default_free=True)
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                PlanFactory(slug="free-2", is_default_free=True)

    def test_multiple_non_default_plans_allowed(self):
        PlanFactory(slug="pro")
        PlanFactory(slug="enterprise")
        assert Plan.objects.filter(is_default_free=False).count() == 2


class TestPlanLimit:
    def test_str_single_unit_period(self):
        plan = PlanFactory(name="Pro")
        limit = PlanLimitFactory(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.MONTH,
            period_count=1,
            limit=10,
        )
        assert str(limit) == "Pro - tracker.reports/month = 10"

    def test_str_multi_unit_period(self):
        plan = PlanFactory(name="Pro")
        limit = PlanLimitFactory(
            plan=plan,
            metric="ai.generations",
            period=PlanLimit.Period.DAY,
            period_count=3,
            limit=20,
        )
        assert str(limit) == "Pro - ai.generations/3 day = 20"

    def test_unique_plan_metric_constraint(self):
        plan = PlanFactory()
        PlanLimitFactory(plan=plan, metric="tracker.reports")
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                PlanLimitFactory(plan=plan, metric="tracker.reports")

    def test_clean_rejects_total_with_period_count_not_one(self):
        plan = PlanFactory()
        limit = PlanLimit(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            period_count=2,
            limit=10,
        )
        with pytest.raises(ValidationError) as info:
            limit.clean()
        assert "period_count" in info.value.message_dict

    def test_clean_allows_total_with_period_count_one(self):
        plan = PlanFactory()
        limit = PlanLimit(
            plan=plan,
            metric="tracker.reports",
            period=PlanLimit.Period.TOTAL,
            period_count=1,
            limit=10,
        )
        limit.clean()
