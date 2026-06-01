from allauth.account.admin import EmailAddressAdmin
from allauth.account.models import EmailAddress as AllauthEmailAddress
from allauth.socialaccount.admin import SocialAccountAdmin
from allauth.socialaccount.models import (
    SocialAccount as AllauthSocialAccount,
)
from allauth.socialaccount.models import (
    SocialApp,
    SocialToken,
)
from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group as DjangoGroup
from django.http import Http404
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.authentication.models import (
    CustomUser,
    EmailAddress,
    Group,
    SocialAccount,
)
from apps.payments.exceptions import MetricNotAdjustable, MetricNotResettable
from apps.payments.forms import LimitOverrideForm, QuotaResetForm, UsageCountForm
from apps.payments.models import StripeCustomer, Subscription
from apps.payments.registry import QuotaRegistry
from apps.payments.services import (
    QuotaService,
    UserPlanLimitOverrideService,
)
from apps.payments.services.quota_service import LIVE_TOTAL_METRICS, RESETTABLE_METRICS


class CustomUserAdmin(UserAdmin):
    ordering = []
    list_display = ("email", "first_name", "last_name", "plan", "is_staff")
    list_filter = ("is_staff", "is_superuser", "is_active", "groups", "plan")
    readonly_fields = ("plan", "stripe_subscriptions")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Personal info"), {"fields": ("first_name", "last_name")}),
        (
            _("Subscription"),
            {
                "fields": (
                    "plan",
                    "stripe_subscriptions",
                ),
            },
        ),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )
    change_form_template = "admin/authentication/customuser/change_form.html"

    @admin.display(description=_("Subscriptions"))
    def stripe_subscriptions(self, obj):
        if obj.pk is None:
            return "-"
        try:
            customer = obj.stripe_customer
        except StripeCustomer.DoesNotExist:
            return _("No Stripe customer.")
        subscriptions = Subscription.objects.active(customer)
        if not subscriptions:
            return _("No active Stripe subscriptions.")
        rows = []
        for sub in subscriptions:
            admin_url = reverse("admin:payments_subscription_change", args=[sub.pk])
            link = format_html(
                '<a href="{}">{}</a>', admin_url, sub.stripe_subscription_id
            )
            rows.append(format_html("<li>{}</li>", link))
        return format_html(
            "<ul style='margin:0;'>{}</ul>",
            format_html_join("", "{}", ((r,) for r in rows)),
        )

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<int:object_id>/quota/<str:metric>/reset/",
                self.admin_site.admin_view(require_POST(self.reset_quota_view)),
                name="authentication_customuser_quota_reset",
            ),
            path(
                "<int:object_id>/quota/reset-all/",
                self.admin_site.admin_view(require_POST(self.reset_all_quotas_view)),
                name="authentication_customuser_quota_reset_all",
            ),
            path(
                "<int:object_id>/quota/save-all-resets/",
                self.admin_site.admin_view(
                    require_POST(self.save_all_quota_resets_view)
                ),
                name="authentication_customuser_quota_save_all",
            ),
            path(
                "<int:object_id>/quota/<str:metric>/override/save/",
                self.admin_site.admin_view(require_POST(self.save_quota_override_view)),
                name="authentication_customuser_quota_override_save",
            ),
            path(
                "<int:object_id>/quota/<str:metric>/override/clear/",
                self.admin_site.admin_view(
                    require_POST(self.clear_quota_override_view)
                ),
                name="authentication_customuser_quota_override_clear",
            ),
            path(
                "<int:object_id>/quota/<str:metric>/usage/set/",
                self.admin_site.admin_view(require_POST(self.set_quota_usage_view)),
                name="authentication_customuser_quota_usage_set",
            ),
        ]
        return custom + urls

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra = dict(extra_context or {})
        user = self.get_object(request, object_id)
        if user is not None:
            snapshot = QuotaService.snapshot(user)
            extra["quota_snapshot"] = snapshot
            extra["quota_metric_rows"] = [
                self._quota_metric_row(user, m) for m in snapshot.metrics
            ]
            extra["quota_reset_all_url"] = reverse(
                "admin:authentication_customuser_quota_reset_all",
                args=[user.pk],
            )
            extra["quota_save_all_url"] = reverse(
                "admin:authentication_customuser_quota_save_all",
                args=[user.pk],
            )
        return super().change_view(request, object_id, form_url, extra)

    def _quota_metric_row(self, user, m):
        is_live_total = m.metric in LIVE_TOTAL_METRICS
        override_initial = (
            {
                "limit": m.limit,
                "period": m.period,
                "period_count": m.period_count,
                "expires_at": (
                    timezone.localtime(m.override_expires_at)
                    if m.override_expires_at
                    else None
                ),
            }
            if m.is_overridden
            else {"period": m.period, "period_count": m.period_count}
        )
        return {
            "metric": m,
            "resettable": m.metric in RESETTABLE_METRICS,
            "is_live_total": is_live_total,
            "reset_url": (
                reverse(
                    "admin:authentication_customuser_quota_reset",
                    args=[user.pk, m.metric],
                )
                if m.metric in RESETTABLE_METRICS
                else None
            ),
            "reset_form": QuotaResetForm(
                initial={
                    "reset_at": timezone.localtime(m.period_end)
                    if m.period_end
                    else None
                },
                auto_id=f"id_{m.metric}_%s",
                prefix=m.metric,
            ),
            "override_form": LimitOverrideForm(
                initial=override_initial,
                auto_id=f"id_{m.metric}_override_%s",
                prefix=f"{m.metric}_override",
            ),
            "override_save_url": reverse(
                "admin:authentication_customuser_quota_override_save",
                args=[user.pk, m.metric],
            ),
            "override_clear_url": reverse(
                "admin:authentication_customuser_quota_override_clear",
                args=[user.pk, m.metric],
            ),
            "usage_form": (
                None
                if is_live_total
                else UsageCountForm(
                    initial={"count": m.used},
                    auto_id=f"id_{m.metric}_usage_%s",
                    prefix=f"{m.metric}_usage",
                )
            ),
            "usage_set_url": (
                None
                if is_live_total
                else reverse(
                    "admin:authentication_customuser_quota_usage_set",
                    args=[user.pk, m.metric],
                )
            ),
        }

    def reset_quota_view(self, request, object_id, metric):
        user = self.get_object(request, object_id)
        if user is None:
            raise Http404
        try:
            QuotaService.reset_counter(user, metric)
        except MetricNotResettable as exc:
            self.message_user(request, str(exc), level=messages.ERROR)
        else:
            self.message_user(
                request,
                _("Reset %(metric)s quota for %(user)s.")
                % {"metric": metric, "user": user},
                level=messages.SUCCESS,
            )
        return redirect("admin:authentication_customuser_change", object_id)

    def reset_all_quotas_view(self, request, object_id):
        user = self.get_object(request, object_id)
        if user is None:
            raise Http404
        total = QuotaService.reset_all(user)
        self.message_user(
            request,
            _("Reset all quotas for %(user)s (%(n)d row(s) cleared).")
            % {"user": user, "n": total},
            level=messages.SUCCESS,
        )
        return redirect("admin:authentication_customuser_change", object_id)

    def save_quota_override_view(self, request, object_id, metric):
        user = self.get_object(request, object_id)
        if user is None:
            raise Http404
        if not QuotaRegistry.is_metric(metric):
            raise Http404
        form = LimitOverrideForm(request.POST, prefix=f"{metric}_override")
        if not form.is_valid():
            self.message_user(
                request,
                _(
                    "Could not save override for %(metric)s. Check the limit, period, and expiry."
                )
                % {"metric": metric},
                level=messages.ERROR,
            )
            return redirect("admin:authentication_customuser_change", object_id)
        UserPlanLimitOverrideService.apply(
            user=user,
            metric=metric,
            limit=form.cleaned_data["limit"],
            period=form.cleaned_data["period"],
            period_count=form.cleaned_data["period_count"],
            expires_at=form.cleaned_data["expires_at"],
        )
        self.message_user(
            request,
            _("Saved override for %(metric)s.") % {"metric": metric},
            level=messages.SUCCESS,
        )
        return redirect("admin:authentication_customuser_change", object_id)

    def clear_quota_override_view(self, request, object_id, metric):
        user = self.get_object(request, object_id)
        if user is None:
            raise Http404
        if not QuotaRegistry.is_metric(metric):
            raise Http404
        deleted = UserPlanLimitOverrideService.remove(user, metric)
        if deleted:
            self.message_user(
                request,
                _("Cleared override for %(metric)s.") % {"metric": metric},
                level=messages.SUCCESS,
            )
        else:
            self.message_user(
                request,
                _("No override to clear for %(metric)s.") % {"metric": metric},
                level=messages.INFO,
            )
        return redirect("admin:authentication_customuser_change", object_id)

    def set_quota_usage_view(self, request, object_id, metric):
        user = self.get_object(request, object_id)
        if user is None:
            raise Http404
        if not QuotaRegistry.is_metric(metric):
            raise Http404
        form = UsageCountForm(request.POST, prefix=f"{metric}_usage")
        if not form.is_valid():
            self.message_user(
                request,
                _("Could not set usage for %(metric)s. Enter a non-negative integer.")
                % {"metric": metric},
                level=messages.ERROR,
            )
            return redirect("admin:authentication_customuser_change", object_id)
        try:
            QuotaService.set_usage(user, metric, form.cleaned_data["count"])
        except MetricNotAdjustable as exc:
            self.message_user(request, str(exc), level=messages.ERROR)
        else:
            self.message_user(
                request,
                _("Set usage for %(metric)s.") % {"metric": metric},
                level=messages.SUCCESS,
            )
        return redirect("admin:authentication_customuser_change", object_id)

    def save_all_quota_resets_view(self, request, object_id):
        user = self.get_object(request, object_id)
        if user is None:
            raise Http404
        snapshot = QuotaService.snapshot(user)
        invalid = []
        saved = 0
        for m in snapshot.metrics:
            if not m.period_end:
                continue
            form = QuotaResetForm(request.POST, prefix=m.metric)
            if not form.is_valid():
                invalid.append(str(m.metric_label))
                continue
            value = form.cleaned_data["reset_at"]
            pre_filled = m.period_end.replace(second=0, microsecond=0)
            value_trunc = (
                value.replace(second=0, microsecond=0) if value is not None else None
            )
            if value_trunc is not None and value_trunc == pre_filled:
                continue
            if value is None:
                QuotaService.remove_reset_override(user, m.metric)
            else:
                QuotaService.apply_reset_override(user, m.metric, value)
            saved += 1
        if invalid:
            self.message_user(
                request,
                _("Could not save: %(metrics)s. Please enter valid dates and times.")
                % {"metrics": ", ".join(invalid)},
                level=messages.ERROR,
            )
        else:
            self.message_user(
                request,
                _("Saved quota schedules (%(n)d metric(s) changed).") % {"n": saved},
                level=messages.SUCCESS,
            )
        return redirect("admin:authentication_customuser_change", object_id)


admin.site.register(CustomUser, CustomUserAdmin)

admin.site.unregister(DjangoGroup)
admin.site.register(Group, GroupAdmin)


def register_third_party_admins() -> None:
    from rest_framework_simplejwt.token_blacklist.models import (
        BlacklistedToken,
        OutstandingToken,
    )

    if AllauthEmailAddress in admin.site._registry:
        admin.site.unregister(AllauthEmailAddress)
    admin.site.register(EmailAddress, EmailAddressAdmin)

    for social_extra in (SocialApp, SocialToken):
        if social_extra in admin.site._registry:
            admin.site.unregister(social_extra)
    if AllauthSocialAccount in admin.site._registry:
        admin.site.unregister(AllauthSocialAccount)
    admin.site.register(SocialAccount, SocialAccountAdmin)

    for token_model in (OutstandingToken, BlacklistedToken):
        if token_model in admin.site._registry:
            admin.site.unregister(token_model)
