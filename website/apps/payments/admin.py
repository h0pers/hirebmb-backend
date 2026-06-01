import stripe
from django.contrib import admin, messages
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.utils.html import format_html
from django.utils.safestring import SafeString
from django.utils.translation import gettext_lazy as _
from ordered_model.admin import (
    OrderedInlineModelAdminMixin,
    OrderedModelAdmin,
    OrderedTabularInline,
)

from apps.payments.models import (
    MarketingFeature,
    Plan,
    PlanLimit,
    Price,
    Product,
    ProductMarketingFeature,
    StripeCustomer,
    Subscription,
    SubscriptionFeature,
    SubscriptionItem,
)
from apps.payments.services.plan_service import PlanService
from apps.payments.services.stripe import (
    StripeCustomerService,
    StripeProductService,
    StripeSubscriptionService,
)
from apps.payments.utils import stripe_dashboard_url


def stripe_link(path: str, label: str = _("View on Stripe")) -> SafeString:
    """Render an anchor tag to a Stripe dashboard URL."""
    return format_html(
        '<a href="{}" target="_blank" rel="noopener">{}</a>',
        stripe_dashboard_url(path),
        label,
    )


class PlanLimitInline(admin.TabularInline):
    model = PlanLimit
    extra = 0
    fields = ("metric", "period", "period_count", "limit")


@admin.register(Plan)
class PlanAdmin(OrderedModelAdmin):
    list_display = (
        "name",
        "slug",
        "is_active",
        "is_public",
        "is_default_free",
        "move_up_down_links",
    )
    list_filter = ("is_active", "is_public", "is_default_free")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("permissions",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "name",
                    "slug",
                    "description",
                    "is_active",
                    "is_public",
                    "is_default_free",
                    "permissions",
                )
            },
        ),
    )
    inlines = (PlanLimitInline,)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "permissions":
            content_type = ContentType.objects.get_for_model(
                SubscriptionFeature, for_concrete_model=False
            )
            kwargs["queryset"] = Permission.objects.filter(content_type=content_type)
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def has_delete_permission(self, request, obj=None) -> bool:
        if obj is not None and PlanService.has_active_subscribers(obj):
            return False
        return super().has_delete_permission(request, obj)

    def delete_queryset(self, request, queryset):
        protected = [
            plan for plan in queryset if PlanService.has_active_subscribers(plan)
        ]
        if protected:
            names = ", ".join(plan.name for plan in protected)
            self.message_user(
                request,
                _("Skipped plans with active subscribers: %(names)s")
                % {"names": names},
                level=messages.WARNING,
            )
            queryset = queryset.exclude(pk__in=[plan.pk for plan in protected])
        super().delete_queryset(request, queryset)


@admin.register(StripeCustomer)
class StripeCustomerAdmin(admin.ModelAdmin):
    """Local mirror; deleting cascades to Subscription and desyncs from Stripe."""

    list_display = (
        "user",
        "stripe_customer_id",
        "has_used_trial",
        "created_at",
        "view_on_stripe",
    )
    list_filter = ("has_used_trial",)
    search_fields = ("user__email", "stripe_customer_id")
    raw_id_fields = ("user",)
    list_select_related = ("user",)

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ["stripe_customer_id", "created_at", "updated_at"]
        return [
            "user",
            "stripe_customer_id",
            "view_on_stripe",
            "created_at",
            "updated_at",
        ]

    @admin.display(description=_("Stripe"))
    def view_on_stripe(self, obj: StripeCustomer) -> SafeString:
        return stripe_link(f"/customers/{obj.stripe_customer_id}")

    def save_model(self, request, obj, form, change):
        if change:
            super().save_model(request, obj, form, change)
            return
        try:
            stripe_customer, created = StripeCustomerService.get_or_create_customer(
                obj.user
            )
        except stripe.StripeError as exc:
            self.message_user(
                request,
                _("Stripe error: %(err)s") % {"err": exc},
                level=messages.ERROR,
            )
            return
        obj.pk = stripe_customer.pk
        obj.stripe_customer_id = stripe_customer.stripe_customer_id
        obj.has_used_trial = stripe_customer.has_used_trial
        obj.created_at = stripe_customer.created_at
        obj.updated_at = stripe_customer.updated_at
        if not created:
            self.message_user(
                request,
                _("Stripe customer already existed for %(user)s; reused.")
                % {"user": obj.user},
                level=messages.WARNING,
            )

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(MarketingFeature)
class MarketingFeatureAdmin(admin.ModelAdmin):
    search_fields = ("text",)

    def has_module_permission(self, request) -> bool:
        return False


class ProductMarketingFeatureInline(OrderedTabularInline):
    model = ProductMarketingFeature
    fields = ("marketing_feature", "is_included", "order", "move_up_down_links")
    readonly_fields = ("order", "move_up_down_links")
    ordering = ("order",)
    extra = 1
    classes = ("collapse",)


class PriceInline(admin.StackedInline):
    """View-only mirror of Stripe Price; created and updated via webhook."""

    model = Price
    extra = 0
    fields = (
        "stripe_price_id",
        "view_on_stripe",
        "amount",
        "recurring_interval",
        "recurring_interval_count",
        "trial_period_days",
        "is_active",
    )
    readonly_fields = fields
    show_change_link = True
    classes = ("collapse",)

    @admin.display(description=_("Stripe"))
    def view_on_stripe(self, obj: Price) -> SafeString:
        return stripe_link(f"/prices/{obj.stripe_price_id}")

    def has_add_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


