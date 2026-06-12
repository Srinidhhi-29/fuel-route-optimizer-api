from decimal import Decimal

import pytest

from services.fuel_optimizer import FuelOptimizationError, FuelOptimizer
from services.station_repository import FuelStationRepository
from services.types import StationCandidate


def station(identifier: int, mile_hint: float, price: str) -> StationCandidate:
    lon = mile_hint / 69.0
    return StationCandidate(
        id=identifier,
        name=f"Station {identifier}",
        address="I-40",
        city="Test",
        state="OK",
        fuel_price=Decimal(price),
        latitude=0.0,
        longitude=lon,
        distance_from_start=mile_hint,
    )


def optimizer_with(stations: list[StationCandidate]) -> FuelOptimizer:
    repository = FuelStationRepository()
    repository.from_iterable(stations)
    return FuelOptimizer(repository, max_range_miles=500, fuel_economy_mpg=10, corridor_miles=5)


def test_short_trip_requires_no_fuel_stop() -> None:
    optimizer = optimizer_with([station(1, 50, "3.10")])
    result = optimizer.optimize([(0.0, 0.0), (0.0, 100 / 69.0)], 100)

    assert result.stops == []
    assert result.estimated_fuel_gallons == Decimal("10.00")


def test_long_trip_prefers_cheaper_station_sequence() -> None:
    stations = [
        station(1, 250, "4.50"),
        station(2, 480, "3.00"),
        station(3, 800, "5.00"),
        station(4, 970, "3.10"),
    ]
    result = optimizer_with(stations).optimize([(0.0, 0.0), (0.0, 1200 / 69.0)], 1200)

    assert [stop.id for stop in result.stops] == [2, 4]
    assert result.estimated_total_cost == Decimal("405.55")


def test_no_feasible_station_sequence_raises() -> None:
    stations = [station(1, 700, "3.00")]
    with pytest.raises(FuelOptimizationError):
        optimizer_with(stations).optimize([(0.0, 0.0), (0.0, 1200 / 69.0)], 1200)
