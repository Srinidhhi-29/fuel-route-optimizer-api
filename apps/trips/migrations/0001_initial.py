# Generated for the assessment project.

from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="TripQuote",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("origin_label", models.CharField(max_length=255)),
                ("destination_label", models.CharField(max_length=255)),
                ("distance_miles", models.DecimalField(decimal_places=2, max_digits=9)),
                ("estimated_fuel_gallons", models.DecimalField(decimal_places=2, max_digits=9)),
                ("estimated_total_fuel_cost", models.DecimalField(decimal_places=2, max_digits=10)),
                ("stop_count", models.PositiveIntegerField(default=0)),
                ("route_cache_key", models.CharField(db_index=True, max_length=128)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
