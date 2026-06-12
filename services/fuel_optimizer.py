"""Fuel stop optimization service."""

from __future__ import annotations

import heapq
from decimal import Decimal, ROUND_HALF_UP

from services.station_repository import FuelStationRepository
from services.types import Coordinate, FuelPlan, StationCandidate


class FuelOptimizationError(RuntimeError):
    """Raised when a route cannot be satisfied by available stations."""


class FuelOptimizer:
    """Find a minimum-cost feasible fuel stop sequence along a route."""

    def __init__(
        self,
        station_repository: FuelStationRepository,
        max_range_miles: float,
        fuel_economy_mpg: float,
        corridor_miles: float,
    ) -> None:
        self.station_repository = station_repository
        self.max_range_miles = max_range_miles
        self.fuel_economy_mpg = fuel_economy_mpg
        self.corridor_miles = corridor_miles

    def optimize(self, coordinates: list[Coordinate], route_distance_miles: float) -> FuelPlan:
        candidates = self.station_repository.candidates_near_route(coordinates, self.corridor_miles)
        if route_distance_miles <= self.max_range_miles:
            gallons = self._money(route_distance_miles / self.fuel_economy_mpg)
            avg_price = self._average_price(candidates)
            return FuelPlan([], self._money(gallons * avg_price), gallons, self._money(gallons * avg_price))

        nodes = self._build_nodes(candidates, route_distance_miles)
        path = self._dijkstra(nodes, route_distance_miles)
        stops = [nodes[index] for index in path if nodes[index].id > 0]
        gallons = self._money(route_distance_miles / self.fuel_economy_mpg)
        optimized_cost = self._cost_for_path(nodes, path)
        naive_cost = self._naive_cost(candidates, route_distance_miles)
        return FuelPlan(stops=stops, estimated_total_cost=optimized_cost, estimated_fuel_gallons=gallons, naive_total_cost=naive_cost)

    def _build_nodes(self, candidates: list[StationCandidate], route_distance_miles: float) -> list[StationCandidate]:
        usable = [c for c in candidates if 0 < c.distance_from_start < route_distance_miles]
        if not usable:
            raise FuelOptimizationError("No geocoded fuel stations were found near the route corridor.")

        origin_price = min((c.fuel_price for c in usable if c.distance_from_start <= 25), default=self._average_price(usable))
        origin = StationCandidate(0, "Origin fuel market", "", "", "", origin_price, 0.0, 0.0, 0.0)
        destination = StationCandidate(-1, "Destination", "", "", "", Decimal("0"), 0.0, 0.0, route_distance_miles)
        deduped = self._dedupe_by_mile_and_price(usable)
        return [origin, *deduped, destination]

    def _dijkstra(self, nodes: list[StationCandidate], route_distance_miles: float) -> list[int]:
        destination_index = len(nodes) - 1
        distances = [Decimal("Infinity")] * len(nodes)
        previous: list[int | None] = [None] * len(nodes)
        distances[0] = Decimal("0")
        heap: list[tuple[float, int]] = [(0.0, 0)]

        while heap:
            _, index = heapq.heappop(heap)
            if index == destination_index:
                break

            current = nodes[index]
            for next_index in range(index + 1, len(nodes)):
                next_node = nodes[next_index]
                leg_miles = next_node.distance_from_start - current.distance_from_start
                if leg_miles <= 0:
                    continue
                if leg_miles > self.max_range_miles:
                    break
                leg_cost = Decimal(str(leg_miles / self.fuel_economy_mpg)) * current.fuel_price
                new_cost = distances[index] + leg_cost
                if new_cost < distances[next_index]:
                    distances[next_index] = new_cost
                    previous[next_index] = index
                    heapq.heappush(heap, (float(new_cost), next_index))

        if previous[destination_index] is None:
            raise FuelOptimizationError("No feasible fuel stop sequence satisfies the 500 mile vehicle range.")

        path: list[int] = []
        cursor: int | None = destination_index
        while cursor is not None:
            path.append(cursor)
            cursor = previous[cursor]
        return list(reversed(path))

    def _cost_for_path(self, nodes: list[StationCandidate], path: list[int]) -> Decimal:
        cost = Decimal("0")
        for current_index, next_index in zip(path, path[1:]):
            current = nodes[current_index]
            next_node = nodes[next_index]
            gallons = Decimal(str((next_node.distance_from_start - current.distance_from_start) / self.fuel_economy_mpg))
            cost += gallons * current.fuel_price
        return self._money(cost)

    def _naive_cost(self, candidates: list[StationCandidate], route_distance_miles: float) -> Decimal:
        if not candidates:
            return Decimal("0.00")
        target = self.max_range_miles
        stops: list[StationCandidate] = []
        while target < route_distance_miles:
            reachable = [c for c in candidates if target - 50 <= c.distance_from_start <= target + 50]
            if reachable:
                stops.append(min(reachable, key=lambda c: abs(c.distance_from_start - target)))
            target += self.max_range_miles
        price = self._average_price(stops or candidates)
        return self._money(Decimal(str(route_distance_miles / self.fuel_economy_mpg)) * price)

    def _dedupe_by_mile_and_price(self, candidates: list[StationCandidate]) -> list[StationCandidate]:
        best_by_bucket: dict[int, StationCandidate] = {}
        for candidate in candidates:
            bucket = round(candidate.distance_from_start)
            current = best_by_bucket.get(bucket)
            if current is None or candidate.fuel_price < current.fuel_price:
                best_by_bucket[bucket] = candidate
        return sorted(best_by_bucket.values(), key=lambda c: (c.distance_from_start, c.fuel_price))

    def _average_price(self, candidates: list[StationCandidate]) -> Decimal:
        if not candidates:
            return Decimal("3.50")
        return sum((c.fuel_price for c in candidates), Decimal("0")) / Decimal(len(candidates))

    def _money(self, value: Decimal | float) -> Decimal:
        decimal = value if isinstance(value, Decimal) else Decimal(str(value))
        return decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
