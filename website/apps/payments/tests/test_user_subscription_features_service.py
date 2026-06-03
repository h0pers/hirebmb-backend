import pytest
from django.contrib.auth.models import Permission

from apps.authentication.factories.user import UserFactory
from apps.payments.api.permissions import Feature
from apps.payments.factories import PlanFactory
from apps.payments.services import UserSubscriptionFeaturesService

pytestmark = pytest.mark.django_db


def _grant(plan, *features: Feature) -> None:
    codenames = [f.value.split(".", maxsplit=1)[1] for f in features]
    perms = list(Permission.objects.filter(codename__in=codenames))
    plan.permissions.add(*perms)


def _all_feature_keys() -> set[str]:
    return {f.name.lower() for f in Feature}


class TestGetFeatures:
    def test_no_plan_no_default_returns_all_false(self):
        user = UserFactory()
        user.plan = None
        user.save(update_fields=["plan"])
        features = UserSubscriptionFeaturesService.get_features(user)
        assert set(features.keys()) == _all_feature_keys()
        assert all(v is False for v in features.values())

    def test_falls_back_to_default_free_plan(self):
        free = PlanFactory(slug="free", is_default_free=True)
        _grant(free, Feature.GENERATE_REPORT)
        user = UserFactory()
        user.plan = None
        user.save(update_fields=["plan"])
        features = UserSubscriptionFeaturesService.get_features(user)
        assert features["generate_report"] is True
        assert features["chat_with_ai"] is False

    def test_user_plan_overrides_default(self):
        PlanFactory(slug="free", is_default_free=True)
        pro = PlanFactory(slug="pro")
        _grant(pro, Feature.CHAT_WITH_AI, Feature.GENERATE_REPORT)
        user = UserFactory()
        user.plan = pro
        user.save(update_fields=["plan"])
        features = UserSubscriptionFeaturesService.get_features(user)
        assert features["chat_with_ai"] is True
        assert features["generate_report"] is True
        assert features["view_analytics_overview"] is False

    def test_plan_with_no_permissions(self):
        plan = PlanFactory(slug="empty")
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        features = UserSubscriptionFeaturesService.get_features(user)
        assert set(features.keys()) == _all_feature_keys()
        assert all(v is False for v in features.values())

    def test_every_feature_resolvable(self):
        plan = PlanFactory(slug="all")
        _grant(plan, *Feature)
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        features = UserSubscriptionFeaturesService.get_features(user)
        assert set(features.keys()) == _all_feature_keys()
        assert all(v is True for v in features.values())

    def test_superuser_gets_all_features(self):
        user = UserFactory(is_superuser=True)
        features = UserSubscriptionFeaturesService.get_features(user)
        assert set(features.keys()) == _all_feature_keys()
        assert all(v is True for v in features.values())

    def test_unrelated_permissions_ignored(self):
        plan = PlanFactory(slug="pro")
        unrelated = Permission.objects.filter(content_type__app_label="auth").first()
        if unrelated:
            plan.permissions.add(unrelated)
        user = UserFactory()
        user.plan = plan
        user.save(update_fields=["plan"])
        features = UserSubscriptionFeaturesService.get_features(user)
        assert all(v is False for v in features.values())
