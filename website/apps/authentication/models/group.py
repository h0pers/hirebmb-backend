from django.contrib.auth.models import Group as DjangoGroup
from django.utils.translation import gettext_lazy as _


class Group(DjangoGroup):
    class Meta:
        proxy = True
        app_label = "authentication"
        verbose_name = _("group")
        verbose_name_plural = _("groups")
