from django.db import migrations, models
from django.db.models import Q


def mark_latest_active(apps, schema_editor):
    Signoff = apps.get_model("food", "FoodCriteriaSignoff")
    Signoff.objects.all().update(is_active=False)
    latest = Signoff.objects.filter(revoked_at__isnull=True).order_by("-id").first()
    if latest is not None:
        Signoff.objects.filter(pk=latest.pk).update(is_active=True)


def clear_active(apps, schema_editor):
    apps.get_model("food", "FoodCriteriaSignoff").objects.all().update(is_active=False)


class Migration(migrations.Migration):
    dependencies = [("food", "0008_foodcriteriasignoff")]

    operations = [
        migrations.AddField(
            model_name="foodcriteriasignoff",
            name="is_active",
            field=models.BooleanField(db_index=True, default=False),
        ),
        migrations.RunPython(mark_latest_active, clear_active),
        migrations.AddConstraint(
            model_name="foodcriteriasignoff",
            constraint=models.UniqueConstraint(
                condition=Q(is_active=True),
                fields=("is_active",),
                name="food_one_active_criteria_signoff",
            ),
        ),
    ]
