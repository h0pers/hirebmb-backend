from django.db import models
from django.db.models import Q, QuerySet
from django.db.models.manager import BaseManager
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel

from .customer import StripeCustomer
from .price import Price


class SubscriptionQuerySet(QuerySet):
    @staticmethod
    def _active_query(customer: StripeCustomer) -> Q:
        return Q(
            customer=customer,
            status__in=[
                Subscription.Status.TRIALING,
                Subscription.Status.ACTIVE,
                Subscription.Status.PAST_DUE,
            ],
        )

    def active(self, customer: StripeCustomer):
        return self.filter(self._active_query(customer)).order_by("-current_period_end")


class SubscriptionManager(BaseManager.from_queryset(SubscriptionQuerySet)):
    pass


class Subscription(TimestampModel):
    """
    Represents a Stripe subscription and its current state.
    """

    class Status(models.TextChoices):
        INCOMPLETE = "incomplete", _("Incomplete")
        INCOMPLETE_EXPIRED = "incomplete_expired", _("Incomplete expired")
        TRIALING = "trialing", _("Trialing")
        ACTIVE = "active", _("Active")
        PAST_DUE = "past_due", _("Past due")
        CANCELED = "canceled", _("Canceled")
        UNPAID = "unpaid", _("Unpaid")

    customer = models.ForeignKey(
        StripeCustomer,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    stripe_subscription_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text=_("Stripe subscription identifier"),
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        db_index=True,
    )

    current_period_start = models.DateTimeField(blank=True, null=True)
    current_period_end = models.DateTimeField(blank=True, null=True)

    cancel_at_period_end = models.BooleanField(default=False)
    canceled_at = models.DateTimeField(blank=True, null=True)
    trial_start = models.DateTimeField(blank=True, null=True)
    trial_end = models.DateTimeField(blank=True, null=True)

    metadata = models.JSONField(blank=True, null=True)

    objects = SubscriptionManager()

    def __str__(self) -> str:
        return f"{self.stripe_subscription_id} ({self.status})"


class SubscriptionItem(TimestampModel):
    """
    Individual subscription line item linking a subscription to a price.
    """

    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name="items",
    )
    price = models.ForeignKey(
        Price,
        on_delete=models.PROTECT,
        related_name="subscription_items",
    )
    stripe_subscription_item_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text=_("Stripe subscription item identifier"),
    )
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self) -> str:
        return f"{self.subscription_id} x {self.quantity}"


class SubscriptionFeature(models.Model):
    """
    Sentinel model - no table.
    Exists only to register subscription-gated permissions.
    """

    class Meta:
        managed = False
        default_permissions = []
        permissions = [
            # Analytics - granular
            ("view_analytics_overview", "Can view analytics overview"),
            ("view_analytics_timeline", "Can view analytics timeline"),
            ("view_analytics_skills", "Can view analytics skills"),
            ("view_analytics_portfolio", "Can view portfolio readiness"),
            ("view_analytics_comparison", "Can view period comparison"),
            # Analytics - full access (grants all analytics)
            ("view_analytics_full", "Can view all analytics"),
            # Reports
            ("generate_report", "Can generate reports"),
            # AI
            ("use_ai_full", "Can use all AI features"),
            # Achievements
            ("upload_documents", "Can upload achievement documents"),
            ("create_achievement_unlimited", "Can create unlimited achievements"),
            ("parse_cv", "Can parse CV"),
        ]

    def __str__(self) -> str:
        return _("Subscription Feature")
