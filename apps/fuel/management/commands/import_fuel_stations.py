"""Import the OPIS fuel price assessment CSV."""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from apps.fuel.models import FuelStation


class Command(BaseCommand):
    help = "Import fuel station price observations from the assessment CSV."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("csv_path", type=Path)
        parser.add_argument("--truncate", action="store_true", help="Delete existing stations before import.")

    def handle(self, *args: Any, **options: Any) -> None:
        csv_path: Path = options["csv_path"]
        if options["truncate"]:
            FuelStation.objects.all().delete()

        created = 0
        updated = 0
        with csv_path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                defaults = {
                    "name": row["Truckstop Name"].strip(),
                    "address": row["Address"].strip(),
                    "city": row["City"].strip(),
                    "state": row["State"].strip(),
                    "rack_id": int(row["Rack ID"]) if row["Rack ID"] else None,
                    "retail_price": Decimal(row["Retail Price"]),
                }
                _, was_created = FuelStation.objects.update_or_create(
                    opis_id=int(row["OPIS Truckstop ID"]),
                    name=defaults["name"],
                    address=defaults["address"],
                    city=defaults["city"],
                    state=defaults["state"],
                    retail_price=defaults["retail_price"],
                    defaults=defaults,
                )
                created += int(was_created)
                updated += int(not was_created)

        self.stdout.write(self.style.SUCCESS(f"Imported {created} created, {updated} updated stations."))
