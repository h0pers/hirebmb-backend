from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from wagtail.models import Page, Site

from apps.cms.models import HomePage, LegalPage


class Command(BaseCommand):
    help = "Create default CMS pages if they don't exist."

    def handle(self, *args, **options):
        self._ensure_homepage()
        self._ensure_legal_page("Terms & Conditions", "terms-and-conditions")
        self._ensure_legal_page("Privacy Policy", "privacy-policy")
        self._ensure_legal_page("Cookie Policy", "cookie-policy")
        self.stdout.write(self.style.SUCCESS("CMS pages loaded."))

    def _ensure_homepage(self):
        if HomePage.objects.exists():
            return

        root_page = Page.objects.get(depth=1)

        Site.objects.filter(is_default_site=True).update(root_page=root_page)

        wagtail_ct = ContentType.objects.get_for_model(Page)
        Page.objects.filter(depth=2, content_type=wagtail_ct).delete()
        root_page.refresh_from_db()

        home_page = HomePage(title="hirebmb", slug="home", live=True)
        root_page.add_child(instance=home_page)

        Site.objects.filter(is_default_site=True).update(root_page=home_page)

    def _ensure_legal_page(self, title, slug):
        if LegalPage.objects.filter(slug=slug).exists():
            return

        home_page = HomePage.objects.get()
        home_page.add_child(
            instance=LegalPage(title=title, slug=slug, live=True, body="")
        )
