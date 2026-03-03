from django.contrib import admin

from apps.tracker.models import (
    Achievement,
    AchievementDocument,
    AchievementLink,
    AnalyticsReport,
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


@admin.register(AnalyticsReport)
class AnalyticsReportAdmin(admin.ModelAdmin):
    pass
