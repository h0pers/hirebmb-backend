import django.core.validators
from django.db import migrations, models


def month_to_billing_cycle(apps, schema_editor):
    PlanLimit = apps.get_model("payments", "PlanLimit")
    PlanLimit.objects.filter(period="month").update(period="billing_cycle")


def billing_cycle_to_month(apps, schema_editor):
    PlanLimit = apps.get_model("payments", "PlanLimit")
    PlanLimit.objects.filter(period="billing_cycle").update(period="month")


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0022_alter_planlimit_options_alter_price_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="planlimit",
            name="period_count",
            field=models.PositiveSmallIntegerField(
                default=1,
                help_text="Multiplier on `period`. Must be 1 for BILLING_CYCLE and TOTAL.",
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
                    ("billing_cycle", "Billing cycle"),
                    ("total", "Total (lifetime cap, no reset)"),
                    ("month", "Month (billing cycle when subscribed)"),
                ],
                default="billing_cycle",
                max_length=16,
            ),
        ),
        migrations.RunPython(month_to_billing_cycle, billing_cycle_to_month),
        migrations.AlterField(
            model_name="planlimit",
            name="period",
            field=models.CharField(
                choices=[
                    ("hour", "Hour"),
                    ("day", "Day"),
                    ("week", "Week"),
                    ("billing_cycle", "Billing cycle"),
                    ("total", "Total (lifetime cap, no reset)"),
                ],
                default="billing_cycle",
                max_length=16,
            ),
        ),
        migrations.AlterField(
            model_name="planlimit",
            name="limit",
            field=models.PositiveIntegerField(
                help_text="Omit the row entirely for unlimited.",
            ),
        ),
    ]