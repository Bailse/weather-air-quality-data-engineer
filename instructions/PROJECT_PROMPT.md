# Thailand & Global Weather + Air Quality Pipeline

Act as a Senior Data Engineer mentor and guide me through building this end-to-end Data Engineering project inside this folder, step by step. Always follow `instructions/coding-guideline-instruction.md` strictly.

## Project Summary
A 24/7 automated Thailand + Global Weather & Air Quality Analytics Pipeline using **free, no-login APIs**, **dual PostgreSQL** (local Docker for dev/testing + **Neon** serverless Postgres for production), **GitHub Actions** for scheduled orchestration & CI, **`dbt-postgres`** for transformations, and **Streamlit Community Cloud** for the dashboard.

## Data Sources (ONLY these 2)
1. **Open-Meteo Weather API**
   - Daily/incremental: `https://api.open-meteo.com/v1/forecast`
   - Historical backfill: `https://archive-api.open-meteo.com/v1/archive`
   - Hourly variables: `temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`
2. **Open-Meteo Air Quality API**
   - Endpoint: `https://air-quality-api.open-meteo.com/v1/air-quality`
   - Hourly variables: `pm2_5`, `pm10`, `us_aqi`, `european_aqi`
- Always pass `timezone=UTC` when requesting data so `raw` and `silver` are standardized in UTC. Add local time conversion (`Asia/Bangkok` / city timezone) in `gold` (dbt marts).

## Locations to Track (`config/locations.csv`)
Single source of truth shared by Python ingestion and dbt (`seed-paths: ["../config"]` in `dbt_project.yml` — no duplicate `seeds/` copy).

Columns: `location_id,city,country,country_code,region_group,latitude,longitude,timezone`
- Thailand: Bangkok (`th_bkk`), Chiang Mai (`th_cnx`), Phuket (`th_hkt`), Khon Kaen (`th_kkc`)
- Global: Tokyo (`jp_tyo`), Singapore (`sg_sin`), London (`gb_lon`), New York (`us_nyc`)

## Tech Stack
- **Database (Dual Setup):**
  - Local dev/testing: **PostgreSQL 16 in Docker** (`docker-compose.yml` + `.env`)
  - Production (24/7): **Neon** (free serverless PostgreSQL) with `sslmode=require` and least-privilege roles (write role for GitHub Actions, read-only role for Streamlit)
  - Connection: Single `DATABASE_URL` environment variable to switch environments cleanly (use explicit `connect_timeout` of 10–15s for Neon cold starts)
  - Schemas: Medallion 3-schema layout — `raw`, `silver`, `gold`
- **Ingestion:** Python (`httpx` with explicit timeout + retry with exponential backoff + per-location error logging, `psycopg[binary]`, `python-dotenv`)
- **Transformation & Quality:** **`dbt-postgres`**
  - `silver` (`staging/`): materialized as **views** (UTC, cleaned/typed/deduplicated)
  - `gold` (`marts/`): materialized as **tables** (UTC + local time conversion for fast dashboard reads)
  - Data quality tests in `schema.yml` (`not_null`, `unique`, `relationships`, `accepted_values`)
- **Orchestration & CI:** **GitHub Actions** (replaces Prefect — zero extra infra)
  - `daily_pipeline.yml`: `schedule: cron '0 1 * * *'` (08:00 ICT) + `workflow_dispatch` input (`mode`: `daily` / `backfill`), running `ingest` -> `dbt run` -> `dbt test`
  - `ci.yml`: runs `pytest` unit tests on PRs/pushes
  - Pin GitHub Actions runners to **Python 3.12** (or `3.13`) for prebuilt wheels
- **Testing:** `pytest` unit tests (mocked API/parsers), `dbt test`, and 1 integration test verifying idempotent upsert against Docker Postgres
- **Dashboard:** **Streamlit** deployed on **Streamlit Community Cloud** (free), reading Neon `gold` tables via a read-only database user

