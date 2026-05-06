from django.contrib import admin

from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    Report,
)


class AchievementDocumentInline(admin.TabularInline):
    model = AchievementDocument


class AchievementLinkInline(admin.TabularInline):
    model = AchievementLink


@admin.register(AchievementDocument)
class AchievementDocumentAdmin(admin.ModelAdmin):
    pass


@admin.register(AchievementLink)
class AchievementLinkAdmin(admin.ModelAdmin):
    pass


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    inlines = (AchievementLinkInline, AchievementDocumentInline)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "user",
        "status",
        "period_start",
        "period_end",
        "created_at",
    )
    list_filter = ("status",)
    readonly_fields = ("id", "snapshot", "pdf_file", "created_at", "updated_at")
