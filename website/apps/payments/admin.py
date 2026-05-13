from django.contrib import admin
from ordered_model.admin import (
    OrderedInlineModelAdminMixin,
    OrderedModelAdmin,
    OrderedTabularInline,
)

from apps.payments.models import (
    Feature,
    Price,
    Product,
    ProductFeature,
    StripeCustomer,
    Subscription,
    SubscriptionItem,
)


@admin.register(StripeCustomer)
class StripeCustomerAdmin(admin.ModelAdmin):
    list_display = ("user", "stripe_customer_id", "has_used_trial", "created_at")
    list_filter = ("has_used_trial",)
    search_fields = ("user__email", "stripe_customer_id")
    readonly_fields = ("stripe_customer_id", "created_at", "updated_at")
    raw_id_fields = ("user",)


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ("text",)
    search_fields = ("text",)


class ProductFeatureInline(OrderedTabularInline):
    model = ProductFeature
    fields = ("feature", "is_included", "order", "move_up_down_links")
    readonly_fields = ("order", "move_up_down_links")
    ordering = ("order",)
    extra = 1


class PriceInline(admin.StackedInline):
    model = Price
    extra = 0
    fields = (
        "stripe_price_id",
        "nickname",
        "amount",
        "recurring_interval",
        "recurring_interval_count",
        "trial_period_days",
        "is_active",
        "access_group",
    )


@admin.register(Product)
class ProductAdmin(OrderedInlineModelAdminMixin, OrderedModelAdmin):
    list_display = ("name", "is_active", "is_popular", "move_up_down_links")
    list_filter = ("is_active", "is_popular")
    search_fields = ("name", "stripe_product_id")
    inlines = (ProductFeatureInline, PriceInline)


class SubscriptionItemInline(admin.TabularInline):
    model = SubscriptionItem
    extra = 0
    fields = ("price", "stripe_subscription_item_id", "quantity")
    readonly_fields = ("stripe_subscription_item_id",)
    raw_id_fields = ("price",)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "stripe_subscription_id",
        "customer",
        "status",
        "current_period_end",
        "cancel_at_period_end",
    )
    list_filter = ("status", "cancel_at_period_end")
    search_fields = (
        "stripe_subscription_id",
        "customer__stripe_customer_id",
        "customer__user__email",
    )
    readonly_fields = (
        "stripe_subscription_id",
        "current_period_start",
        "current_period_end",
        "canceled_at",
        "trial_start",
        "trial_end",
        "created_at",
        "updated_at",
    )
    raw_id_fields = ("customer",)
    inlines = (SubscriptionItemInline,)
