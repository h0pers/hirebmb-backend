from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector
from django.db import models
from django.utils.html import strip_tags
from django_ckeditor_5.fields import CKEditor5Field


class TimestampModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        abstract = True


class DescriptiveModel(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(editable=False)
    description_html = CKEditor5Field(blank=True, config_name="extends")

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

    def save(self, *args, **kwargs):
        self.description = strip_tags(self.description_html)
        super().save(*args, **kwargs)
