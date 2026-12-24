"""The demo match is live from the start, without an admin pressing a button."""
from django.db import migrations


def go_live(apps, schema_editor):
    apps.get_model("matches", "Match").objects.filter(id="demo").update(status="live")


class Migration(migrations.Migration):
    dependencies = [("matches", "0003_remove_innings_one_innings_number_and_more")]
    operations = [migrations.RunPython(go_live, migrations.RunPython.noop)]
