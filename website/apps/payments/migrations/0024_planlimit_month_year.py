import django.core.validators
from django.db import migrations, models


def billing_cycle_to_month(apps, schema_editor):
    PlanLimit = apps.get_model("payments", "PlanLimit")
    PlanLimit.objects.filter(period="billing_cycle").update(period="month")
    PlanLimit.objects.filter(limit=0).update(limit=1)


def month_to_billing_cycle(apps, schema_editor):
    PlanLimit = apps.get_model("payments", "PlanLimit")
    PlanLimit.objects.filter(period="month").update(period="billing_cycle")


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0023_planlimit_billing_cycle_and_period_count"),
    ]

    operations = [
        migrations.RunPython(billing_cycle_to_month, month_to_billing_cycle),
        migrations.AlterField(
            model_name="planlimit",
            name="limit",
            field=models.PositiveIntegerField(
                help_text=(
                    "Omit the row for unlimited. To block a metric entirely, "
                    "remove the corresponding Permission from the Plan."
                ),
                validators=[django.core.validators.MinValueValidator(1)],
            ),
        ),
        migrations.AlterField(
            model_name="planlimit",
            name="period",
            field=models.CharField(
                choices=[
                    ("hour", "Hour"),
                    ("day", "Day"),
                    ("week", "Week"),
                    ("month", "Month"),
                    ("year", "Year"),
                    ("total", "Total (lifetime cap, no reset)"),
                ],
                default="month",
                max_length=16,
            ),
        ),
        migrations.AlterField(
            model_name="planlimit",
            name="period_count",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="Multiplier on `period`. Must be 1 for TOTAL.",
                validators=[django.core.validators.MinValueValidator(1)],
            ),
        ),
    ]
