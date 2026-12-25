import argparse
from datetime import date, timedelta

import httpx

from src.common.config import load_locations
from src.common.logging import get_logger
from src.ingestion.api_client import fetch_air_quality_archive, fetch_weather_archive
from src.ingestion.db import (
    get_connection,
    init_db,
    upsert_air_quality,
    upsert_weather_hourly,
)
from src.ingestion.ingest_daily import run_source
from src.ingestion.parsers import parse_air_quality_hourly, parse_weather_hourly

logger = get_logger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backfill weather and air quality data.")
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        default=None,
        help="Start date for backfill (YYYY-MM-DD, inclusive). Defaults to 90 days before end date.",
    )
    parser.add_argument(
        "--end-date",
        type=date.fromisoformat,
        default=None,
        help="End date for backfill (YYYY-MM-DD, inclusive). Defaults to today.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    end_date = args.end_date or date.today()
    start_date = args.start_date or (end_date - timedelta(days=90))

    if start_date > end_date:
        raise ValueError("start_date must be <= end_date.")

    locations = load_locations()
    all_errors: list[str] = []

    logger.info("Starting backfill from %s to %s", start_date.isoformat(), end_date.isoformat())

    with get_connection() as conn, httpx.Client(timeout=30.0) as client:
        init_db(conn)
        conn.commit()

        _, weather_errors = run_source(
            conn, client, locations,
            source="weather", mode="backfill",
            fetch_fn=lambda c, loc: fetch_weather_archive(c, loc, start_date=start_date, end_date=end_date),
            parse_fn=parse_weather_hourly,
            upsert_fn=upsert_weather_hourly,
        )

        _, air_quality_errors = run_source(
            conn, client, locations,
            source="air_quality", mode="backfill",
            fetch_fn=lambda c, loc: fetch_air_quality_archive(c, loc, start_date=start_date, end_date=end_date),
            parse_fn=parse_air_quality_hourly,
            upsert_fn=upsert_air_quality,
        )

        all_errors.extend(weather_errors)
        all_errors.extend(air_quality_errors)

    if all_errors:
        logger.error("Backfill finished with %d error(s)", len(all_errors))
        raise SystemExit(1)


if __name__ == "__main__":
    main()