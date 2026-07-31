# Real-Time UK Transport Data Pipeline (TfL)

## What this is

This project automatically collects **live London Underground data** —
train arrivals and service disruptions — directly from Transport for
London's public API, stores it, and prepares it for reporting and
analysis. Data refreshes every 2 minutes, all day, with no manual steps.

It's a small but complete example of a production-style data pipeline:
automated collection, scheduling, data transformation, and data-quality
testing — the same building blocks used for real analytics platforms,
built end-to-end and running.

## How it works

1. Every 2 minutes, a scheduled job asks TfL's API for live arrivals and
   line status across major Underground stations/lines.
2. The response is saved to a database exactly as received, timestamped.
3. dbt (a transformation tool) will clean and structure that raw data into
   reliable, well-tested tables *(next phase — see Project status below)*.
4. Those tables are what a dashboard or analyst would query.

```mermaid
flowchart LR
    A[TfL Live API] -->|every 2 min| B[Scheduled job — Airflow]
    B --> C[(Database — Postgres)]
    C --> D[dbt: clean & structure]
    D --> E[Ready-to-use tables]
```

## Project status

| Phase | What | Status |
|---|---|---|
| Infrastructure | Postgres + Airflow, fully containerized | Done |
| Data collection | Live arrivals + line status, running every 2 min | Done — verified against real TfL data |
| Data modeling | dbt transformation layer (raw → clean tables) | Not started |
| Reporting | Dashboard on top of the clean tables | Not started |

Full technical architecture and roadmap: [DESIGN.md](DESIGN.md).

## Tech stack

Python · PostgreSQL · Apache Airflow · dbt · Docker — runs entirely
locally, no cloud account or cost required.

---

## Running it yourself

1. `cp .env.example .env` — optionally add a free `TFL_APP_KEY` from
   https://api-portal.tfl.gov.uk/. Not required: the API works keyless at
   a lower rate limit.
2. `docker compose up --build -d` — builds and starts Postgres + Airflow.
3. Postgres: `localhost:5434`, db `tfl`, user/pass `tfl_admin` / `tfl_admin`
   (from `.env`). Non-default port to avoid clashing with other local
   Postgres instances.
4. Airflow UI: http://localhost:8081, login `admin` / `admin`. Non-default
   port to avoid clashing with other local services.
5. In the Airflow UI (or CLI), unpause and trigger `ingest_tfl_realtime` —
   it then runs automatically every 2 minutes.
6. Check data is landing:
   ```sql
   select count(*) from raw.tfl_arrivals;
   select count(*) from raw.tfl_line_status;
   select stop_point_id, ingested_at, jsonb_array_length(payload) as n
     from raw.tfl_arrivals order by ingested_at desc limit 5;
   ```
7. Shut down: `docker compose down` (add `-v` to also wipe stored data).

### Run ingestion manually, without Airflow

```bash
cd ingestion
pip install -r requirements.txt
export TFL_POSTGRES_DSN=postgresql://tfl_admin:tfl_admin@localhost:5434/tfl
export TFL_APP_KEY=your_key_here   # optional
python ingest_arrivals.py
python ingest_line_status.py
```

### Configuration reference

| Env var | Purpose | Default |
|---|---|---|
| `TFL_APP_KEY` | TfL API key | none (keyless, low rate limit) |
| `TFL_STOP_POINTS` | Comma-separated Naptan IDs to poll for arrivals | 5 major LU stations, see `ingestion/ingest_arrivals.py` |
| `TFL_LINES` | Comma-separated line IDs to poll for status | all LU lines, see `ingestion/ingest_line_status.py` |
| `TFL_POSTGRES_DSN` | Postgres connection string used by ingestion scripts | set automatically inside Docker Compose |

Look up more station IDs via `https://api.tfl.gov.uk/StopPoint/Search/<name>`.

### Next steps

dbt staging → marts models aren't built yet — see
[DESIGN.md § Roadmap](DESIGN.md#8-roadmap). Once `raw.tfl_arrivals` /
`raw.tfl_line_status` have real data, the natural next step is writing
`stg_tfl__arrivals` and `stg_tfl__line_status` against the JSONB payloads.
