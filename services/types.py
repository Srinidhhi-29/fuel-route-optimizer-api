"""Shared service-level DTOs."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any


Coordinate = tuple[float, float]  # latitude, longitude


@dataclass(frozen=True, slots=True)
class RouteResult:
    origin: str
    destination: str
    distance_miles: float
    polyline: str
    coordinates: list[Coordinate]
    geojson: dict[str, Any]
    cache_key: str


@dataclass(frozen=True, slots=True)
class StationCandidate:
    id: int
    name: str
    address: str
    city: str
    state: str
    fuel_price: Decimal
    latitude: float
    longitude: float
    distance_from_start: float
    deviation_miles: float = 0.0


@dataclass(frozen=True, slots=True)
class FuelPlan:
    stops: list[StationCandidate]
    estimated_total_cost: Decimal
    estimated_fuel_gallons: Decimal
    naive_total_cost: Decimal
