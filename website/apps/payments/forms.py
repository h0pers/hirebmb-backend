from django import forms
from django.contrib.admin.widgets import AdminSplitDateTime
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.validators import validate_future_datetime
from apps.payments.models import QuotaLimit


class QuotaResetForm(forms.Form):
    reset_at = forms.SplitDateTimeField(
        required=False,
        widget=AdminSplitDateTime,
    )

    def clean_reset_at(self):
        value = self.cleaned_data.get("reset_at")
        if value is not None and timezone.is_naive(value):
            value = timezone.make_aware(value)
        return value


class LimitOverrideForm(forms.Form):
    limit = forms.IntegerField(min_value=0)
    period = forms.ChoiceField(choices=QuotaLimit.Period.choices)
    period_count = forms.IntegerField(min_value=1)
    expires_at = forms.SplitDateTimeField(
        required=False,
        widget=AdminSplitDateTime,
    )

    def clean_expires_at(self):
        value = self.cleaned_data.get("expires_at")
        if value is None:
            return None
        if timezone.is_naive(value):
            value = timezone.make_aware(value)
        initial = self.initial.get("expires_at")
        if initial is not None:
            initial = initial.replace(microsecond=0)
        if value != initial:
            validate_future_datetime(value)
        return value

    def clean(self):
        cleaned = super().clean()
        period = cleaned.get("period")
        period_count = cleaned.get("period_count")
        if (
            period in QuotaLimit.FIXED_COUNT_PERIODS
            and period_count is not None
            and period_count != 1
        ):
            raise ValidationError(
                {"period_count": _("Period count must be 1 for total.")}
            )
        return cleaned


class UsageCountForm(forms.Form):
    count = forms.IntegerField(min_value=0)
