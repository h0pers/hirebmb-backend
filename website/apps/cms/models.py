from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page

from apps.core.contexts import analytics_context
from apps.payments.contexts import active_products


class HomePage(Page):
    max_count = 1
    subpage_types = ["cms.LegalPage"]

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
