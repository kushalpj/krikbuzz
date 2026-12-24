"""Creates the "demo" match automatically."""
from django.db import migrations


def create_demo(apps, schema_editor):
    Match = apps.get_model("matches", "Match")
    Match.objects.get_or_create(
        id="demo",
        defaults={
            "title": "Krikbuzz Demo Cup Final",
            "team_a": "Bengaluru Blazers",
            "team_b": "Mumbai Mariners",
        },
    )


class Migration(migrations.Migration):
    dependencies = [("matches", "0001_initial")]
    operations = [migrations.RunPython(create_demo, migrations.RunPython.noop)]
