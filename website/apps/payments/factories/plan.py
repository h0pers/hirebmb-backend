import factory
from factory.django import DjangoModelFactory

from apps.payments.models import Plan, PlanLimit


class PlanFactory(DjangoModelFactory):
    class Meta:
        model = Plan
        django_get_or_create = ("slug",)

    name = factory.Sequence(lambda n: f"Plan {n}")
    slug = factory.Sequence(lambda n: f"plan-{n}")
    description = ""
    is_active = True
    is_default_free = False


class PlanLimitFactory(DjangoModelFactory):
    class Meta:
        model = PlanLimit

    plan = factory.SubFactory(PlanFactory)
    metric = "tracker.reports"
    period = PlanLimit.Period.MONTH
    period_count = 1
    limit = 10
