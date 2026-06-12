# API Documentation

## `POST /api/trips/quote/`

Returns a route map, optimal fuel stops, fuel gallons, optimized cost, and naive comparison cost.

### Request Body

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

### Validation Rules

- `origin.label` and `destination.label` are required.
- `latitude` and `longitude` are optional, but must be supplied together.
- Latitude must be between `-90` and `90`.
- Longitude must be between `-180` and `180`.

### Success Response

Status: `200 OK`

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
  "fuel_stops": [],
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

### Error Responses

`400 Bad Request`: invalid request body.

`422 Unprocessable Entity`: no feasible fuel stop sequence exists within the 500 mile range.

`502 Bad Gateway`: routing or geocoding provider failure.
