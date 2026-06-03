import os
import random
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.authentication.factories import UserFactory
from apps.payments.factories import (
    MarketingFeatureFactory,
    PlanFactory,
    PlanLimitFactory,
    PriceFactory,
    ProductFactory,
    ProductMarketingFeatureFactory,
    StripeCustomerFactory,
    SubscriptionFactory,
    SubscriptionItemFactory,
)
from apps.payments.models import (
    MarketingFeature,
    Plan,
    PlanLimit,
    Price,
    Product,
    ProductMarketingFeature,
)
from apps.tracker.factories import AchievementFactory, AchievementLinkFactory
from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    CareerEvent,
)

User = get_user_model()

CAREER_EVENTS = [
    {
        "title": "Senior Software Engineer",
        "organization": "TechCorp",
        "type": CareerEvent.Type.JOB,
        "start_date": date(2022, 3, 1),
        "end_date": None,
    },
    {
        "title": "Software Engineer",
        "organization": "StartupXYZ",
        "type": CareerEvent.Type.JOB,
        "start_date": date(2020, 6, 1),
        "end_date": date(2022, 2, 28),
    },
    {
        "title": "Junior Developer",
        "organization": "Agency Co",
        "type": CareerEvent.Type.JOB,
        "start_date": date(2018, 9, 1),
        "end_date": date(2020, 5, 31),
    },
]

NAMES_BY_TYPE = {
    Achievement.Type.SKILL: [
        "Mastered async/await patterns in Python",
        "Learned TypeScript generics",
        "Completed Docker & Kubernetes fundamentals",
        "Improved SQL query optimization skills",
        "Studied system design concepts",
        "Built proficiency in React hooks",
        "Learned GraphQL schema design",
        "Practiced TDD with pytest",
        "Explored Rust ownership model",
        "Studied distributed systems patterns",
    ],
    Achievement.Type.PROJECT: [
        "Migrated monolith to microservices",
        "Built real-time chat feature",
        "Implemented CI/CD pipeline",
        "Refactored authentication system",
        "Launched internal dev tools portal",
        "Built analytics dashboard",
        "Created API rate limiting layer",
        "Implemented full-text search",
        "Developed mobile-first UI redesign",
        "Built automated reporting system",
    ],
    Achievement.Type.CERTIFICATION: [
        "AWS Solutions Architect Associate",
        "Google Cloud Professional Developer",
        "Certified Kubernetes Administrator",
        "HashiCorp Terraform Associate",
        "MongoDB Developer Certification",
        "Python Institute PCEP",
        "Stripe Certified Developer",
        "GitHub Actions Certification",
    ],
    Achievement.Type.EVENT: [
        "Spoke at PyCon local chapter",
        "Attended DjangoCon Europe",
        "Gave internal tech talk on observability",
        "Participated in 48h hackathon",
        "Mentored at coding bootcamp",
        "Ran workshop on REST API design",
        "Contributed to open source sprint",
        "Organized team knowledge-sharing session",
    ],
    Achievement.Type.MILESTONE: [
        "Promoted to senior engineer",
        "Led first cross-team project",
        "Onboarded three junior developers",
        "Shipped feature with zero post-launch bugs",
        "Reduced API latency by 40%",
        "Reached 1000 GitHub contributions",
        "Completed first year at current role",
        "Delivered project under budget",
    ],
    Achievement.Type.OTHER: [
        "Wrote engineering blog post",
        "Set up personal dev environment scripts",
        "Configured dotfiles repo",
        "Created team onboarding guide",
        "Built personal portfolio site",
    ],
}

TAGS_BY_TYPE = {
    Achievement.Type.SKILL: ["python", "backend", "learning", "engineering"],
    Achievement.Type.PROJECT: ["project", "delivery", "engineering", "impact"],
    Achievement.Type.CERTIFICATION: ["certification", "cloud", "devops", "credentials"],
    Achievement.Type.EVENT: ["community", "speaking", "mentoring", "events"],
    Achievement.Type.MILESTONE: ["milestone", "growth", "leadership", "impact"],
    Achievement.Type.OTHER: ["misc", "productivity"],
}

LINK_TEMPLATES = [
    ("GitHub PR", "https://github.com/example/repo/pull/{n}"),
    ("Notion Doc", "https://notion.so/example-doc-{n}"),
    ("Confluence Page", "https://confluence.example.com/pages/{n}"),
    ("Loom Video", "https://loom.com/share/example{n}"),
]

PLAN_FEATURES = [
    "Unlimited achievement tracking",
    "AI-powered performance review generation",
    "Export to PDF & Markdown",
    "Career timeline visualization",
    "Skills gap analysis",
]


