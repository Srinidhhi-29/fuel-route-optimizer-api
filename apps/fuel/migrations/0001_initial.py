# Generated for the assessment project.

from django.contrib.gis.db import models as gis_models
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="FuelStation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("opis_id", models.PositiveIntegerField(db_index=True)),
                ("name", models.CharField(max_length=255)),
                ("address", models.CharField(max_length=255)),
                ("city", models.CharField(db_index=True, max_length=120)),
                ("state", models.CharField(db_index=True, max_length=2)),
                ("rack_id", models.PositiveIntegerField(blank=True, null=True)),
                ("retail_price", models.DecimalField(db_index=True, decimal_places=4, max_digits=7)),
                ("location", gis_models.PointField(blank=True, geography=True, null=True, spatial_index=True, srid=4326)),
                ("geocoded_at", models.DateTimeField(blank=True, null=True)),
                ("geocode_quality", models.CharField(blank=True, max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.AddIndex(model_name="fuelstation", index=models.Index(fields=["state", "city"], name="fuel_fuelst_state_51dc82_idx")),
        migrations.AddIndex(model_name="fuelstation", index=models.Index(fields=["retail_price"], name="fuel_fuelst_retail__49b6e9_idx")),
        migrations.AddConstraint(
            model_name="fuelstation",
            constraint=models.UniqueConstraint(
                fields=("opis_id", "name", "address", "city", "state", "retail_price"),
                name="uniq_station_price_observation",
            ),
        ),
    ]
