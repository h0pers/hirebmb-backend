from django.db import migrations


def create_legal_pages(apps, schema_editor):
    from apps.cms.models import HomePage, LegalPage

    home_page = HomePage.objects.get()

    terms = LegalPage(
        title="Terms & Conditions",
        slug="terms-and-conditions",
        live=True,
        body="",
    )
    home_page.add_child(instance=terms)


def delete_legal_pages(apps, schema_editor):
    from apps.cms.models import LegalPage

    LegalPage.objects.filter(slug="terms-and-conditions").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("cms", "0002_create_homepage"),
    ]

    operations = [
        migrations.RunPython(create_legal_pages, delete_legal_pages),
    ]
