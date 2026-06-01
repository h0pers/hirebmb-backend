from django.contrib import admin
from django.contrib.sites.admin import SiteAdmin
from django.contrib.sites.models import Site as DjangoSite
from django_celery_beat.models import (
    ClockedSchedule,
    CrontabSchedule,
    IntervalSchedule,
    PeriodicTask,
    SolarSchedule,
)
from taggit.models import Tag as TaggitTag

from apps.core.models import Site


def register_third_party_admins() -> None:
    from wagtail.documents import get_document_model
    from wagtail.images import get_image_model

    for wagtail_model in (get_document_model(), get_image_model()):
        if wagtail_model in admin.site._registry:
            admin.site.unregister(wagtail_model)

    if DjangoSite in admin.site._registry:
        admin.site.unregister(DjangoSite)
    admin.site.register(Site, SiteAdmin)

    if TaggitTag in admin.site._registry:
        admin.site.unregister(TaggitTag)

    for beat_model in (
        PeriodicTask,
        IntervalSchedule,
        CrontabSchedule,
        SolarSchedule,
        ClockedSchedule,
    ):
        if beat_model in admin.site._registry:
            admin.site.unregister(beat_model)
