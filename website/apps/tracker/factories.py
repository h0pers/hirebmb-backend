import factory
from factory import fuzzy
from factory.django import DjangoModelFactory

from apps.authentication.factories import UserFactory

from .models import Achievement, AchievementLink


class AchievementFactory(DjangoModelFactory):
    class Meta:
        model = Achievement

    name = factory.Faker("name")
    status = fuzzy.FuzzyChoice(Achievement.Status.values)
    type = fuzzy.FuzzyChoice(Achievement.Type.values)
    user = factory.SubFactory(UserFactory)
    description = factory.Faker("text")
    description_html = factory.Faker("text")
    completion_date = factory.Faker("date")


class AchievementLinkFactory(DjangoModelFactory):
    name = factory.Faker("name")
    link = factory.Faker("url")
    achievement = factory.SubFactory(AchievementFactory)

    class Meta:
        model = AchievementLink
