from django.db import migrations


def create_privacy_policy(apps, schema_editor):
    from apps.cms.models import HomePage, LegalPage

    home_page = HomePage.objects.get()
    home_page.add_child(instance=LegalPage(title="Privacy Policy", slug="privacy-policy", live=True))


def delete_privacy_policy(apps, schema_editor):
    from apps.cms.models import LegalPage

    LegalPage.objects.filter(slug="privacy-policy").delete()


def create_cookie_policy(apps, schema_editor):
    from apps.cms.models import HomePage, LegalPage

    home_page = HomePage.objects.get()
    home_page.add_child(instance=LegalPage(title="Cookie Policy", slug="cookie-policy", live=True))


def delete_cookie_policy(apps, schema_editor):
    from apps.cms.models import LegalPage

    LegalPage.objects.filter(slug="cookie-policy").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("cms", "0004_alter_legalpage_body"),
    ]

    operations = [
        migrations.RunPython(create_privacy_policy, delete_privacy_policy),
        migrations.RunPython(create_cookie_policy, delete_cookie_policy),
    ]
