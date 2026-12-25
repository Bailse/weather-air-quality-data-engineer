from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, field_validator
from uuid import UUID

class WeatherHourlyRow(BaseModel) : 
    model_config = ConfigDict(frozen = True)

    location_id : str
    observed_at_utc : datetime
    temperature_2m :float | None = None
    precipitation : float | None = None
    wind_speed_10m : float | None = None
    relative_humidity_2m : float | None = None
    rain : float | None = None
    snowfall : float | None = None
    showers : float | None = None
    weather_code : int | None = None
    dew_point_2m : float | None = None
    pressure_msl : float | None = None
    cloud_cover : float | None = None

    @field_validator("observed_at_utc")
    @classmethod   
    def ensure_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            return value.replace(tzinfo=timezone.utc)  # label naive time as UTC
        return value.astimezone(timezone.utc)   


class AirQualityHourlyRow(BaseModel) :
    model_config = ConfigDict(frozen = True)

    location_id : str
    observed_at_utc : datetime
    pm2_5 : float | None = None
    pm10 : float | None = None
    us_aqi : int | None = None
    european_aqi : int | None = None 
    carbon_monoxide : float | None = None
    nitrogen_dioxide : float | None = None
    sulphur_dioxide : float | None = None
    ozone : float | None = None
    
    @field_validator("observed_at_utc")
    @classmethod   
    def ensure_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            return value.replace(tzinfo=timezone.utc)  # label naive time as UTC
        return value.astimezone(timezone.utc)  

class IngestionRunRecord(BaseModel) :

    model_config = ConfigDict(frozen = True)
    run_id : str | UUID
    source : Literal["weather", "air_quality"]
    mode : Literal["daily", "backfill"]
    rows_upserted : int | None = None
    status : Literal["running", "success", "failed"]
    error_message : str | None = None
    started_at_utc : datetime
    finished_at_utc : datetime | None = None

