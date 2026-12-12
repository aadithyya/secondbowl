from django.db import migrations
def rename(apps, schema_editor):
    apps.get_model("food", "FoodListing").objects.filter(suitability_status="TEMPORARILY_UNAVAILABLE").update(suitability_status="UNAVAILABLE")
    apps.get_model("food", "SuitabilityReview").objects.filter(decision="TEMPORARILY_UNAVAILABLE").update(decision="UNAVAILABLE")
class Migration(migrations.Migration):
    dependencies = [("food", "0006_foodlisting_is_demo_suitabilityreview_checklist_and_more")]
    operations = [migrations.RunPython(rename, migrations.RunPython.noop)]
