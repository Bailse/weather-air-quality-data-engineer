from datetime import datetime, timezone
from uuid import uuid4

import pytest

from src.common.config import get_database_url
from src.ingestion.db import (
    get_connection,
    init_db,
    upsert_air_quality,
    upsert_ingestion_run,
    upsert_weather_hourly,
)
from src.ingestion.schemas import (
    AirQualityHourlyRow,
    IngestionRunRecord,
    WeatherHourlyRow,
)


@pytest.fixture
def db_conn():
    try:
        url = get_database_url()
    except ValueError:
        pytest.skip("DATABASE_URL is not set")

    if "localhost" not in url and "127.0.0.1" not in url:
        pytest.skip("Skipping integration test on non-local database")

    conn = get_connection(url)
    try:
        init_db(conn)
        yield conn
    finally:
        conn.rollback()
        conn.close()


def test_weather_upsert_is_idempotent(db_conn):
    ts = datetime(2026, 12, 24, 0, 0, tzinfo=timezone.utc)
    loc = "test_bkk"

    row_v1 = WeatherHourlyRow(
        location_id=loc,
        observed_at_utc=ts,
        temperature_2m=28.5,
        relative_humidity_2m=70.0,
        precipitation=0.0,
        wind_speed_10m=12.3,
        weather_code=1,
    )
    row_v2 = row_v1.model_copy(update={"temperature_2m": 30.2, "cloud_cover": 45.0})

    assert upsert_weather_hourly(db_conn, [row_v1]) == 1
    assert upsert_weather_hourly(db_conn, [row_v2]) == 1

    with db_conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*), MAX(temperature_2m), MAX(cloud_cover)
            FROM raw.weather_hourly
            WHERE location_id = %s AND observed_at_utc = %s
            """,
            (loc, ts),
        )
        count, temp, cloud = cur.fetchone()

    assert count == 1
    assert temp == pytest.approx(30.2)
    assert cloud == pytest.approx(45.0)


def test_air_quality_upsert_is_idempotent(db_conn):
    ts = datetime(2026, 12, 24, 0, 0, tzinfo=timezone.utc)
    loc = "test_bkk"

    row_v1 = AirQualityHourlyRow(
        location_id=loc,
        observed_at_utc=ts,
        pm2_5=18.4,
        pm10=32.1,
        us_aqi=64,
        european_aqi=28,
        ozone=55.0,
    )
    row_v2 = row_v1.model_copy(update={"pm2_5": 22.0, "us_aqi": 72})

    assert upsert_air_quality(db_conn, [row_v1]) == 1
    assert upsert_air_quality(db_conn, [row_v2]) == 1

    with db_conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*), MAX(pm2_5), MAX(us_aqi)
            FROM raw.air_quality_hourly
            WHERE location_id = %s AND observed_at_utc = %s
            """,
            (loc, ts),
        )
        count, pm2_5, us_aqi = cur.fetchone()

    assert count == 1
    assert pm2_5 == pytest.approx(22.0)
    assert us_aqi == 72


def test_ingestion_run_upsert_updates_status(db_conn):
    run_id = uuid4()
    started = datetime(2026, 12, 24, 1, 0, tzinfo=timezone.utc)
    finished = datetime(2026, 12, 24, 1, 1, tzinfo=timezone.utc)

    running = IngestionRunRecord(
        run_id=run_id,
        source="weather",
        mode="daily",
        status="running",
        started_at_utc=started,
    )
    done = running.model_copy(
        update={
            "status": "success",
            "rows_upserted": 48,
            "finished_at_utc": finished,
        }
    )

    assert upsert_ingestion_run(db_conn, [running]) == 1
    assert upsert_ingestion_run(db_conn, [done]) == 1

    with db_conn.cursor() as cur:
        cur.execute(
            """
            SELECT status, rows_upserted, finished_at_utc
            FROM raw.ingestion_runs
            WHERE run_id = %s
            """,
            (run_id,),
        )
        status, rows_upserted, finished_at = cur.fetchone()

    assert status == "success"
    assert rows_upserted == 48
    assert finished_at == finished