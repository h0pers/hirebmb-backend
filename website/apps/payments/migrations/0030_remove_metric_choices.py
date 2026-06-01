import apps.payments.registry
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0029_add_user_plan_lock"),
    ]

    operations = [
        migrations.AlterField(
            model_name="planlimit",
            name="metric",
            field=models.CharField(
                choices=apps.payments.registry.QuotaRegistry.choices,
                max_length=64,
            ),
        ),
        migrations.AlterField(
            model_name="userplanlimitoverride",
            name="metric",
            field=models.CharField(
                choices=apps.payments.registry.QuotaRegistry.choices,
                max_length=64,
            ),
        ),
        migrations.AlterField(
            model_name="userquotareset",
            name="metric",
            field=models.CharField(
                choices=apps.payments.registry.QuotaRegistry.choices,
                max_length=64,
            ),
        ),
        migrations.AlterField(
            model_name="usagecounter",
            name="metric",
            field=models.CharField(
                choices=apps.payments.registry.QuotaRegistry.choices,
                max_length=64,
            ),
        ),
    ]
