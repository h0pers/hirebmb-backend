from django.db import migrations


RENAME_MAP = {
    "use_ai_full": "chat_with_ai",
    "parse_cv": "import_cv",
    "create_achievement_unlimited": "create_achievement",
}

NEW_PERMISSIONS = [
    ("chat_with_ai", "Can chat with AI"),
    ("create_achievement", "Can create achievements"),
    ("import_cv", "Can import CV"),
    ("create_career_event", "Can create career events"),
]

OBSOLETE_CODENAMES = [
    "use_ai_full",
    "parse_cv",
    "create_achievement_unlimited",
]

ALWAYS_GRANT = ("create_achievement", "create_career_event")


def migrate_plan_permissions(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    Plan = apps.get_model("payments", "Plan")

    ct, _ = ContentType.objects.get_or_create(
        app_label="payments", model="subscriptionfeature"
    )

    for codename, name in NEW_PERMISSIONS:
        Permission.objects.get_or_create(
            codename=codename,
            content_type=ct,
            defaults={"name": name},
        )

    for plan in Plan.objects.all():
        current = set(plan.permissions.values_list("codename", flat=True))
        next_codenames = set()

        for codename in current:
            if codename in RENAME_MAP:
                next_codenames.add(RENAME_MAP[codename])
            elif codename in OBSOLETE_CODENAMES:
                continue
            else:
                next_codenames.add(codename)

        next_codenames.update(ALWAYS_GRANT)

        new_perms = Permission.objects.filter(
            content_type=ct, codename__in=next_codenames
        )
        plan.permissions.set(new_perms)

    Permission.objects.filter(
        content_type=ct, codename__in=OBSOLETE_CODENAMES
    ).delete()


def reverse_migrate_plan_permissions(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    Plan = apps.get_model("payments", "Plan")

    ct, _ = ContentType.objects.get_or_create(
        app_label="payments", model="subscriptionfeature"
    )
    reverse_map = {new: old for old, new in RENAME_MAP.items()}

    for codename in reverse_map.values():
        label = codename.replace("_", " ").capitalize()
        Permission.objects.get_or_create(
            codename=codename,
            content_type=ct,
            defaults={"name": f"Can {label}"},
        )

    for plan in Plan.objects.all():
        current = set(plan.permissions.values_list("codename", flat=True))
        next_codenames = set()
        for codename in current:
            if codename in reverse_map:
                next_codenames.add(reverse_map[codename])
            elif codename in ALWAYS_GRANT:
                continue
            else:
                next_codenames.add(codename)
        new_perms = Permission.objects.filter(
            content_type=ct, codename__in=next_codenames
        )
        plan.permissions.set(new_perms)

    Permission.objects.filter(
        content_type=ct,
        codename__in=[new for new in RENAME_MAP.values()] + list(ALWAYS_GRANT),
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0025_userquotareset"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="subscriptionfeature",
            options={
                "default_permissions": [],
                "managed": False,
                "permissions": [
                    ("view_analytics_overview", "Can view analytics overview"),
                    ("view_analytics_timeline", "Can view analytics timeline"),
                    ("view_analytics_skills", "Can view analytics skills"),
                    ("view_analytics_portfolio", "Can view portfolio readiness"),
                    ("view_analytics_comparison", "Can view period comparison"),
                    ("view_analytics_full", "Can view all analytics"),
                    ("generate_report", "Can generate reports"),
                    ("chat_with_ai", "Can chat with AI"),
                    ("create_achievement", "Can create achievements"),
                    ("upload_documents", "Can upload achievement documents"),
                    ("import_cv", "Can import CV"),
                    ("create_career_event", "Can create career events"),
                ],
            },
        ),
        migrations.RunPython(
            migrate_plan_permissions, reverse_migrate_plan_permissions
        ),
    ]