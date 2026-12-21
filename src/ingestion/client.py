from pathlib import Path 
from pydantic import BaseModel,ConfigDict

import csv 

DEFAULT_LOCATION_PATH = Path(__file__).parent.parent.parent / "config/locations.csv"

WEATHER_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


WEATHER_HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "rain",
    "snowfall",
    "cloud_cover",
    "sunshine_duration",
    "weather_code",
    "wind_speed_10m",
    "precipitation"
]

AIR_QUALITY_HOURLY_VARS = [
    "pm10",
    "pm2_5",
    "carbon_monoxide",
    "nitrogen_dioxide",
    "ozone",
    "carbon_dioxide",
    "dust",
    "methane",
    "european_aqi",
    "european_aqi_pm2_5",
    "european_aqi_pm10",
    "european_aqi_nitrogen_dioxide",
    "european_aqi_ozone",
    "european_aqi_sulphur_dioxide",
    "us_aqi",
    "us_aqi_pm2_5",
    "us_aqi_pm10",
    "us_aqi_nitrogen_dioxide",
    "us_aqi_ozone",
    "us_aqi_sulphur_dioxide"
]



class Location(BaseModel) : 

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)
    location_id : str
    city : str
    country : str
    country_code : str 
    region_group : str
    latitude : float
    longitude : float
    timezone : str


def load_locations(csv_path : Path = DEFAULT_LOCATION_PATH) -> list[Location] :
    locations = [] 
    with open (csv_path , "r" , encoding = "utf-8") as file : 
        reader = csv.DictReader(file) 
        for row in reader : 
            locations.append(Location.model_validate(row))

    return locations

if __name__ == "__main__" :
    locs = load_locations() 
    print(len(locs), locs[0]) 
    
