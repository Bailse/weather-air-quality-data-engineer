from collections.abc import Callable
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

import httpx
import psycopg

from src.common.config import Location, load_locations
from src.common.logging import get_logger
from src.ingestion.api_client import (
    fetch_air_quality_daily,
    fetch_weather_daily,
)
from src.ingestion.db import (
    get_connection,
    init_db,
    upsert_air_quality,
    upsert_ingestion_run,
    upsert_weather_hourly,
)
from src.ingestion.parsers import (
    parse_air_quality_hourly,
    parse_weather_hourly,
)
from src.ingestion.schemas import IngestionRunRecord

logger = get_logger(__name__)


def run_source(
    conn: psycopg.Connection,
    client: httpx.Client,
    locations: list[Location],
    source: Literal["weather", "air_quality"],
    mode: Literal["daily", "backfill"],
    fetch_fn: Callable[[httpx.Client, Location], dict],
    parse_fn: Callable[[str, dict], list],
    upsert_fn: Callable[[psycopg.Connection, list], int],
) -> tuple[int, list[str]]:
    run_id = uuid4()
    start = datetime.now(timezone.utc)
    errors: list[str] = []
    total_rows = 0

    logger.info("Starting ingestion run_id=%s source=%s mode=%s locations=%d", run_id, source, mode, len(locations))

    upsert_ingestion_run(conn, [IngestionRunRecord(
        run_id=run_id, source=source, mode=mode,
        status="running", started_at_utc=start,
    )])
    conn.commit()

    for location in locations:
        try:
            payload = fetch_fn(client, location)
            rows = parse_fn(location.location_id, payload)
            total_rows += upsert_fn(conn, rows)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            logger.exception("Failed source=%s location=%s", source, location.location_id)
            errors.append(f"{location.location_id}: {exc}")

    status: Literal["success", "failed"] = "failed" if errors else "success"
    upsert_ingestion_run(conn, [IngestionRunRecord(
        run_id=run_id, source=source, mode=mode,
        rows_upserted=total_rows,
        status=status,
        error_message="; ".join(errors) if errors else None,
        started_at_utc=start,
        finished_at_utc=datetime.now(timezone.utc),
    )])
    conn.commit()

    logger.info(
        "Finished ingestion run_id=%s source=%s mode=%s status=%s rows_upserted=%d errors=%d",
        run_id, source, mode, status, total_rows, len(errors),
    )

    return total_rows, errors


def main() -> None:
    locations = load_locations()
    all_errors: list[str] = []

    with get_connection() as conn, httpx.Client(timeout=30.0) as client:
        init_db(conn)
        conn.commit()

        _, weather_errors = run_source(
            conn, client, locations,
            source="weather", mode="daily",
            fetch_fn=lambda c, loc: fetch_weather_daily(c, loc, past_days=2, forecast_days=0),
            parse_fn=parse_weather_hourly,
            upsert_fn=upsert_weather_hourly,
        )

        _, air_quality_errors = run_source(
            conn, client, locations,
            source="air_quality", mode="daily",
            fetch_fn=lambda c, loc: fetch_air_quality_daily(c, loc, past_days=2, forecast_days=0),
            parse_fn=parse_air_quality_hourly,
            upsert_fn=upsert_air_quality,
        )

        all_errors.extend(weather_errors)
        all_errors.extend(air_quality_errors)

    if all_errors:
        logger.error("Daily ingestion finished with %d error(s)", len(all_errors))
        raise SystemExit(1)


if __name__ == "__main__":
    main()