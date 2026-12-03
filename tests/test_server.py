import httpx
import pytest
import respx

from pm25_mcp import server

GEO = {"results": [{"name": "Chiang Mai", "country": "Thailand", "latitude": 18.79, "longitude": 98.98}]}


def air(pm25, hourly=None):
    body = {
        "current_units": {"pm2_5": "μg/m³"},
        "current": {"time": "2026-12-03T10:00", "pm2_5": pm25, "pm10": 40.0, "us_aqi": 90},
    }
    if hourly:
        body["hourly"] = {"time": [t for t, _ in hourly], "pm2_5": [v for _, v in hourly]}
    return body


@pytest.mark.parametrize(
    "value,level",
    [(None, "unknown"), (0, "very good"), (15.0, "very good"), (15.1, "good"),
     (37.5, "moderate"), (75.0, "unhealthy for some"), (200, "unhealthy")],
)
def test_classify_band_edges(value, level):
    assert server.classify(value)["level"] == level


@respx.mock
async def test_current_by_place():
    respx.get(server.GEOCODE_URL).mock(return_value=httpx.Response(200, json=GEO))
    respx.get(server.AIR_URL).mock(return_value=httpx.Response(200, json=air(52.3)))
    out = await server.current_pm25(place="Chiang Mai")
    assert out["location"]["name"] == "Chiang Mai"
    assert out["pm2_5"] == 52.3
    assert out["level"] == "unhealthy for some"


@respx.mock
async def test_current_by_coordinates_skips_geocoding():
    geo = respx.get(server.GEOCODE_URL)
    respx.get(server.AIR_URL).mock(return_value=httpx.Response(200, json=air(10)))
    out = await server.current_pm25(latitude=13.75, longitude=100.5)
    assert not geo.called
    assert out["level"] == "very good"


async def test_current_needs_place_or_coords():
    with pytest.raises(ValueError):
        await server.current_pm25(latitude=13.75)


@respx.mock
async def test_unknown_place():
    respx.get(server.GEOCODE_URL).mock(return_value=httpx.Response(200, json={}))
    with pytest.raises(ValueError, match="Place not found"):
        await server.current_pm25(place="Atlantis")


@respx.mock
async def test_forecast_best_and_worst_ignores_missing():
    respx.get(server.GEOCODE_URL).mock(return_value=httpx.Response(200, json=GEO))
    hourly = [("t1", 30.0), ("t2", None), ("t3", 12.0), ("t4", 80.0)]
    respx.get(server.AIR_URL).mock(return_value=httpx.Response(200, json=air(30, hourly)))
    out = await server.forecast_pm25(place="Chiang Mai", hours=4)
    assert len(out["hours"]) == 3
    assert out["best_hour"]["time"] == "t3"
    assert out["worst_hour"]["level"] == "unhealthy"


@respx.mock
async def test_forecast_hours_clamped():
    respx.get(server.GEOCODE_URL).mock(return_value=httpx.Response(200, json=GEO))
    route = respx.get(server.AIR_URL).mock(return_value=httpx.Response(200, json=air(30, [("t", 1.0)])))
    await server.forecast_pm25(place="x", hours=999)
    assert route.calls.last.request.url.params["forecast_hours"] == "120"


@respx.mock
async def test_compare_ranks_and_collects_errors():
    def geocode(request):
        name = request.url.params["name"]
        if name == "Nowhere":
            return httpx.Response(200, json={})
        lat = {"Bangkok": 13.75, "Chiang Mai": 18.79}[name]
        return httpx.Response(200, json={"results": [{"name": name, "country": "Thailand",
                                                      "latitude": lat, "longitude": 100.0}]})

    def airq(request):
        lat = float(request.url.params["latitude"])
        return httpx.Response(200, json=air(60.0 if lat > 15 else 20.0))

    respx.get(server.GEOCODE_URL).mock(side_effect=geocode)
    respx.get(server.AIR_URL).mock(side_effect=airq)
    out = await server.compare_pm25(["Chiang Mai", "Bangkok", "Nowhere"])
    assert [r["place"] for r in out["ranking"]] == ["Bangkok", "Chiang Mai"]
    assert out["errors"][0]["place"] == "Nowhere"


async def test_tools_registered():
    names = {t.name for t in await server.mcp.list_tools()}
    assert names == {"current_pm25", "forecast_pm25", "compare_pm25"}
