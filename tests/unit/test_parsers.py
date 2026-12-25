from datetime import datetime, timezone

from src.ingestion.parsers import parse_air_quality_hourly, parse_weather_hourly


def test_parse_weather_hourly_happy_path() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-25T00:00", "2026-12-25T01:00"],
            "temperature_2m": [28.5, 27.9],
            "precipitation": [0.0, 0.2],
            "wind_speed_10m": [5.4, 6.1],
            "relative_humidity_2m": [72.0, 75.0],
            "rain": [0.0, 0.2],
            "snowfall": [0.0, 0.0],
            "showers": [0.0, 0.0],
            "weather_code": [1, 61],
            "dew_point_2m": [23.0, 23.2],
            "pressure_msl": [1012.3, 1011.8],
            "cloud_cover": [25.0, 80.0],
        }
    }

    rows = parse_weather_hourly("th_bkk", payload)

    assert len(rows) == 2
    first = rows[0]
    assert first.location_id == "th_bkk"
    assert first.observed_at_utc == datetime(2026, 12, 25, 0, 0, tzinfo=timezone.utc)
    assert first.temperature_2m == 28.5
    assert first.precipitation == 0.0
    assert first.wind_speed_10m == 5.4
    assert first.relative_humidity_2m == 72.0
    assert first.rain == 0.0
    assert first.snowfall == 0.0
    assert first.showers == 0.0
    assert first.weather_code == 1
    assert first.dew_point_2m == 23.0
    assert first.pressure_msl == 1012.3
    assert first.cloud_cover == 25.0

    assert rows[1].observed_at_utc == datetime(2026, 12, 25, 1, 0, tzinfo=timezone.utc)
    assert rows[1].weather_code == 61


def test_parse_weather_hourly_handles_none_missing_and_short_arrays() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-25T00:00", "2026-12-25T01:00"],
            "temperature_2m": [None, 26.0],
            "precipitation": [0.5],  # shorter than time array
            # other keys omitted
        }
    }

    rows = parse_weather_hourly("th_cnx", payload)

    assert len(rows) == 2
    assert rows[0].temperature_2m is None
    assert rows[0].precipitation == 0.5
    assert rows[0].weather_code is None

    assert rows[1].temperature_2m == 26.0
    assert rows[1].precipitation is None
    assert rows[1].cloud_cover is None


def test_parse_weather_hourly_empty_payload() -> None:
    assert parse_weather_hourly("th_bkk", {}) == []
    assert parse_weather_hourly("th_bkk", {"hourly": {}}) == []
    assert parse_weather_hourly("th_bkk", {"hourly": {"time": []}}) == []


def test_parse_air_quality_hourly_happy_path() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-25T00:00", "2026-12-25T01:00"],
            "pm2_5": [18.4, 21.0],
            "pm10": [32.1, 35.5],
            "us_aqi": [64, 70],
            "european_aqi": [38, 42],
            "carbon_monoxide": [240.0, 255.0],
            "nitrogen_dioxide": [14.2, 16.8],
            "sulphur_dioxide": [3.1, 3.4],
            "ozone": [58.0, 52.0],
        }
    }

    rows = parse_air_quality_hourly("th_bkk", payload)

    assert len(rows) == 2
    first = rows[0]
    assert first.location_id == "th_bkk"
    assert first.observed_at_utc == datetime(2026, 12, 25, 0, 0, tzinfo=timezone.utc)
    assert first.pm2_5 == 18.4
    assert first.pm10 == 32.1
    assert first.us_aqi == 64
    assert first.european_aqi == 38
    assert first.carbon_monoxide == 240.0
    assert first.nitrogen_dioxide == 14.2
    assert first.sulphur_dioxide == 3.1
    assert first.ozone == 58.0

    assert rows[1].us_aqi == 70


def test_parse_air_quality_hourly_handles_none_and_empty() -> None:
    payload = {
        "hourly": {
            "time": ["2026-12-25T00:00"],
            "pm2_5": [None],
            "us_aqi": [None],
        }
    }

    rows = parse_air_quality_hourly("jp_tyo", payload)

    assert len(rows) == 1
    assert rows[0].pm2_5 is None
    assert rows[0].us_aqi is None
    assert rows[0].ozone is None

    assert parse_air_quality_hourly("jp_tyo", {}) == []
    assert parse_air_quality_hourly("jp_tyo", {"hourly": {"time": []}}) == []
