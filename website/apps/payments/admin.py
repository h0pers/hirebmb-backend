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
    pass


@admin.register(Feature)
class FeatureAdmin(admin.ModelAdmin):
    list_display = ("text",)


class ProductFeatureInline(OrderedTabularInline):
    model = ProductFeature
    fields = ("feature", "is_included", "order", "move_up_down_links")
    readonly_fields = ("order", "move_up_down_links")
    ordering = ("order",)
    extra = 1


@admin.register(Product)
class ProductAdmin(OrderedInlineModelAdminMixin, OrderedModelAdmin):
    list_display = ("name", "is_active", "is_popular", "move_up_down_links")
    inlines = (ProductFeatureInline,)


@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    pass


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    pass


@admin.register(SubscriptionItem)
class SubscriptionItemAdmin(admin.ModelAdmin):
    pass
