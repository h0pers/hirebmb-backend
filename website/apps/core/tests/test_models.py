from datetime import timedelta

import pytest
from django.contrib.sites.models import Site as DjangoSite
from django.utils import timezone

from apps.core.models import (
    ActivatableModel,
    DescriptiveModel,
    Site,
    TimestampModel,
)
from apps.tracker.factories import AchievementFactory
from apps.tracker.models import Achievement

pytestmark = pytest.mark.django_db


def test_activatable_is_abstract():
    assert ActivatableModel._meta.abstract is True


def test_timestamp_is_abstract():
    assert TimestampModel._meta.abstract is True


def test_descriptive_is_abstract():
    assert DescriptiveModel._meta.abstract is True


def test_activatable_default_is_active():
    field = ActivatableModel._meta.get_field("is_active")
    assert field.default is True


def test_timestamp_fields_set_on_create():
    before = timezone.now() - timedelta(seconds=1)
    ach = AchievementFactory()
    after = timezone.now() + timedelta(seconds=1)
    assert before <= ach.created_at <= after
    assert before <= ach.updated_at <= after


def test_timestamp_updated_at_changes_on_save():
    ach = AchievementFactory()
    old_updated = ach.updated_at
    ach.name = "Edited"
    ach.save()
    ach.refresh_from_db()
    assert ach.updated_at > old_updated


def test_descriptive_str_returns_name():
    ach = AchievementFactory(name="My win")
    assert str(ach) == "My win"


def test_descriptive_indexes_named_per_class():
    index_names = {i.name for i in Achievement._meta.indexes}
    assert "achievement_des_gin" in index_names
    assert "achievement_name_trgm_gin" in index_names


def test_site_is_proxy_of_django_site():
    assert Site._meta.proxy is True
    assert issubclass(Site, DjangoSite)
    assert Site._meta.app_label == "core"


def test_site_shares_db_table_with_django_site():
    assert Site._meta.db_table == DjangoSite._meta.db_table
