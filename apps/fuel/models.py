"""Fuel station persistence models."""

from __future__ import annotations

from django.contrib.gis.db import models as gis_models
from django.db import models


class FuelStation(models.Model):
    """Retail fuel station enriched with a geospatial point."""

    opis_id = models.PositiveIntegerField(db_index=True)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=120, db_index=True)
    state = models.CharField(max_length=2, db_index=True)
    rack_id = models.PositiveIntegerField(null=True, blank=True)
    retail_price = models.DecimalField(max_digits=7, decimal_places=4, db_index=True)
    location = gis_models.PointField(geography=True, srid=4326, spatial_index=True, null=True, blank=True)
    geocoded_at = models.DateTimeField(null=True, blank=True)
    geocode_quality = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["state", "city"]),
            models.Index(fields=["retail_price"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["opis_id", "name", "address", "city", "state", "retail_price"],
                name="uniq_station_price_observation",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.city}, {self.state})"
