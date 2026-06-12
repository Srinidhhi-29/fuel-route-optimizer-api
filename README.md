# Fuel Route API

Production-grade Django 5 REST API for route-aware fuel stop optimization.

## What This Demonstrates

- Django 5 + Django REST Framework API with thin views and service-layer business logic.
- PostgreSQL + PostGIS station storage with a spatial index.
- Redis route/geocode caching to minimize external provider calls.
- Route corridor station filtering before optimization.
- Dijkstra-style minimum-cost fuel stop planning under a 500 mile range constraint.
- GeoJSON output consumable by Leaflet, React Leaflet, and Mapbox.
- Dockerized local development.

## Provider Selection

Selected provider: **OpenRouteService**.

Why:

- The directions endpoint can return route geometry and summary distance in one request.
- It supports GeoJSON output directly, reducing backend transformation work.
- It has documented driving route limits up to 6,000 km for standard driving profiles, which comfortably covers most single-route US assessment cases.
- It is more production-appropriate than the public OSRM demo server, whose usage policy says it is best effort, can be blocked for excessive use, and has no quality guarantees.
- Mapbox Directions is excellent commercially, but its free tier requires Mapbox account/token setup and is less assessment-friendly when the goal is a free, easy-to-review implementation.

References:

- OpenRouteService restrictions: https://openrouteservice.org/restrictions/
- OSRM demo server usage policy: https://github.com/Project-OSRM/osrm-backend/wiki/Api-usage-policy
- Mapbox Directions API: https://docs.mapbox.com/api/navigation/directions/

## Important Data Note

The provided CSV contains station name, address, city, state, rack ID, and retail price, but it does not contain latitude/longitude. The project therefore treats coordinates as an enrichment step:

1. `import_fuel_stations` loads raw station and price data.
2. `geocode_fuel_stations` fills missing `location` values with ORS geocoding when an API key is available.
3. Runtime optimization only uses geocoded stations, which keeps responses fast and avoids per-request station geocoding.

For a real production system, I would run enrichment as an offline ETL job with confidence scoring, manual review for low-confidence matches, and geocoding provider quota protection.

## Quick Start

```bash
cp .env.example .env
# Set ORS_API_KEY in .env
docker compose up --build
```

In another shell:

```bash
docker compose exec api python manage.py migrate
docker compose exec api python manage.py import_fuel_stations data/fuel-prices-for-be-assessment.csv
docker compose exec api python manage.py geocode_fuel_stations --limit 8000
```

If ORS is slow or your network times out, run smaller batches with a longer timeout:

```bash
docker compose exec api python manage.py geocode_fuel_stations --limit 25 --timeout 30 --retries 3 --sleep 2
```

Because the CSV contains vague highway-exit addresses, occasional geocoding false positives are expected. The geocoder rejects new coordinates outside the station state, and existing bad matches can be cleared with:

```bash
docker compose exec api python manage.py clean_bad_geocodes
docker compose restart api
```

Run tests:

```bash
docker compose exec api pytest
```

## Docker Build Troubleshooting

If Docker fails during `apt-get` with `Could not resolve 'deb.debian.org'`, Docker Desktop temporarily lost DNS access while building the API image. Retry after restarting Docker Desktop:

```bash
docker compose build --no-cache api
docker compose up
```

The Dockerfile intentionally installs runtime geospatial libraries instead of the heavier `-dev` packages to keep the dependency tree smaller and reduce build failures.

## API

`POST /api/trips/quote/`

Coordinates are recommended because they preserve the single directions-call path. Address labels without coordinates are supported through cached geocoding.

```json
{
  "origin": {
    "label": "Denver, CO",
    "latitude": 39.7392,
    "longitude": -104.9903
  },
  "destination": {
    "label": "Dallas, TX",
    "latitude": 32.7767,
    "longitude": -96.7970
  }
}
```

Response:

```json
{
  "origin": "Denver, CO",
  "destination": "Dallas, TX",
  "distance_miles": 793.42,
  "estimated_fuel_gallons": "79.34",
  "estimated_total_fuel_cost": "245.81",
  "cost_comparison": {
    "naive_total_fuel_cost": "263.11",
    "estimated_savings": "17.30"
  },
  "fuel_stops": [
    {
      "name": "PILOT TRAVEL CENTER",
      "city": "Amarillo",
      "state": "TX",
      "fuel_price": "3.0100",
      "distance_from_start": 420.12,
      "latitude": 35.221,
      "longitude": -101.831
    }
  ],
  "route": {
    "polyline": "...",
    "geojson": {
      "type": "Feature",
      "geometry": {
        "type": "LineString",
        "coordinates": []
      },
      "properties": {}
    }
  }
}
```

