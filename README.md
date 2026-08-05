# Real-Time UK Transport Data Pipeline (TfL)🙂

[![CI](https://github.com/shyamaldeepak/uk-transport-realtime-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/shyamaldeepak/uk-transport-realtime-pipeline/actions/workflows/ci.yml)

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
3. Every 10 minutes, dbt (a transformation tool) cleans and structures
   that raw data into reliable, tested tables — 26 automated checks run
   on every pass.
4. A live dashboard (Streamlit) queries those clean tables so anyone can
   see the result without writing SQL.

```mermaid
flowchart LR
    A[TfL Live API] -->|every 2 min| B[Scheduled job — Airflow]
    B --> C[(Postgres — raw)]
    C -->|every 10 min| D[dbt: clean, structure, test]
    D --> E[(Postgres — marts)]
    E --> F[Streamlit dashboard]
```

## Project status

| Phase | What | Status |
|---|---|---|
| Infrastructure | Postgres + Airflow, fully containerized | Done |
| Data collection | Live arrivals + line status, running every 2 min | Done — verified against real TfL data |
| Data modeling | dbt transformation layer (raw → clean tables) | Done — 26 tests passing, runs every 10 min |
| Reporting | Streamlit dashboard | Done — reads the dbt marts |

Full technical architecture and roadmap: [DESIGN.md](DESIGN.md). A full written
thesis — architecture, data model, testing strategy, a live-deployment
results section, and a complete incident case study — is at
[docs/THESIS.docx](docs/THESIS.docx); a guided walkthrough covering the same
ground is at [docs/UK_Transport_Pipeline_Guide.docx](docs/UK_Transport_Pipeline_Guide.docx).

## Tech stack

Python · PostgreSQL · Apache Airflow · dbt · Streamlit · Docker — runs
entirely locally, no cloud account or cost required.

## Project structure

Easiest way to remember it: **5 folders, 5 jobs**, in the order data
actually flows through them.

```
ingestion/     →  COLLECT    talks to the TfL API
airflow/       →  SCHEDULE   runs ingestion automatically, every 2 min
sql/           →  STORE      defines where collected data lands in Postgres
dbt/           →  TRANSFORM  turns raw data into clean, tested tables
streamlit_app/ →  VISUALIZE  shows it all on a live dashboard
```

Full layout:

```
uk-transport-realtime-pipeline/
├── README.md                    you are here
├── DESIGN.md                    full architecture + roadmap (the "why")
├── docker-compose.yml           one command starts everything
├── .env.example                 copy to .env — your local settings
│
├── ingestion/                   COLLECT — talks to the TfL API
│   ├── tfl_client.py                calls api.tfl.gov.uk
│   ├── ingest_arrivals.py           live arrivals    → raw.tfl_arrivals
│   ├── ingest_line_status.py        line status      → raw.tfl_line_status
│   └── db.py                        shared Postgres connection helper
│
├── airflow/                     SCHEDULE — runs ingestion + dbt automatically
│   ├── Dockerfile                   Airflow image + ingestion/dbt dependencies
│   └── dags/
│       ├── ingest_tfl_realtime.py   polls TfL, every 2 min
│       └── dbt_transform.py         runs `dbt build`, every 10 min
│
├── sql/init/                    STORE — runs once, when Postgres first starts
│   ├── 00_create_airflow_db.sql     Airflow's own metadata database
│   └── 01_raw_schema.sql            `raw` schema — where TfL data lands
│
├── dbt/                         TRANSFORM — raw data → clean, tested tables
│   ├── dbt_project.yml              dbt project config
│   ├── profiles.yml                 how dbt connects to Postgres
│   ├── seeds/stations_reference.csv reference station list → dim_stations
│   ├── macros/                      shared dbt macros (schema naming)
│   ├── tests/                       custom (singular) data tests
│   └── models/
│       ├── staging/                 flatten raw JSON, light typing
│       ├── intermediate/            dedupe to latest snapshot per station/line
│       └── marts/                   dim_stations, dim_lines, fct_arrivals,
│                                     fct_disruptions, mart_station_reliability
│
└── streamlit_app/               VISUALIZE — the live dashboard
    ├── app.py                       reads the dbt marts, renders the UI
    ├── requirements.txt             streamlit, pandas, psycopg2
    └── Dockerfile                   packages it for docker-compose
```

One sentence to hold onto: *Airflow wakes ingestion up every 2 minutes,
ingestion collects from TfL and stores it in Postgres, dbt turns that raw
data into clean, tested tables every 10 minutes, and Streamlit shows the
result live.*

---

## Running it yourself

1. `cp .env.example .env` — optionally add a free `TFL_APP_KEY` from
   https://api-portal.tfl.gov.uk/. Not required: the API works keyless at
   a lower rate limit.
2. `docker compose up --build -d` — builds and starts Postgres, Airflow,
   and the dashboard.
3. Postgres: `localhost:5434`, db `tfl`, user/pass `tfl_admin` / `tfl_admin`
   (from `.env`). Non-default port to avoid clashing with other local
   Postgres instances.
4. Airflow UI: http://localhost:8081, login `admin` / `admin`. Non-default
   port to avoid clashing with other local services.
5. In the Airflow UI (or CLI), unpause and trigger both DAGs:
   `ingest_tfl_realtime` (every 2 min) and `dbt_transform` (every 10 min —
   trigger it manually once at the start so you don't wait 10 minutes for
   the dashboard to have data).
6. Dashboard: http://localhost:8501 — live arrivals, disruptions, and a
   chart proving the pipeline is actually running. This is the page to
   show someone who doesn't want to read SQL.
7. Check data yourself (optional):
   ```sql
   select count(*) from raw.tfl_arrivals;              -- raw landing zone
   select count(*) from marts.fct_arrivals;             -- after dbt
   select * from marts.mart_station_reliability limit 5;
   ```
8. Shut down: `docker compose down` (add `-v` to also wipe stored data).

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

### Run dbt manually, without Airflow

```bash
pip install dbt-core dbt-postgres
cd dbt
export POSTGRES_HOST=localhost POSTGRES_PORT=5434
export POSTGRES_USER=tfl_admin POSTGRES_PASSWORD=tfl_admin POSTGRES_DB=tfl
dbt build --profiles-dir .     # seed + run + test, all in one
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
```

### Testing

- **dbt**: 26 schema/custom tests (`not_null`, `unique`, `relationships`,
  `accepted_values`, plus a singular test) run on every `dbt build` —
  10 on the raw sources/staging layer, 16 on the marts layer.
- **Python**: `ingestion/tests/` unit-tests the TfL client and the
  env-var configuration parsing (`pytest ingestion/tests/`) — no network
  or database needed, runs in well under a second.
- **CI**: GitHub Actions runs both suites — `dbt build` against a fresh
  Postgres, and the pytest suite — on every push/PR (see badge above).

### Next steps

The v1 roadmap is complete (data collection, orchestration, transformation,
testing, reporting, and CI) — see [DESIGN.md § Roadmap](DESIGN.md#8-roadmap)
for the optional v2 stretch goals (Kafka-based streaming, a National Rail
feed, cloud deployment) that were deliberately left out of this version.

## License

MIT — see [LICENSE](LICENSE).
