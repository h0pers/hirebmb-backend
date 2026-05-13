from decimal import Decimal

import djmoney.models.fields
from django.db import migrations


def backfill_amount(apps, schema_editor):
    Price = apps.get_model("payments", "Price")
    for price in Price.objects.all():
        price.amount = Decimal(price.unit_amount) / Decimal(100)
        price.amount_currency = (price.currency or "usd").upper()
        price.save(update_fields=["amount", "amount_currency"])


def reverse_backfill(apps, schema_editor):
    Price = apps.get_model("payments", "Price")
    for price in Price.objects.all():
        price.unit_amount = int(price.amount * 100)
        price.currency = (price.amount_currency or "USD").lower()
        price.save(update_fields=["unit_amount", "currency"])


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0010_add_parse_cv_permission"),
    ]

    operations = [
        migrations.AddField(
            model_name="price",
            name="amount_currency",
            field=djmoney.models.fields.CurrencyField(
                default="USD",
                editable=False,
                max_length=3,
            ),
        ),
        migrations.AddField(
            model_name="price",
            name="amount",
            field=djmoney.models.fields.MoneyField(
                decimal_places=2,
                default_currency="USD",
                help_text="Price amount and currency",
                max_digits=12,
                null=True,
            ),
        ),
        migrations.RunPython(backfill_amount, reverse_backfill),
        migrations.AlterField(
            model_name="price",
            name="amount",
            field=djmoney.models.fields.MoneyField(
                decimal_places=2,
                default_currency="USD",
                help_text="Price amount and currency",
                max_digits=12,
            ),
        ),
        migrations.RemoveField(
            model_name="price",
            name="unit_amount",
        ),
        migrations.RemoveField(
            model_name="price",
            name="currency",
        ),
    ]
