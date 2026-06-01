from allauth.account.models import EmailAddress as AllauthEmailAddress
from django.utils.translation import gettext_lazy as _


class EmailAddress(AllauthEmailAddress):
    class Meta:
        proxy = True
        app_label = "authentication"
        verbose_name = _("email address")
        verbose_name_plural = _("email addresses")
