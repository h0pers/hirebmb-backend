from django.db import migrations


def create_homepage(apps, schema_editor):
    from django.contrib.contenttypes.models import ContentType

    from wagtail.models import Page, Site

    from apps.cms.models import HomePage

    # Remove only Wagtail's default plain Page instance (the "Welcome" page).
    # Filtering by content type ensures custom page subclasses are never touched.
    wagtail_ct = ContentType.objects.get_for_model(Page)
    Page.objects.filter(depth=2, content_type=wagtail_ct).delete()

    root_page = Page.objects.get(depth=1)

    home_page = HomePage(title="hirebmb", slug="home", live=True)
    root_page.add_child(instance=home_page)

    Site.objects.filter(is_default_site=True).update(root_page=home_page)


def delete_homepage(apps, schema_editor):
    from apps.cms.models import HomePage

    HomePage.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("cms", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_homepage, delete_homepage),
    ]
