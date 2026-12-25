import psycopg
from src.common.config import get_database_url
from src.ingestion.schemas import WeatherHourlyRow , AirQualityHourlyRow , IngestionRunRecord

def get_connection(database_url : str | None = None) -> psycopg.Connection :

    url = database_url or get_database_url()
    
    return psycopg.connect(url, connect_timeout=15)


UPSERT_WEATHER_SQL = """ 
        INSERT INTO raw.weather_hourly (location_id, observed_at_utc, temperature_2m, precipitation, wind_speed_10m, relative_humidity_2m, rain, snowfall, showers, weather_code, dew_point_2m, pressure_msl, cloud_cover, ingested_at_utc)
        VALUES (%(location_id)s, %(observed_at_utc)s, %(temperature_2m)s, %(precipitation)s, %(wind_speed_10m)s, %(relative_humidity_2m)s, %(rain)s, %(snowfall)s, %(showers)s, %(weather_code)s, %(dew_point_2m)s, %(pressure_msl)s, %(cloud_cover)s, NOW())
        ON CONFLICT (location_id, observed_at_utc) DO UPDATE SET
            temperature_2m = EXCLUDED.temperature_2m,
            precipitation = EXCLUDED.precipitation,
            wind_speed_10m = EXCLUDED.wind_speed_10m,
            relative_humidity_2m = EXCLUDED.relative_humidity_2m,
            rain = EXCLUDED.rain,
            snowfall = EXCLUDED.snowfall,
            showers = EXCLUDED.showers,
            weather_code = EXCLUDED.weather_code,
            dew_point_2m = EXCLUDED.dew_point_2m,
            pressure_msl = EXCLUDED.pressure_msl,
            cloud_cover = EXCLUDED.cloud_cover,
            ingested_at_utc = NOW()
"""

UPSERT_AIR_QUALITY_SQL = """ 
        INSERT INTO raw.air_quality_hourly (location_id, observed_at_utc, pm2_5, pm10, us_aqi, european_aqi, carbon_monoxide, nitrogen_dioxide, sulphur_dioxide, ozone, ingested_at_utc)
        VALUES (%(location_id)s, %(observed_at_utc)s, %(pm2_5)s, %(pm10)s, %(us_aqi)s, %(european_aqi)s, %(carbon_monoxide)s, %(nitrogen_dioxide)s, %(sulphur_dioxide)s, %(ozone)s, NOW())
        ON CONFLICT (location_id, observed_at_utc) DO UPDATE SET
            pm2_5 = EXCLUDED.pm2_5,
            pm10 = EXCLUDED.pm10,
            us_aqi = EXCLUDED.us_aqi,
            european_aqi = EXCLUDED.european_aqi,
            carbon_monoxide = EXCLUDED.carbon_monoxide,
            nitrogen_dioxide = EXCLUDED.nitrogen_dioxide,
            sulphur_dioxide = EXCLUDED.sulphur_dioxide,
            ozone = EXCLUDED.ozone,
            ingested_at_utc = NOW()
"""

UPSERT_INGESTION_RUN_SQL = """ 

    INSERT INTO raw.ingestion_runs (run_id, source, mode, rows_upserted, status, error_message, started_at_utc, finished_at_utc)
    VALUES (%(run_id)s, %(source)s, %(mode)s, %(rows_upserted)s, %(status)s, %(error_message)s, %(started_at_utc)s, %(finished_at_utc)s)
    ON CONFLICT (run_id) DO UPDATE SET

        rows_upserted = EXCLUDED.rows_upserted,
        status = EXCLUDED.status,
        error_message = EXCLUDED.error_message,
        finished_at_utc = EXCLUDED.finished_at_utc

    ;

"""

def upsert_air_quality(conn : psycopg.Connection , rows : list[AirQualityHourlyRow]) -> int :

    if not rows:
        return 0
    
    payload = [row.model_dump() for row in rows] #model_dump Retrun dict of the model fields and value 

    with conn.cursor() as cur :
        cur.executemany(UPSERT_AIR_QUALITY_SQL , payload)
    
    return len(rows)

def upsert_weather_hourly(conn : psycopg.Connection , rows : list[WeatherHourlyRow]) -> int :

    if not rows:
        return 0
    
    payload = [row.model_dump() for row in rows] #model_dump Retrun dict of the model fields and value 

    with conn.cursor() as cur :
        cur.executemany(UPSERT_WEATHER_SQL , payload)
    
    return len(rows)

def upsert_ingestion_run(conn : psycopg.Connection , rows : list[IngestionRunRecord]) -> int :
    
    if not rows:
        return 0
    
    payload = [row.model_dump() for row in rows] #model_dump Retrun dict of the model fields and value 

    with conn.cursor() as cur :
        cur.executemany(UPSERT_INGESTION_RUN_SQL , payload)
    
    return len(rows)

def init_db(conn : psycopg.Connection) -> None :
    with conn.cursor() as cur :
        cur.execute(
            """ 
                CREATE SCHEMA IF NOT EXISTS raw;
                CREATE SCHEMA IF NOT EXISTS silver; 
                CREATE SCHEMA IF NOT EXISTS gold ;

                CREATE TABLE IF NOT EXISTS raw.ingestion_runs (
                    run_id uuid PRIMARY KEY,
                    source text NOT NULL CHECK (source IN ('weather', 'air_quality')),
                    mode text NOT NULL CHECK (mode IN ('daily', 'backfill')),
                    rows_upserted int ,
                    status text NOT NULL CHECK (status IN ('success', 'failed', 'running')),
                    error_message text,
                    started_at_utc timestamptz NOT NULL,
                    finished_at_utc timestamptz
                );

                CREATE TABLE IF NOT EXISTS raw.weather_hourly (
                    location_id text NOT NULL,
                    observed_at_utc timestamptz NOT NULL,
                    temperature_2m float,
                    precipitation float,
                    wind_speed_10m float,
                    relative_humidity_2m float,
                    rain float,
                    snowfall float,
                    showers float,
                    weather_code int,
                    dew_point_2m float,
                    pressure_msl float,
                    cloud_cover float,
                    ingested_at_utc timestamptz NOT NULL DEFAULT NOW(),
                    PRIMARY KEY (location_id, observed_at_utc)
                );

                CREATE TABLE IF NOT EXISTS raw.air_quality_hourly (
                    location_id text NOT NULL,
                    observed_at_utc timestamptz NOT NULL,
                    pm2_5 float,
                    pm10 float,
                    us_aqi int,
                    european_aqi int,
                    carbon_monoxide float,
                    nitrogen_dioxide float,
                    sulphur_dioxide float,
                    ozone float,
                    ingested_at_utc timestamptz NOT NULL DEFAULT NOW(),
                    PRIMARY KEY (location_id, observed_at_utc)
                );
            """ 
        )