class SubscriptionProductFilter(admin.SimpleListFilter):
    title = _("type")
    parameter_name = "type"

    def lookups(self, request, model_admin):
        return [
            ("subscription", _("Subscription")),
            ("standalone", _("Standalone")),
        ]

    def queryset(self, request, queryset):
        if self.value() == "subscription":
            return queryset.subscriptions()
        if self.value() == "standalone":
            return queryset.standalone()
        return queryset


@admin.register(Product)
class ProductAdmin(OrderedInlineModelAdminMixin, admin.ModelAdmin):
    """Stripe-managed. Create and edit in Stripe; admin only tweaks local fields."""

    list_display = (
        "name",
        "stripe_product_id",
        "plan",
        "is_active",
        "is_public",
        "is_popular",
        "view_on_stripe",
    )
    list_filter = (
        "plan",
        "is_active",
        "is_public",
        "is_popular",
        SubscriptionProductFilter,
    )
    search_fields = ("name", "stripe_product_id")
    readonly_fields = (
        "stripe_product_id",
        "view_on_stripe",
        "name",
        "description",
        "is_active",
        "plan",
        "is_public",
        "is_popular",
    )
    list_select_related = ("plan",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "name",
                    "description",
                    "stripe_product_id",
                    "view_on_stripe",
                    "plan",
                    "is_active",
                    "is_public",
                    "is_popular",
                )
            },
        ),
    )
    inlines = (ProductMarketingFeatureInline, PriceInline)
    actions = ("sync_from_stripe",)

    @admin.display(description=_("Stripe"))
    def view_on_stripe(self, obj: Product) -> SafeString:
        return stripe_link(f"/products/{obj.stripe_product_id}")

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        product = form.instance
        try:
            StripeProductService.sync_marketing_features(product)
        except stripe.StripeError as exc:
            self.message_user(
                request,
                _("Failed to sync marketing features to Stripe: %(err)s")
                % {"err": exc},
                level=messages.ERROR,
            )

    @admin.action(description=_("Sync selected products from Stripe"))
    def sync_from_stripe(self, request, queryset):
        synced = 0
        for product in queryset:
            try:
                stripe_product = stripe.Product.retrieve(product.stripe_product_id)
                StripeProductService.sync_from_stripe(stripe_product)
                synced += 1
            except stripe.StripeError as exc:
                self.message_user(
                    request,
                    _("Failed to sync %(id)s: %(err)s")
                    % {"id": product.stripe_product_id, "err": exc},
                    level=messages.ERROR,
                )
        if synced:
            self.message_user(
                request,
                _("Synced %(n)d product(s) from Stripe.") % {"n": synced},
                level=messages.SUCCESS,
            )

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


class SubscriptionItemInline(admin.TabularInline):
    """View-only mirror of Stripe subscription items."""

    model = SubscriptionItem
    extra = 0
    fields = (
        "price",
        "stripe_subscription_item_id",
        "quantity",
        "view_on_stripe",
    )
    readonly_fields = (
        "price",
        "stripe_subscription_item_id",
        "quantity",
        "view_on_stripe",
    )
    raw_id_fields = ("price",)

    @admin.display(description=_("Stripe"))
    def view_on_stripe(self, obj: SubscriptionItem) -> SafeString:
        return stripe_link(f"/subscriptions/{obj.subscription.stripe_subscription_id}")

    def has_add_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """View-only mirror of Stripe subscriptions; mutate via Stripe + webhook."""

    list_display = (
        "stripe_subscription_id",
        "user_email",
        "status",
        "current_period_end",
        "cancel_at_period_end",
        "view_on_stripe",
    )
    list_filter = ("status", "cancel_at_period_end")
    search_fields = (
        "stripe_subscription_id",
        "customer__stripe_customer_id",
        "customer__user__email",
    )
    readonly_fields = (
        "customer",
        "stripe_subscription_id",
        "view_on_stripe",
        "view_customer_on_stripe",
        "status",
        "current_period_start",
        "current_period_end",
        "cancel_at_period_end",
        "canceled_at",
        "trial_start",
        "trial_end",
        "metadata",
        "created_at",
        "updated_at",
    )
    raw_id_fields = ("customer",)
    list_select_related = ("customer__user",)
    inlines = (SubscriptionItemInline,)
    actions = ("sync_from_stripe",)

    @admin.display(description="User", ordering="customer__user__email")
    def user_email(self, obj: Subscription) -> str:
        return obj.customer.user.email

    @admin.display(description=_("Stripe"))
    def view_on_stripe(self, obj: Subscription) -> SafeString:
        return stripe_link(f"/subscriptions/{obj.stripe_subscription_id}")

    @admin.display(description=_("Customer on Stripe"))
    def view_customer_on_stripe(self, obj: Subscription) -> SafeString:
        return stripe_link(f"/customers/{obj.customer.stripe_customer_id}")

    @admin.action(description=_("Sync selected subscriptions from Stripe"))
    def sync_from_stripe(self, request, queryset):
        synced = 0
        for subscription in queryset:
            try:
                stripe_subscription = stripe.Subscription.retrieve(
                    subscription.stripe_subscription_id
                )
                StripeSubscriptionService.sync_subscription(
                    subscription, stripe_subscription
                )
                synced += 1
            except stripe.StripeError as exc:
                self.message_user(
                    request,
                    _("Failed to sync %(id)s: %(err)s")
                    % {"id": subscription.stripe_subscription_id, "err": exc},
                    level=messages.ERROR,
                )
        if synced:
            self.message_user(
                request,
                _("Synced %(n)d subscription(s) from Stripe.") % {"n": synced},
                level=messages.SUCCESS,
            )

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
