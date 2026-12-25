from datetime import datetime
from typing import Any

from src.ingestion.schemas import WeatherHourlyRow , AirQualityHourlyRow


def _value_at(hourly: dict[str, Any], key: str, index: int) -> Any:
    values = hourly.get(key)
    if values is None or index >= len(values):
        return None
    return values[index]


def parse_weather_hourly(
    location_id: str, payload: dict[str, Any]
) -> list[WeatherHourlyRow]:
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []

    return [
        WeatherHourlyRow(
            location_id=location_id,
            observed_at_utc=datetime.fromisoformat(ts),
            temperature_2m=_value_at(hourly, "temperature_2m", i),
            precipitation=_value_at(hourly, "precipitation", i),
            wind_speed_10m=_value_at(hourly, "wind_speed_10m", i),
            relative_humidity_2m=_value_at(hourly, "relative_humidity_2m", i),
            rain=_value_at(hourly, "rain", i),
            snowfall=_value_at(hourly, "snowfall", i),
            showers=_value_at(hourly, "showers", i),
            weather_code=_value_at(hourly, "weather_code", i),
            dew_point_2m=_value_at(hourly, "dew_point_2m", i),
            pressure_msl=_value_at(hourly, "pressure_msl", i),
            cloud_cover=_value_at(hourly, "cloud_cover", i),
        )
        for i, ts in enumerate(times) 
    ]

def parse_air_quality_hourly(
    location_id: str, payload: dict[str, Any]
) -> list[AirQualityHourlyRow]:
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []

    return [
        AirQualityHourlyRow(
            location_id=location_id,
            observed_at_utc=datetime.fromisoformat(ts),
            pm2_5=_value_at(hourly, "pm2_5", i),
            pm10=_value_at(hourly, "pm10", i),
            us_aqi=_value_at(hourly, "us_aqi", i),
            european_aqi=_value_at(hourly, "european_aqi", i),
            carbon_monoxide=_value_at(hourly, "carbon_monoxide", i),
            nitrogen_dioxide=_value_at(hourly, "nitrogen_dioxide", i),
            sulphur_dioxide=_value_at(hourly, "sulphur_dioxide", i),
            ozone=_value_at(hourly, "ozone", i),
        )
        for i, ts in enumerate(times)
    ]
