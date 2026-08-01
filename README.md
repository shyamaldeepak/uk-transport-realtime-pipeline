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
4. A live dashboard (Streamlit) queries the data so anyone can see it
   without writing SQL.

```mermaid
flowchart LR
    A[TfL Live API] -->|every 2 min| B[Scheduled job — Airflow]
    B --> C[(Database — Postgres)]
    C --> D[dbt: clean & structure]
    C --> F[Streamlit dashboard]
    D --> E[Ready-to-use tables]
```

## Project status

| Phase | What | Status |
|---|---|---|
| Infrastructure | Postgres + Airflow, fully containerized | Done |
| Data collection | Live arrivals + line status, running every 2 min | Done — verified against real TfL data |
| Data modeling | dbt transformation layer (raw → clean tables) | Not started |
| Reporting | Streamlit dashboard | Done — currently reads raw tables directly; will switch to dbt marts once those exist |

Full technical architecture and roadmap: [DESIGN.md](DESIGN.md).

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
├── airflow/                     SCHEDULE — runs ingestion every 2 min
│   ├── Dockerfile                   Airflow image + ingestion dependencies
│   └── dags/
│       └── ingest_tfl_realtime.py   the schedule itself
│
├── sql/init/                    STORE — runs once, when Postgres first starts
│   ├── 00_create_airflow_db.sql     Airflow's own metadata database
│   └── 01_raw_schema.sql            `raw` schema — where TfL data lands
│
├── dbt/                         TRANSFORM — raw data → clean tables
│   ├── dbt_project.yml              dbt project config
│   ├── profiles.yml                 how dbt connects to Postgres
│   ├── seeds/stations_reference.csv reference station list
│   └── models/
│       ├── staging/                 (empty — next phase)
│       ├── intermediate/            (empty — next phase)
│       └── marts/                   (empty — next phase)
│
└── streamlit_app/               VISUALIZE — the live dashboard
    ├── app.py                       reads Postgres, renders the UI
    ├── requirements.txt             streamlit, pandas, psycopg2
    └── Dockerfile                   packages it for docker-compose
```

One sentence to hold onto: *Airflow wakes ingestion up every 2 minutes,
ingestion collects from TfL and stores it in Postgres via the `sql/`
schema, dbt (next phase) will turn that raw data into clean tables, and
Streamlit shows it live right now.*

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
5. In the Airflow UI (or CLI), unpause and trigger `ingest_tfl_realtime` —
   it then runs automatically every 2 minutes.
6. Dashboard: http://localhost:8501 — live arrivals, line status, and a
   chart proving the pipeline is actually running. This is the page to
   show someone who doesn't want to read SQL.
7. Check data is landing (optional, if you want to look yourself):
   ```sql
   select count(*) from raw.tfl_arrivals;
   select count(*) from raw.tfl_line_status;
   select stop_point_id, ingested_at, jsonb_array_length(payload) as n
     from raw.tfl_arrivals order by ingested_at desc limit 5;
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

### Next steps

dbt staging → marts models aren't built yet — see
[DESIGN.md § Roadmap](DESIGN.md#8-roadmap). Once `raw.tfl_arrivals` /
`raw.tfl_line_status` have real data, the natural next step is writing
`stg_tfl__arrivals` and `stg_tfl__line_status` against the JSONB payloads.
