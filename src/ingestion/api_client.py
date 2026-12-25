import time 
import httpx 
from src.common.config import Location
from datetime import date

def _get_json_with_retry(

    client: httpx.Client,
    url: str,
    params: dict[str,str | int | float | bool] | None = None,
    max_retries: int = 3,
    base_delay: float = 1.0,
) -> dict :
    
    for attempt in range(max_retries + 1) :
        try : 
            response = client.get(url, params=params)
            # check for api status code 
            if response.status_code == 429 or response.status_code >= 500 :
                if attempt == max_retries :
                    response.raise_for_status()
                else:
                    time.sleep(base_delay * (2 ** attempt))
                    continue
            response.raise_for_status()
            
            return response.json()
            
        except httpx.RequestError:
            if attempt == max_retries  :
                raise 
            
            time.sleep(base_delay * (2 ** attempt))

WEATHER_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

WEATHER_HOURLY_VARS = (
    "temperature_2m",
    "precipitation",
    "wind_speed_10m",
    "relative_humidity_2m",
    "rain",
    "snowfall",
    "showers",
    "weather_code",
    "dew_point_2m",
    "pressure_msl",
    "cloud_cover",
)

AIR_QUALITY_HOURLY_VARS = (
    "pm2_5",
    "pm10",
    "us_aqi",
    "european_aqi",
    "carbon_monoxide",
    "nitrogen_dioxide",
    "sulphur_dioxide",
    "ozone",
)


def fetch_weather_daily (

    client : httpx.Client,
    location : Location ,
    past_days : int = 2 ,
    forecast_days : int = 0
) -> dict :

    params = {
        "latitude": location.latitude,
        "longitude": location.longitude,
        "hourly": ",".join(WEATHER_HOURLY_VARS),
        "timezone": "UTC",
        "past_days": past_days,
        "forecast_days": forecast_days,
    }

    return _get_json_with_retry(client, WEATHER_FORECAST_URL, params)

def fetch_air_quality_daily (
    client : httpx.Client,
    location : Location ,
    past_days : int = 2 ,
    forecast_days : int = 0
) -> dict :
    
    params = {
    "latitude": location.latitude,
    "longitude": location.longitude,
    "hourly": ",".join(AIR_QUALITY_HOURLY_VARS),
    "timezone": "UTC",
    "past_days": past_days,
    "forecast_days": forecast_days,
    }

    return _get_json_with_retry(client, AIR_QUALITY_URL, params)

def fetch_weather_archive (
    client : httpx.Client ,
    location : Location,
    start_date : date , 
    end_date : date , 
) -> dict :

    params = {
    "latitude": location.latitude,
    "longitude": location.longitude,
    "hourly": ",".join(WEATHER_HOURLY_VARS),
    "timezone": "UTC",
    "start_date": start_date.isoformat(),  
    "end_date": end_date.isoformat(),      
    }

    return _get_json_with_retry(client, WEATHER_ARCHIVE_URL , params)

def fetch_air_quality_archive (
    client : httpx.Client ,
    location : Location,
    start_date : date , 
    end_date : date , 
) -> dict :

    params = {
    "latitude": location.latitude,
    "longitude": location.longitude,
    "hourly": ",".join(AIR_QUALITY_HOURLY_VARS),
    "timezone": "UTC",
    "start_date": start_date.isoformat(),
    "end_date": end_date.isoformat(),
    }

    return _get_json_with_retry(client,AIR_QUALITY_URL , params)