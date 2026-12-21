# Thailand & Global Weather + Air Quality Pipeline

Act as a Senior Data Engineer and help me build this 2-week end-to-end Data Engineering project inside this folder, step by step.

## Project Summary
A Thailand + Global Weather & Air Quality Analytics Pipeline using **only free, no-login APIs** and **PostgreSQL in Docker**.

## Data Sources (ONLY these 2)
1. **Open-Meteo Weather API**
   - Daily/incremental: `https://api.open-meteo.com/v1/forecast`
   - Historical backfill: `https://archive-api.open-meteo.com/v1/archive`
   - Hourly variables: `temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`
2. **Open-Meteo Air Quality API**
   - Endpoint: `https://air-quality-api.open-meteo.com/v1/air-quality`
   - Hourly variables: `pm2_5`, `pm10`, `us_aqi`, `european_aqi`
- Always pass `timezone=UTC` when requesting data so storage is standardized in UTC. Convert to local time (`Asia/Bangkok` / city timezone) in dbt.

## Locations to Track (`config/locations.csv`)
Columns: `location_id,city,country,country_code,region_group,latitude,longitude,timezone`
- Thailand: Bangkok (`th_bkk`), Chiang Mai (`th_cnx`), Phuket (`th_hkt`), Khon Kaen (`th_kkc`)
- Global: Tokyo (`jp_tyo`), Singapore (`sg_sin`), London (`gb_lon`), New York (`us_nyc`)

## Tech Stack
- Database: **PostgreSQL in Docker** (`docker-compose.yml` + `.env`) with 3 schemas: `raw`, `silver`, `gold`
- Ingestion: Python (`requests`, `psycopg[binary]`, `python-dotenv`, retries with backoff, logging)
- Transformation & Quality: **dbt-postgres** (`staging` -> `marts` + `schema.yml` tests)
- Orchestration: **Prefect** daily flow (`ingest_daily` -> `dbt run` -> `dbt test`)
- Dashboard: **Streamlit** (1 clean page comparing Thailand vs. Global weather & PM2.5/US AQI)

## Repository Structure
```text
weather-air-quality-pipeline/
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── config/
│   └── locations.csv
├── ingestion/
│   ├── __init__.py
│   ├── client.py          # Open-Meteo Weather & Air Quality API helpers + retries
│   ├── db.py              # Postgres connection, schema/table DDL, idempotent upsert
│   ├── ingest_daily.py    # Daily incremental load (past_days=2, forecast_days=0)
│   └── backfill.py        # One-time historical backfill (last 90 days)
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml.example
│   ├── seeds/locations.csv
│   └── models/
│       ├── sources.yml
│       ├── staging/
│       │   ├── stg_weather_hourly.sql
│       │   ├── stg_air_quality_hourly.sql
│       │   └── schema.yml
│       └── marts/
│           ├── dim_location.sql
│           ├── fct_city_hourly.sql
│           ├── mart_daily_summary.sql
│           └── mart_thailand_vs_global.sql
├── orchestration/
│   └── flow.py
├── dashboard/
│   └── app.py
└── README.md
```

## Database Design (PostgreSQL)
- `raw.weather_hourly` — PK `(location_id, observed_at_utc)`, idempotent `ON CONFLICT DO UPDATE`
- `raw.air_quality_hourly` — PK `(location_id, observed_at_utc)`, idempotent `ON CONFLICT DO UPDATE`
- `raw.ingestion_runs` — logs each run (`run_id`, `source`, `rows_upserted`, `status`, `started_at`, `finished_at`)
- `silver` — cleaned/typed/deduplicated staging views/tables from dbt
- `gold` — analytics-ready `dim_location`, `fct_city_hourly`, `mart_daily_summary`, `mart_thailand_vs_global`

## How We Will Work (14-Day Plan)
- **Day 1:** `docker-compose.yml`, `.env.example`, `requirements.txt`, `config/locations.csv`, Postgres schema init
- **Day 2–4:** Python API client (`params` builder + retries), idempotent DB loader, daily ingest, 90-day backfill
- **Day 5–8:** dbt project, Silver/Gold models, and data quality tests
- **Day 9:** Prefect orchestration flow
- **Day 10–11:** Streamlit dashboard
- **Day 12–14:** Logging/hardening, clean Docker rebuild test, and portfolio-ready `README.md`

Start now with **Day 1**: create the starter files, show me the exact commands to start Postgres in Docker and verify the connection, and then pause for my confirmation before moving to Day 2.
