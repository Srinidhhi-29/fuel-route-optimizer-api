"""Clear station coordinates that are outside their declared state."""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand

from apps.fuel.models import FuelStation
from services.state_bounds import coordinate_in_state


class Command(BaseCommand):
    help = "Remove likely-bad geocodes where station coordinates are outside the station state."

    def handle(self, *args: Any, **options: Any) -> None:
        cleared = 0
        for station in FuelStation.objects.exclude(location__isnull=True).only("id", "state", "location"):
            latitude = station.location.y
            longitude = station.location.x
            if coordinate_in_state(latitude, longitude, station.state):
                continue

            FuelStation.objects.filter(id=station.id).update(
                location=None,
                geocoded_at=None,
                geocode_quality="rejected_state_mismatch",
            )
            cleared += 1

        self.stdout.write(self.style.SUCCESS(f"Cleared {cleared} bad geocodes."))
