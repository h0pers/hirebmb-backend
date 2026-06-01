from django.db import models
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimestampModel

from .customer import StripeCustomer
from .price import Price


class SubscriptionQuerySet(models.QuerySet):
    def active_status(self):
        return self.filter(status__in=Subscription.ACTIVE_STATUSES)

    def active(self, customer: StripeCustomer):
        return (
            self.active_status()
            .filter(customer=customer)
            .order_by("-current_period_end")
        )


class SubscriptionManager(models.Manager.from_queryset(SubscriptionQuerySet)):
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
        PAUSED = "paused", _("Paused")
        CANCELED = "canceled", _("Canceled")
        UNPAID = "unpaid", _("Unpaid")

    # Statuses where the subscription still grants access (matches Stripe's
    # billable states). Used by SubscriptionQuerySet.active and plan sync.
    ACTIVE_STATUSES = [Status.TRIALING, Status.ACTIVE, Status.PAST_DUE]

    customer = models.ForeignKey(
        StripeCustomer,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    stripe_subscription_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name=_("Stripe subscription ID"),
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


class SubscriptionItemQuerySet(models.QuerySet):
    def renewable(self):
        return self.filter(
            price__is_active=True,
            price__product__is_active=True,
            price__product__plan__is_active=True,
        )


class SubscriptionItemManager(models.Manager.from_queryset(SubscriptionItemQuerySet)):
    pass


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
        verbose_name=_("Stripe subscription item ID"),
        help_text=_("Stripe subscription item identifier"),
    )
    quantity = models.PositiveIntegerField(default=1)

    objects = SubscriptionItemManager()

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
            ("chat_with_ai", "Can chat with AI"),
            # Achievements
            ("create_achievement", "Can create achievements"),
            ("upload_documents", "Can upload achievement documents"),
            ("import_cv", "Can import CV"),
            # Career events
            ("create_career_event", "Can create career events"),
        ]

    def __str__(self) -> str:
        return gettext("Subscription Feature")
