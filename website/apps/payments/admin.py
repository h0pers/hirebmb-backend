from django.contrib import admin

from apps.payments.models import (
    Price,
    Product,
    StripeCustomer,
    Subscription,
    SubscriptionItem,
)


@admin.register(StripeCustomer)
class StripeCustomerAdmin(admin.ModelAdmin):
    pass


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    pass


@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    pass


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    pass


@admin.register(SubscriptionItem)
class SubscriptionItemAdmin(admin.ModelAdmin):
    pass
