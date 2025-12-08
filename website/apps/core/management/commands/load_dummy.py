import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.authentication.factories import UserFactory
from apps.tracker.factories import AchievementFactory, AchievementLinkFactory
from apps.tracker.models import Achievement, AchievementDocument, AchievementLink

User = get_user_model()


class Command(BaseCommand):
    help = "Load dummy data (For testing purposes only)"

    CLEANUP_MODELS = [Achievement, AchievementLink, AchievementDocument]

    def add_arguments(self, parser):
        parser.add_argument(
            "--users",
            required=False,
            default=100,
            type=int,
        )
        parser.add_argument(
            "--achievements",
            required=False,
            default=100,
            type=int,
        )
        parser.add_argument(
            "--achievement_links",
            required=False,
            default=100,
            type=int,
        )

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEBUG:
            # prevent changes in a production database
            raise CommandError("This command cannot be run in production mode")

        # Reserved superuser email to prevent account deletion
        admin_email = os.getenv("DJANGO_SUPERUSER_EMAIL", None)

        if admin_email:
            # Remove all users except reserved superuser
            User.objects.exclude(email=admin_email).delete()
        else:
            User.objects.all().delete()

        for model in self.CLEANUP_MODELS:
            model.objects.all().delete()

        users_amount = options["users"]

        for _ in range(users_amount):
            UserFactory()

        achievements_amount = options["achievements"]

        for _ in range(achievements_amount):
            AchievementFactory()

        achievement_links_amount = options["achievement_links"]

        for _ in range(achievement_links_amount):
            AchievementLinkFactory()
