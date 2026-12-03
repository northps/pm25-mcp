"""PM2.5 MCP server.

Lets an AI assistant look up current and forecast PM2.5 for any place,
using the free Open-Meteo Air Quality and Geocoding APIs (no API key).
"""

from __future__ import annotations

import httpx
from mcp.server.mcpserver import MCPServer

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TIMEOUT = 10.0

mcp = MCPServer("pm25")

# Thailand PCD PM2.5 bands (24h average, µg/m³), revised 2023.
# Upper bound inclusive -> (level, advice)
THAI_BANDS: list[tuple[float, str, str]] = [
    (15.0, "very good", "Air is clean. Outdoor activity is fine."),
    (25.0, "good", "Outdoor activity is fine."),
    (37.5, "moderate", "Sensitive groups should limit long outdoor exertion."),
    (75.0, "unhealthy for some", "Reduce outdoor exercise; sensitive groups wear a mask."),
    (float("inf"), "unhealthy", "Avoid outdoor activity; wear an N95 mask outside."),
]


def classify(pm25: float | None) -> dict:
    """Map a PM2.5 value to a Thai-standard level and advice."""
    if pm25 is None:
        return {"level": "unknown", "advice": "No data for this location/time."}
    for upper, level, advice in THAI_BANDS:
        if pm25 <= upper:
            return {"level": level, "advice": advice}
    raise AssertionError("unreachable")


async def _geocode(client: httpx.AsyncClient, place: str) -> dict:
    r = await client.get(GEOCODE_URL, params={"name": place, "count": 1})
    r.raise_for_status()
    results = r.json().get("results") or []
    if not results:
        raise ValueError(f"Place not found: {place!r}")
    top = results[0]
    return {
        "name": top["name"],
        "country": top.get("country"),
        "latitude": top["latitude"],
        "longitude": top["longitude"],
    }


async def _air(client: httpx.AsyncClient, lat: float, lon: float, forecast_hours: int = 0) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "pm2_5,pm10,us_aqi",
        "timezone": "auto",
    }
    if forecast_hours:
        params["hourly"] = "pm2_5"
        params["forecast_hours"] = forecast_hours
    r = await client.get(AIR_URL, params=params)
    r.raise_for_status()
    return r.json()


async def _resolve(client: httpx.AsyncClient, place: str | None, lat: float | None, lon: float | None) -> dict:
    if place:
        return await _geocode(client, place)
    if lat is None or lon is None:
        raise ValueError("Give either a place name or both latitude and longitude.")
    return {"name": f"{lat:.4f},{lon:.4f}", "country": None, "latitude": lat, "longitude": lon}


@mcp.tool()
async def current_pm25(place: str | None = None, latitude: float | None = None, longitude: float | None = None) -> dict:
    """Current PM2.5, PM10 and US AQI for a place name (e.g. "Chiang Mai") or coordinates.

    Returns the values plus a Thai-standard level and plain-language advice.
    """
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        loc = await _resolve(client, place, latitude, longitude)
        data = await _air(client, loc["latitude"], loc["longitude"])
    cur = data.get("current", {})
    pm25 = cur.get("pm2_5")
    return {
        "location": loc,
        "time": cur.get("time"),
        "pm2_5": pm25,
        "pm10": cur.get("pm10"),
        "us_aqi": cur.get("us_aqi"),
        "unit": data.get("current_units", {}).get("pm2_5", "μg/m³"),
        **classify(pm25),
    }


@mcp.tool()
async def forecast_pm25(place: str | None = None, latitude: float | None = None,
                        longitude: float | None = None, hours: int = 24) -> dict:
    """Hourly PM2.5 forecast (1-120 hours) with the best and worst hour, to help plan outdoor activity."""
    hours = max(1, min(int(hours), 120))
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        loc = await _resolve(client, place, latitude, longitude)
        data = await _air(client, loc["latitude"], loc["longitude"], forecast_hours=hours)
    hourly = data.get("hourly", {})
    points = [
        {"time": t, "pm2_5": v}
        for t, v in zip(hourly.get("time", []), hourly.get("pm2_5", []))
        if v is not None
    ]
    if not points:
        return {"location": loc, "hours": [], "note": "No forecast data available."}
    best = min(points, key=lambda p: p["pm2_5"])
    worst = max(points, key=lambda p: p["pm2_5"])
    return {
        "location": loc,
        "hours": points,
        "best_hour": {**best, **classify(best["pm2_5"])},
        "worst_hour": {**worst, **classify(worst["pm2_5"])},
    }


@mcp.tool()
async def compare_pm25(places: list[str]) -> dict:
    """Compare current PM2.5 across several places (max 10), cleanest first."""
    if not places:
        raise ValueError("Give at least one place.")
    rows, errors = [], []
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        for place in places[:10]:
            try:
                loc = await _geocode(client, place)
                pm25 = (await _air(client, loc["latitude"], loc["longitude"])).get("current", {}).get("pm2_5")
                rows.append({"place": loc["name"], "country": loc["country"], "pm2_5": pm25, **classify(pm25)})
            except (ValueError, httpx.HTTPError) as e:
                errors.append({"place": place, "error": str(e)})
    rows.sort(key=lambda r: (r["pm2_5"] is None, r["pm2_5"] or 0))
    return {"ranking": rows, "errors": errors}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
