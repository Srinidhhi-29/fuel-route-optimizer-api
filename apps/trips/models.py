"""Trip request audit model."""

from __future__ import annotations

from django.db import models


class TripQuote(models.Model):
    """Stores a compact audit trail for generated trip quotes."""

    origin_label = models.CharField(max_length=255)
    destination_label = models.CharField(max_length=255)
    distance_miles = models.DecimalField(max_digits=9, decimal_places=2)
    estimated_fuel_gallons = models.DecimalField(max_digits=9, decimal_places=2)
    estimated_total_fuel_cost = models.DecimalField(max_digits=10, decimal_places=2)
    stop_count = models.PositiveIntegerField(default=0)
    route_cache_key = models.CharField(max_length=128, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
