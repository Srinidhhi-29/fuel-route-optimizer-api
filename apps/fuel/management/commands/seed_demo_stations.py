"""Seed deterministic geocoded stations for local API demos."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.fuel.models import FuelStation


DEMO_STATIONS = [
    {
        "opis_id": 900001,
        "name": "Demo I-10 Travel Center Quartzsite",
        "address": "I-10 Exit 17",
        "city": "Quartzsite",
        "state": "AZ",
        "rack_id": 900,
        "retail_price": Decimal("3.4900"),
        "lat": 33.6639,
        "lon": -114.2299,
    },
    {
        "opis_id": 900002,
        "name": "Demo Blythe Fuel Plaza",
        "address": "I-10",
        "city": "Blythe",
        "state": "CA",
        "rack_id": 901,
        "retail_price": Decimal("4.0900"),
        "lat": 33.6178,
        "lon": -114.5883,
    },
    {
        "opis_id": 900003,
        "name": "Demo Indio Truck Stop",
        "address": "I-10",
        "city": "Indio",
        "state": "CA",
        "rack_id": 902,
        "retail_price": Decimal("4.2900"),
        "lat": 33.7206,
        "lon": -116.2156,
    },
    {
        "opis_id": 900004,
        "name": "Demo Barstow Fuel Center",
        "address": "I-15",
        "city": "Barstow",
        "state": "CA",
        "rack_id": 903,
        "retail_price": Decimal("3.9500"),
        "lat": 34.8958,
        "lon": -117.0173,
    },
    {
        "opis_id": 900005,
        "name": "Demo Buttonwillow Diesel",
        "address": "I-5",
        "city": "Buttonwillow",
        "state": "CA",
        "rack_id": 904,
        "retail_price": Decimal("4.0100"),
        "lat": 35.4005,
        "lon": -119.3973,
    },
    {
        "opis_id": 900006,
        "name": "Demo Kettleman City Fuel",
        "address": "I-5",
        "city": "Kettleman City",
        "state": "CA",
        "rack_id": 905,
        "retail_price": Decimal("3.8700"),
        "lat": 36.0083,
        "lon": -119.9618,
    },
    {
        "opis_id": 900007,
        "name": "Demo Gilroy Travel Plaza",
        "address": "US-101",
        "city": "Gilroy",
        "state": "CA",
        "rack_id": 906,
        "retail_price": Decimal("4.1800"),
        "lat": 37.0058,
        "lon": -121.5683,
    },
    {
        "opis_id": 900008,
        "name": "Demo Los Banos Fuel Plaza",
        "address": "CA-152",
        "city": "Los Banos",
        "state": "CA",
        "rack_id": 907,
        "retail_price": Decimal("3.9900"),
        "lat": 37.0583,
        "lon": -120.8499,
    },
]


class Command(BaseCommand):
    help = "Seed a few deterministic geocoded stations for demo routes when geocoding quota is exhausted."

    def handle(self, *args: Any, **options: Any) -> None:
        now = timezone.now()
        for station in DEMO_STATIONS:
            FuelStation.objects.update_or_create(
                opis_id=station["opis_id"],
                name=station["name"],
                address=station["address"],
                city=station["city"],
                state=station["state"],
                retail_price=station["retail_price"],
                defaults={
                    "rack_id": station["rack_id"],
                    "location": Point(station["lon"], station["lat"], srid=4326),
                    "geocoded_at": now,
                    "geocode_quality": "demo_seed",
                },
            )

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(DEMO_STATIONS)} demo geocoded stations."))
