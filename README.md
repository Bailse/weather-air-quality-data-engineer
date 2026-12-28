# Thailand & Global Weather + Air Quality Pipeline

An end-to-end automated Data Engineering pipeline that collects hourly weather and air quality data across **16 cities** (4 Thailand + 12 Global), transforms it through a **Medallion architecture (`raw` → `silver` → `gold`)** in PostgreSQL with **dbt**, runs daily via **GitHub Actions**, and serves insights in **Streamlit**.

## Architecture

```mermaid
flowchart LR
    A["Open-Meteo APIs<br/>(Weather + Air Quality)"] -->|httpx + retry/backoff| B["Python Ingestion<br/>(daily / backfill)"]
    B -->|idempotent upsert| C["PostgreSQL (Neon)<br/>raw schema"]
    C -->|dbt views (UTC)| D["silver schema<br/>(stg_weather_hourly, stg_air_quality_hourly)"]
    D -->|dbt tables (UTC + local)| E["gold schema<br/>(dim_location, fct_city_hourly,<br/>mart_daily_summary, mart_thailand_vs_global)"]
    E -->|read-only role| F["Streamlit Dashboard"]
    G["GitHub Actions<br/>(cron 01:00 UTC + CI)"] -.-> B
    G -.-> D
```

## Tech Stack

| Layer | Technology |
|---|---|
| Data Sources | [Open-Meteo](https://open-meteo.com/) Weather Forecast/Archive API & Air Quality API (free, no API key) |
| Ingestion | Python 3.12, `httpx`, `psycopg[binary]`, `pydantic`, `python-dotenv` |
| Database | Dual PostgreSQL — **Docker Postgres 16** (local dev) & **Neon** serverless Postgres (production) |
| Transformation | `dbt-postgres` (`silver` views in UTC, `gold` tables with local timezone conversion) |
| Data Quality | `pytest` (unit + integration tests) and `dbt test` (`not_null`, `unique`, `relationships`, `accepted_values`) |
| Orchestration & CI | GitHub Actions (`ci.yml` on push/PR, `daily_pipeline.yml` cron `0 1 * * *` = 08:00 ICT + manual `workflow_dispatch`) |
| Dashboard | Streamlit (deployable on Streamlit Community Cloud with read-only DB role) |

## Tracked Cities (`config/locations.csv`)

Single source of truth shared between Python ingestion and dbt (`seed-paths: ["../config"]`).

- **Thailand (4):** Bangkok (`th_bkk`), Chiang Mai (`th_cnx`), Phuket (`th_hkt`), Khon Kaen (`th_kkc`)
- **Global (12):** Tokyo, Singapore, London, New York, Dubai, Reykjavik, Ulaanbaatar, Sao Paulo, Jakarta, Zurich, Cairo, Mexico City

## Data Model (Medallion Layout)

- **`raw`** — Raw API observations (`raw.weather_hourly`, `raw.air_quality_hourly`) keyed by `(location_id, observed_at_utc)` with `ON CONFLICT DO UPDATE` idempotent upserts, plus `raw.ingestion_runs` for pipeline observability.
- **`silver` (views, UTC)** — Typed, cleaned, deduplicated staging models (`stg_weather_hourly`, `stg_air_quality_hourly`).
- **`gold` (tables, UTC + local time)**
  - `dim_location` — City metadata and timezones
  - `fct_city_hourly` — Joined hourly weather + air quality (`observed_at_utc` & `observed_at_local`)
  - `mart_daily_summary` — Per city-day averages, mins, maxes, totals, and `hours_observed`
  - `mart_thailand_vs_global` — Regional daily averages comparing Thailand vs. Global

## Quickstart (Local Development)

1. **Configure environment**
   ```bash
   cp .env.example .env
   # Update POSTGRES_* and local DATABASE_URL in .env
   cp dbt_project/profiles.yml.example dbt_project/profiles.yml
   ```
2. **Start local PostgreSQL & install dependencies**
   ```bash
   docker compose up -d
   pip install -r requirements.txt
   ```
3. **Run ingestion (backfill or daily)**
   ```bash
   python -m src.ingestion.backfill
   # or: python -m src.ingestion.ingest_daily
   ```
4. **Run dbt transformations & tests**
   ```bash
   cd dbt_project
   dbt seed
   dbt run
   dbt test
   ```
5. **Run automated tests**
   ```bash
   pytest tests/unit
   pytest tests/integration  # requires running Docker Postgres
   ```
6. **Launch dashboard locally**
   ```bash
   streamlit run src/dashboard/app.py
   ```

## Production Automation & Security

- **GitHub Actions (`ci.yml`)**: Runs `pytest tests/unit` on Python 3.12 for every PR and push to `main`.
- **GitHub Actions (`daily_pipeline.yml`)**: Runs daily at `01:00 UTC` (`08:00 ICT`) and supports manual `workflow_dispatch` (`mode`: `daily` / `backfill`). Uses a single `DATABASE_URL` secret (parsed into `DBT_*` env vars at runtime with `::add-mask::` for decoded passwords).
- **Least-Privilege Roles**: GitHub Actions writes via `DATABASE_URL`; Streamlit Cloud reads `gold` tables via a separate read-only Postgres role (`dashboard_ro`).
- `.env` and `dbt_project/profiles.yml` are gitignored and never committed.

## Deploy Dashboard to Streamlit Community Cloud

1. Create a read-only Neon role with `USAGE` and `SELECT` on `gold` (plus `ALTER DEFAULT PRIVILEGES` for future dbt runs).
2. Connect this GitHub repository in [Streamlit Community Cloud](https://share.streamlit.io/).
3. Set **Main file path** to `src/dashboard/app.py`.
4. Add `DATABASE_URL = "postgresql://dashboard_ro:...@...neon.tech/neondb?sslmode=require"` in **App Secrets**.
