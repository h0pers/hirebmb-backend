from datetime import timedelta

import pytest
from django.utils import timezone

from apps.payments.forms import LimitOverrideForm, QuotaResetForm, UsageCountForm
from apps.payments.models import QuotaLimit

pytestmark = pytest.mark.django_db


def _split_datetime_data(field, dt):
    return {
        f"{field}_0": dt.date().isoformat(),
        f"{field}_1": dt.strftime("%H:%M:%S"),
    }


class TestQuotaResetForm:
    def test_empty_is_valid(self):
        form = QuotaResetForm(data={})
        assert form.is_valid()
        assert form.cleaned_data["reset_at"] is None

    def test_naive_converted_to_aware(self):
        future = timezone.now() + timedelta(days=1)
        form = QuotaResetForm(data=_split_datetime_data("reset_at", future))
        assert form.is_valid()
        cleaned = form.cleaned_data["reset_at"]
        assert timezone.is_aware(cleaned)


class TestLimitOverrideForm:
    def _base_data(self, **overrides):
        future = timezone.now() + timedelta(days=30)
        data = {
            "limit": 50,
            "period": QuotaLimit.Period.MONTH,
            "period_count": 1,
            **_split_datetime_data("expires_at", future),
        }
        data.update(overrides)
        return data

    def test_valid(self):
        form = LimitOverrideForm(data=self._base_data())
        assert form.is_valid(), form.errors

    def test_expires_at_optional(self):
        form = LimitOverrideForm(
            data={
                "limit": 50,
                "period": QuotaLimit.Period.MONTH,
                "period_count": 1,
            }
        )
        assert form.is_valid(), form.errors
        assert form.cleaned_data["expires_at"] is None

    def test_rejects_past_expires_at(self):
        past = timezone.now() - timedelta(days=1)
        form = LimitOverrideForm(
            data=self._base_data(**_split_datetime_data("expires_at", past))
        )
        assert not form.is_valid()
        assert "expires_at" in form.errors

    def test_allows_unchanged_past_expires_at(self):
        past = timezone.now() - timedelta(days=1)
        form = LimitOverrideForm(
            data=self._base_data(**_split_datetime_data("expires_at", past)),
            initial={"expires_at": past},
        )
        assert form.is_valid(), form.errors

    def test_rejects_changed_past_expires_at(self):
        original_past = timezone.now() - timedelta(days=30)
        new_past = timezone.now() - timedelta(days=1)
        form = LimitOverrideForm(
            data=self._base_data(**_split_datetime_data("expires_at", new_past)),
            initial={"expires_at": original_past},
        )
        assert not form.is_valid()
        assert "expires_at" in form.errors

    def test_rejects_total_with_period_count_not_one(self):
        form = LimitOverrideForm(
            data=self._base_data(period=QuotaLimit.Period.TOTAL, period_count=3)
        )
        assert not form.is_valid()
        assert "period_count" in form.errors

    def test_allows_total_with_period_count_one(self):
        form = LimitOverrideForm(
            data={
                "limit": 50,
                "period": QuotaLimit.Period.TOTAL,
                "period_count": 1,
            }
        )
        assert form.is_valid(), form.errors

    def test_rejects_negative_limit(self):
        form = LimitOverrideForm(data=self._base_data(limit=-1))
        assert not form.is_valid()
        assert "limit" in form.errors

    def test_rejects_zero_period_count(self):
        form = LimitOverrideForm(data=self._base_data(period_count=0))
        assert not form.is_valid()
        assert "period_count" in form.errors


class TestUsageCountForm:
    def test_valid(self):
        form = UsageCountForm(data={"count": 5})
        assert form.is_valid()

    def test_zero_valid(self):
        form = UsageCountForm(data={"count": 0})
        assert form.is_valid()

    def test_rejects_negative(self):
        form = UsageCountForm(data={"count": -1})
        assert not form.is_valid()
