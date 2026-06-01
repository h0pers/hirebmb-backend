from allauth.socialaccount.models import SocialAccount as AllauthSocialAccount
from django.utils.translation import gettext_lazy as _


class SocialAccount(AllauthSocialAccount):
    class Meta:
        proxy = True
        app_label = "authentication"
        verbose_name = _("social account")
        verbose_name_plural = _("social accounts")