## Repository Structure
```text
.
├── .env / .env.example / .gitignore
├── docker-compose.yml
├── requirements.txt
├── README.md
├── .github/
│   └── workflows/
│       ├── daily_pipeline.yml     # Cron 01:00 UTC + workflow_dispatch (daily/backfill)
│       └── ci.yml                 # pytest unit tests on PRs/pushes
├── config/
│   └── locations.csv              # Single source of truth for Python + dbt
├── src/
│   ├── __init__.py
│   ├── common/
│   │   ├── __init__.py
│   │   ├── config.py              # Loads .env / DATABASE_URL & locations.csv
│   │   └── logging.py             # Shared logger setup
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── schemas.py             # Typed schema/contract classes for API & DB rows
│   │   ├── api_client.py          # httpx client + timeout + retry/backoff
│   │   ├── parsers.py             # Pure functions: JSON -> typed row objects
│   │   ├── db.py                  # Postgres connection, DDL init, idempotent upserts
│   │   ├── ingest_daily.py        # Daily incremental load (past_days=2, forecast_days=0)
│   │   └── backfill.py            # One-time 90-day historical backfill
│   └── dashboard/
│       ├── __init__.py
│       └── app.py                 # 1-page Streamlit app comparing Thailand vs. Global
├── dbt_project/
│   ├── dbt_project.yml            # seed-paths: ["../config"]
│   ├── profiles.yml.example
│   └── models/
│       ├── sources.yml
│       ├── staging/               # silver (views, UTC)
│       │   ├── stg_weather_hourly.sql
│       │   ├── stg_air_quality_hourly.sql
│       │   └── schema.yml
│       └── marts/                 # gold (tables, UTC + local time)
│           ├── dim_location.sql
│           ├── fct_city_hourly.sql
│           ├── mart_daily_summary.sql
│           └── mart_thailand_vs_global.sql
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── __init__.py
│   │   └── test_parsers.py        # Mocked API JSON -> schema/row tests
│   └── integration/
│       ├── __init__.py
│       └── test_db_upsert.py      # Verifies idempotent upsert on Docker Postgres
└── instructions/
    ├── PROJECT_PROMPT.md
    └── coding-guideline-instruction.md
```

## Database Design (PostgreSQL)
- **Initialization:** Python helper in `src/ingestion/db.py` creates `raw`, `silver`, and `gold` schemas and raw tables idempotently (`CREATE IF NOT EXISTS`).
- `raw.weather_hourly` — PK `(location_id, observed_at_utc)`, `ON CONFLICT DO UPDATE`
  - Columns: `location_id`, `observed_at_utc`, `temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m`, `ingested_at_utc`
- `raw.air_quality_hourly` — PK `(location_id, observed_at_utc)`, `ON CONFLICT DO UPDATE`
  - Columns: `location_id`, `observed_at_utc`, `pm2_5`, `pm10`, `us_aqi`, `european_aqi`, `ingested_at_utc`
- `raw.ingestion_runs` — PK `run_id`
  - Columns: `run_id`, `source`, `mode` (`daily` / `backfill`), `rows_upserted`, `status`, `error_message`, `started_at_utc`, `finished_at_utc`
- `silver` (views, UTC) — cleaned, typed, deduplicated staging models
- `gold` (tables, UTC + local time) — analytics-ready `dim_location`, `fct_city_hourly`, `mart_daily_summary`, `mart_thailand_vs_global`

## Security & Operational Notes
- Never commit `.env`, `profiles.yml`, or database credentials.
- Store Neon write `DATABASE_URL` in **GitHub Repository Secrets** and read-only `DATABASE_URL` in **Streamlit Community Cloud Secrets**.
- Remove `prefect` from `requirements.txt` if unused, and watch Python version compatibility (local `.venv` vs. Python 3.12/3.13 in CI).
- GitHub Actions cron timing may drift by a few minutes; `past_days=2` with idempotent upserts handles delays safely.

## Milestones (Build Order)
1. **Foundation:** [~] In Progress (mostly done)
   - [x] `config/locations.csv` (16 locations: 4 Thailand + 12 Global)
   - [x] `DATABASE_URL` in `.env.example` / `.env`
   - [x] `docker-compose.yml` (Postgres 16) & `requirements.txt` (includes `pydantic`, no `prefect`)
   - [x] Neon project config (`.neon`, `neon.ts`)
   - [ ] Verify Neon read-only role & Docker Postgres connection
2. **Common & DB Layer:** [x] Done
   - [x] `src/common/config.py` (`get_database_url`, `Location`, `load_locations`)
   - [x] `src/common/logging.py` (`get_logger`, UTC logging — *untracked*)
   - [x] `src/ingestion/schemas.py` (`WeatherHourlyRow`, `AirQualityHourlyRow`, `IngestionRunRecord` — *untracked*)
   - [x] `src/ingestion/db.py` (`get_connection`, `init_db`, `upsert_weather_hourly`, `upsert_air_quality`, `upsert_ingestion_run` — *untracked*)
3. **Ingestion & Tests:** [~] In Progress
   - [x] `tests/integration/test_db_upsert.py` (*untracked*, covers weather, air quality & ingestion run upserts)
   - [ ] `api_client.py`, `parsers.py`, `tests/unit/test_parsers.py`, `ingest_daily.py`, `backfill.py`
4. **Transformation (dbt):** [ ] Not Started
   - [ ] `dbt_project.yml`, `profiles.yml.example`, `sources.yml`, `silver` views, `gold` tables, `schema.yml` tests
5. **Automation & CI (GitHub Actions):** [ ] Not Started
   - [ ] `.github/workflows/ci.yml` and `.github/workflows/daily_pipeline.yml`
6. **Dashboard & Portfolio Polish:** [ ] Not Started
   - [ ] `src/dashboard/app.py` deployed to Streamlit Community Cloud, end-to-end verification, and portfolio-ready `README.md`