## Architecture

```mermaid
flowchart LR
    Client["API client"] --> View["TripQuoteView"]
    View --> Serializer["DRF serializers"]
    View --> TripService["TripQuoteService"]
    TripService --> Routing["RoutingService"]
    Routing --> Redis["Redis route/geocode cache"]
    Routing --> ORS["OpenRouteService"]
    TripService --> Optimizer["FuelOptimizer"]
    Optimizer --> Stations["FuelStationRepository"]
    Stations --> MemoryIndex["Warm station cache + cKDTree"]
    Stations --> PostGIS["PostgreSQL + PostGIS"]
    TripService --> Audit["TripQuote audit table"]
```

## Sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant API as DRF API
    participant R as RoutingService
    participant Cache as Redis
    participant ORS as OpenRouteService
    participant F as FuelOptimizer
    participant S as FuelStationRepository
    participant DB as PostGIS

    C->>API: POST /api/trips/quote
    API->>API: Validate origin/destination
    API->>R: get_route(origin, destination)
    R->>Cache: route hash lookup
    alt cache hit
        Cache-->>R: route payload
    else cache miss
        R->>ORS: directions request
        ORS-->>R: geometry + distance
        R->>Cache: store route payload
    end
    API->>F: optimize(route)
    F->>S: candidates_near_route
    S->>DB: load geocoded stations on cold start
    S->>S: filter corridor + project mile markers
    F->>F: Dijkstra over feasible fuel legs
    F-->>API: fuel plan
    API-->>C: route GeoJSON + stops + cost
```

## Fuel Optimization Strategy

The algorithm is a Dijkstra variant:

1. Convert the route geometry into a measured line with cumulative mileage.
2. Query or warm-load geocoded stations.
3. Filter stations to a route corridor and project each candidate to a mile marker.
4. Create graph nodes for origin, candidate stations, and destination.
5. Add directed edges only when the next node is within 500 miles.
6. Weight each edge by `leg_miles / 10 MPG * departure_node_price`.
7. Run Dijkstra and return the lowest-cost feasible stop sequence.

Tradeoffs:

- Greedy is faster but can choose an expensive station before a much cheaper station just inside range.
- Full dynamic programming over fuel tank levels can model partial fill-ups more precisely, but it is overkill for an 8,000 station assessment dataset.
- Dijkstra over station mile markers is practical, explainable, and fast after corridor filtering.

Assumptions:

- The vehicle can safely start the trip with enough fuel purchased at the origin-market price proxy.
- Fuel prices are treated as retail diesel/gas price observations from the provided dataset.
- Route deviation cost is constrained by the corridor filter; the current response reports route mileage, not detour mileage.

## Performance Analysis

- Route provider calls are cached by a SHA-256 hash of normalized origin/destination coordinates.
- Address geocoding is cached independently for 30 days.
- Stations are loaded into process memory after enrichment and indexed with `scipy.spatial.cKDTree` when available.
- PostGIS `PointField(geography=True, spatial_index=True)` gives durable spatial indexing and supports database-side expansion later.
- Corridor filtering avoids scanning all 8,000 stations during optimization after warmup.
- Candidate list is capped to prevent pathological graph density.

Expected complexity:

- Route lookup: `O(1)` cache hit, one ORS call on cache miss.
- Station spatial lookup: `O(log n + k)` with KD-tree candidate discovery, where `k` is nearby candidates.
- Route projection: `O(k * s)` in the straightforward Shapely projection path, where `s` is route segment count.
- Optimization: worst-case `O(k² log k)` because each station can connect to later stations within range. In practice `k` is corridor-filtered and capped.

## Future Scalability

- Move station cache warmup to app startup with explicit readiness checks.
- Use PostGIS `ST_DWithin` and linear referencing for database-side corridor filtering at larger station counts.
- Add async background ETL for station geocoding and price refreshes.
- Store route geometries and candidate station sets separately for popular origin/destination corridors.
- Add a provider strategy interface for ORS, self-hosted OSRM, and Mapbox failover.
- Model fuel tank state for partial fill optimization if the assessment expands into fleet-grade route planning.
