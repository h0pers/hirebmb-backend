from django.db import models
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page

from apps.core.contexts import analytics_context
from apps.payments.contexts import active_products


class HomePage(Page):
    max_count = 1
    subpage_types = ["cms.LegalPage"]

    hero_video = models.ForeignKey(
        "wagtaildocs.Document",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name=_("hero background video"),
    )
    demo_video = models.ForeignKey(
        "wagtaildocs.Document",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name=_("demo section video"),
    )
    demo_video_poster = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name=_("demo video poster"),
    )

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [
                FieldPanel("hero_video"),
                FieldPanel("demo_video"),
                FieldPanel("demo_video_poster"),
            ],
            heading=_("Videos"),
        ),
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context.update(active_products(request))
        context.update(analytics_context(request))
        return context

    class Meta:
        verbose_name = _("home page")


class LegalPage(Page):
    body = RichTextField(verbose_name=_("body"), blank=True)

    content_panels = Page.content_panels + [
        FieldPanel("body"),
    ]

    parent_page_types = ["cms.HomePage"]
    subpage_types = []

    class Meta:
        verbose_name = _("legal page")