class Command(BaseCommand):
    help = "Load dummy data with realistic analytics (testing only)"

    TRACKER_CLEANUP_MODELS = [Achievement, AchievementLink, AchievementDocument]

    def add_arguments(self, parser):
        parser.add_argument("--users", default=20, type=int)
        parser.add_argument("--achievements", default=80, type=int)
        parser.add_argument(
            "--months",
            default=6,
            type=int,
            help="Historical window in months for spreading achievement dates",
        )
        parser.add_argument(
            "--user",
            default=None,
            type=str,
            help="Email of existing user to assign achievements to (defaults to DJANGO_SUPERUSER_EMAIL)",
        )

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEBUG:
            raise CommandError("This command cannot be run in production mode")

        admin_email = os.getenv("DJANGO_SUPERUSER_EMAIL", None)

        if admin_email:
            User.objects.exclude(email=admin_email).delete()
        else:
            User.objects.all().delete()

        for model in self.TRACKER_CLEANUP_MODELS:
            model.objects.all().delete()
        CareerEvent.objects.all().delete()

        ProductMarketingFeature.objects.all().delete()
        MarketingFeature.objects.all().delete()
        Price.objects.all().delete()
        Product.objects.all().delete()
        PlanLimit.objects.all().delete()
        Plan.objects.all().delete()

        pro_plan, pro_price = self._create_payments_catalog()

        users = [UserFactory() for _ in range(options["users"])]
        self._create_user_subscriptions(users, pro_price)

        target_email = options["user"] or admin_email
        target_user = None
        if target_email:
            try:
                target_user = User.objects.get(email=target_email)
            except User.DoesNotExist:
                self.stderr.write(
                    f"User '{target_email}' not found — achievements will use random users"
                )

        if target_user:
            self._create_career_events(target_user)
            self._create_rich_achievements(
                target_user, options["achievements"], options["months"]
            )
        else:
            for _ in range(options["achievements"]):
                AchievementFactory()
            for _ in range(options["achievements"] // 2):
                AchievementLinkFactory()

        self.stdout.write(self.style.SUCCESS("Dummy data loaded successfully"))

    def _create_payments_catalog(self):
        pro_plan = PlanFactory(
            name="Pro",
            slug="pro",
            description="Full access for professionals",
            is_active=True,
            is_default_free=False,
        )
        PlanLimitFactory(
            plan=pro_plan,
            metric="tracker.reports",
            period=PlanLimit.Period.MONTH,
            period_count=1,
            limit=50,
        )

        features = [MarketingFeatureFactory(text=text) for text in PLAN_FEATURES]
        pro_product = ProductFactory(
            name="hirebmb Pro",
            description="Track your career wins, generate review evidence",
            plan=pro_plan,
            is_active=True,
            is_popular=True,
        )
        for feature in features:
            ProductMarketingFeatureFactory(
                product=pro_product,
                marketing_feature=feature,
                is_included=True,
            )

        pro_price = PriceFactory(
            product=pro_product,
            recurring_interval=Price.BillingInterval.MONTH,
            recurring_interval_count=1,
            is_active=True,
        )
        return pro_plan, pro_price

    def _create_user_subscriptions(self, users, pro_price):
        for i, user in enumerate(users):
            customer = StripeCustomerFactory(user=user)
            if i % 2 == 0:
                subscription = SubscriptionFactory(customer=customer)
                SubscriptionItemFactory(subscription=subscription, price=pro_price)

    def _create_career_events(self, user):
        for event in CAREER_EVENTS:
            CareerEvent.objects.create(user=user, **event)

    def _create_rich_achievements(self, user, count, months):
        today = date.today()
        window_start = today - timedelta(days=months * 30)

        completed_count = int(count * 0.55)
        spread_count = int(completed_count * 0.7)
        recent_count = int(completed_count * 0.2)
        streak_count = completed_count - spread_count - recent_count

        completion_dates = []
        for _i in range(spread_count):
            delta = random.randint(0, (today - window_start).days)
            completion_dates.append(window_start + timedelta(days=delta))
        for _ in range(recent_count):
            delta = random.randint(0, 29)
            completion_dates.append(today - timedelta(days=delta))
        streak_base = today - timedelta(days=streak_count + 5)
        for i in range(streak_count):
            completion_dates.append(streak_base + timedelta(days=i))
        random.shuffle(completion_dates)

        types = list(Achievement.Type.values)
        statuses = (
            [Achievement.Status.COMPLETED] * 55
            + [Achievement.Status.IN_PROGRESS] * 30
            + [Achievement.Status.DRAFT] * 15
        )

        date_idx = 0
        for i in range(count):
            ach_type = types[i % len(types)]
            status = random.choice(statuses)
            names = NAMES_BY_TYPE.get(ach_type, ["Achievement"])
            name = names[i % len(names)]

            completion_date = None
            if status == Achievement.Status.COMPLETED:
                if date_idx < len(completion_dates):
                    completion_date = completion_dates[date_idx]
                    date_idx += 1
                else:
                    completion_date = today - timedelta(
                        days=random.randint(1, months * 30)
                    )

            ach = AchievementFactory(
                user=user,
                name=name,
                status=status,
                type=ach_type,
                description=f"Worked on {name.lower()}.",
                completion_date=completion_date,
            )

            created_offset = random.randint(0, (today - window_start).days)
            Achievement.objects.filter(pk=ach.pk).update(
                created_at=window_start + timedelta(days=created_offset)
            )

            tags = TAGS_BY_TYPE.get(ach_type, [])
            if tags:
                ach.tags.set(random.sample(tags, k=min(2, len(tags))))

            if status == Achievement.Status.COMPLETED and random.random() < 0.35:
                link_name, link_url = random.choice(LINK_TEMPLATES)
                AchievementLinkFactory(
                    achievement=ach,
                    name=link_name,
                    link=link_url.format(n=ach.pk),
                )
