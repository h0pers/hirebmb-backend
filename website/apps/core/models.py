from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector
from django.contrib.sites.models import Site as DjangoSite
from django.db import models
from django.utils.translation import gettext_lazy as _


class ActivatableModel(models.Model):
    """Abstract base adding a boolean `is_active` flag."""

    is_active = models.BooleanField(default=True, verbose_name=_("Active"))

    class Meta:
        ordering = ["-is_active"]
        abstract = True


class TimestampModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        abstract = True


class DescriptiveModel(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    class Meta:
        abstract = True
        indexes = [
            GinIndex(
                SearchVector("name", "description", config="simple"),
                name="%(class)s_des_gin",
            ),
            GinIndex(
                name="%(class)s_name_trgm_gin",
                fields=["name"],
                opclasses=["gin_trgm_ops"],
            ),
        ]

    def __str__(self):
        return self.name


class Site(DjangoSite):
    class Meta:
        proxy = True
        app_label = "core"
        verbose_name = _("site")
        verbose_name_plural = _("sites")
