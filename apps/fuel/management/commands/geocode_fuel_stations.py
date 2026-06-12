"""Geocode imported stations that do not yet have PostGIS coordinates."""

from __future__ import annotations

import time
from typing import Any

from django.conf import settings
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandParser
from django.utils import timezone

from apps.fuel.models import FuelStation
from services.routing_service import OpenRouteServiceClient, RoutingProviderError, RoutingProviderQuotaExceeded
from services.state_bounds import coordinate_in_state


class Command(BaseCommand):
    help = "Enrich imported fuel stations with coordinates using OpenRouteService geocoding."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--limit", type=int, default=500)
        parser.add_argument("--sleep", type=float, default=1.1, help="Seconds to wait between geocoding calls.")
        parser.add_argument("--timeout", type=float, default=20.0, help="ORS request timeout in seconds.")
        parser.add_argument("--retries", type=int, default=2, help="Retries per station before marking it failed.")
        parser.add_argument(
            "--states",
            type=str,
            default="",
            help="Optional comma-separated state filter, e.g. AZ,CA,NV.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.ORS_API_KEY:
            raise RuntimeError("ORS_API_KEY is required for geocoding.")

        client = OpenRouteServiceClient(settings.ORS_API_KEY, timeout_seconds=options["timeout"])
        queryset = FuelStation.objects.filter(location__isnull=True)
        if options["states"]:
            states = [state.strip().upper() for state in options["states"].split(",") if state.strip()]
            queryset = queryset.filter(state__in=states)
        queryset = queryset.order_by("state", "city", "name")[: options["limit"]]
        updated = 0
        failed = 0
        for station in queryset:
            query = f"{station.name}, {station.address}, {station.city}, {station.state}, USA"
            lat_lon = None
            last_error = None
            for attempt in range(options["retries"] + 1):
                try:
                    lat_lon = client.geocode(query)
                    break
                except RoutingProviderQuotaExceeded as exc:
                    self.stderr.write(str(exc))
                    self.stderr.write("Stopping geocoding early. Retry after your ORS quota resets or use seed_demo_stations.")
                    self.stdout.write(self.style.WARNING(f"Geocoded {updated} stations, {failed} failed before quota exhaustion."))
                    return
                except RoutingProviderError as exc:
                    last_error = exc
                    if attempt < options["retries"]:
                        time.sleep(options["sleep"] * (attempt + 1))

            if lat_lon is None:
                failed += 1
                self.stderr.write(f"Failed {station.id}: {last_error}")
                continue

            lat, lon = lat_lon
            if not coordinate_in_state(lat, lon, station.state):
                failed += 1
                self.stderr.write(f"Rejected {station.id}: geocoder returned ({lat}, {lon}) outside {station.state}.")
                continue

            station.location = Point(lon, lat, srid=4326)
            station.geocode_quality = "ors"
            station.geocoded_at = timezone.now()
            station.save(update_fields=["location", "geocode_quality", "geocoded_at", "updated_at"])
            updated += 1
            time.sleep(options["sleep"])

        self.stdout.write(self.style.SUCCESS(f"Geocoded {updated} stations, {failed} failed."))
