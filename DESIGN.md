# UK Transport Real-Time Data Pipeline — Design Doc

## 1. Goal

A portfolio-grade data engineering project that ingests **live TfL (Transport for
London)** data, lands it in Postgres, transforms it with **dbt**, and is
orchestrated by **Airflow** — fully local, fully free, runnable via Docker
Compose. Built to demonstrate a realistic modern ELT stack against a real UK
public API rather than a static CSV/Kaggle dataset.

## 2. Data Sources

| Source | Endpoint(s) | Notes |
|---|---|---|
| TfL Unified API | `/Line/Mode/tube/Status` | Line-level disruption/status, updates continuously |
| TfL Unified API | `/StopPoint/{id}/Arrivals` | Live predicted arrivals per station, refreshes ~every 30s |
| TfL Unified API | `/StopPoint`, `/Line/{id}/Route` | Reference/dimension data (stations, lines) |
| *(stretch)* National Rail Darwin (OpenLDBWS) | SOAP/JSON feed | National rail arrivals/departures, free registration |
| *(stretch)* Open-Meteo | REST | Correlate disruptions with weather |

TfL API is free; an API key (instant, free signup) raises the rate limit and
is recommended even though some endpoints work keyless.

## 3. Architecture

```mermaid
flowchart LR
    A[TfL Unified API] -->|poll every 2-5 min| B[Python ingestion scripts]
    B -->|raw JSONB + ingested_at| C[(Postgres: raw schema)]
    C --> D[dbt staging models]
    D --> E[dbt intermediate models]
    E --> F[dbt marts: facts & dims]
    F --> G[Streamlit dashboard]
    H[Airflow] -.orchestrates.-> B
    H -.triggers.-> D
```

- **Orchestration:** Airflow (LocalExecutor) — one DAG polls the TfL API on a
  schedule, a second DAG runs `dbt build` after ingestion lands new data.
- **Storage/Warehouse:** Postgres, single instance, schema-separated
  (`raw`, `staging` implicit via dbt, `marts`).
- **Transformation:** dbt-postgres, standard staging → intermediate → marts
  layering, with schema + custom tests.
- **Everything runs in Docker Compose** — no cloud account required for v1.
- **Reporting:** Streamlit dashboard (`streamlit_app/`) — built ahead of
  schedule (originally planned as a Phase 5 stretch item), now pointed at
  the `marts` schema now that Phase 3 is done.

## 4. "Real-time" — honest framing

We chose Airflow + Postgres, not Kafka, so this is **micro-batch, not true
streaming**: ingestion polls every 1–5 minutes. That's a legitimate and common
pattern in production analytics (most BI-facing "real-time" pipelines are
micro-batch), and it matches TfL's own arrivals feed, which itself only
updates ~every 30 seconds. The doc should describe it this way rather than
oversell it — a Kafka-based upgrade path is noted below as Phase 6.

## 5. Tech Stack

- **Docker Compose**: `postgres`, `airflow-webserver`, `airflow-scheduler`,
  `airflow-init`, dbt invoked from an Airflow container (or a dedicated
  `dbt` service).
- **Ingestion**: Python (`requests`), idempotent inserts keyed on
  `(entity_id, ingested_at)`, raw payloads stored as JSONB for
  schema-on-read flexibility.
- **dbt models** (done — see Data Model below for grain/columns):
  - `staging`: `stg_tfl__arrivals`, `stg_tfl__line_status`
  - `intermediate`: `int_arrivals_latest`, `int_line_status_latest`
    (each station/line's most recent poll only)
  - `marts`: `dim_stations`, `dim_lines`, `fct_arrivals`, `fct_disruptions`,
    `mart_station_reliability`
- **Testing**: dbt schema tests (`not_null`, `unique`, `relationships`,
  `accepted_values`) + a singular test (e.g. arrival ETAs shouldn't be
  materially in the past).
- **Docs**: `dbt docs generate` + `dbt docs serve`.
- **BI**: Streamlit (`streamlit_app/`) — done, see Reporting note above.
- **Optional CI**: GitHub Actions running `dbt build` + `sqlfluff` on PRs.

## 6. Project Structure

```
uk-transport-pipeline/
├── docker-compose.yml
├── .env.example
├── ingestion/
│   ├── tfl_client.py
│   ├── ingest_arrivals.py
│   ├── ingest_line_status.py
│   └── requirements.txt
├── airflow/
│   ├── dags/
│   │   ├── ingest_tfl_realtime.py
│   │   └── dbt_transform.py
│   └── Dockerfile
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── tests/
│   └── seeds/
│       └── stations_reference.csv
├── sql/init/            # raw schema DDL, run on Postgres container init
├── streamlit_app/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
└── README.md
```

## 7. Data Model (marts layer)

| Table | Grain | Key columns |
|---|---|---|
| `dim_stations` | one row per station | `naptan_id`, `station_name`, `lat`, `lon`, `zone` (from the `stations_reference` seed) |
| `dim_lines` | one row per line | `line_id`, `line_name`, `mode_name` |
| `fct_arrivals` | one row per predicted arrival, from each station's latest poll | `station_id`, `line_id`, `destination_name`, `platform_name`, `seconds_to_arrival`, `expected_arrival_at`, `ingested_at` |
| `fct_disruptions` | one row per line currently not in "Good Service" | `line_id`, `status_severity`, `status_description`, `reason`, `ingested_at` |
| `mart_station_reliability` | daily rollup per station/line | `avg_seconds_to_arrival`, `arrivals_tracked`, `disruption_count` — the "insight" table for a dashboard |

All 26 dbt tests (`not_null`, `unique`, `relationships`, `accepted_values`,
plus one singular test asserting arrivals aren't materially in the past)
pass against live data.

## 8. Roadmap

| Phase | Scope | Est. effort |
|---|---|---|
| 0 | Repo scaffold, `docker-compose up` (Postgres + Airflow), TfL API key | 0.5 day |
| 1 | Ingestion scripts: arrivals + line status → raw JSONB | 1 day |
| 2 | Airflow DAG polling every ~2 min, short backfill | 0.5 day |
| 3 | dbt staging + intermediate + marts, schema tests — **done**, orchestrated by the `dbt_transform` DAG every 10 min | 1–1.5 days |
| 4 | ~~dbt docs~~ (`dbt docs generate/serve` works, see README) + `mart_station_reliability` — **done** | 0.5 day |
| 5 *(stretch)* | ~~Streamlit dashboard~~ (done, pulled forward, now reads `marts`); ~~GitHub Actions CI~~ (done — `.github/workflows/ci.yml` runs `dbt build` against a fresh Postgres on every push/PR) — **v1 roadmap fully complete** | 0.5 day |
| 6 *(stretch/v2)* | Swap polling for Kafka streaming, add National Rail feed, deploy to cloud (e.g. free-tier Postgres on Neon/Supabase + a small VM for Airflow) | open-ended |

## 9. Why this is a strong portfolio project

- Real public UK API with genuine update cadence, not a static dataset.
- Covers the full modern stack: ELT, orchestration, transformation-as-code,
  testing, documentation.
- UK/Europe-specific relevance if targeting data roles in that market.
- Clear, credible extension path (Kafka, cloud warehouse) without
  over-engineering v1.

## 10. Open questions

- ~~Do you already have a TfL API key, or should Phase 0 include registering
  one?~~ Resolved: running keyless. TfL's Unified API works unauthenticated
  at a lower rate limit, which has been sufficient for this project's
  polling cadence (2 min for arrivals/status) — 47+ hours of continuous
  operation with a 100% ingestion success rate (see §11). A key is still a
  free, easy upgrade if the polling scope grows.

## 11. Incident Postmortem: `dim_lines` Referential Integrity Failure

A real incident, caught by inspecting the live deployment rather than by
design — left in as an honest record, since finding and fixing this kind
of thing is the actual job.

**Impact.** `dbt_transform` (scheduled every 10 min) failed on every run
from `2026-08-01T03:20 UTC` to `2026-08-02T22:00 UTC` — 136 consecutive
failures, ~30 hours. `ingest_tfl_realtime` was unaffected throughout
(587/587 successful runs); the marts kept serving the last data built by
the final successful run before the streak started, so the dashboard
stayed up but stopped refreshing.

**Root cause.** `ingestion/ingest_line_status.py`'s `DEFAULT_LINES` list
omitted the Hammersmith & City line — a real oversight, not a data
artifact. `dim_lines` is built from `stg_tfl__line_status`, so it never
learned that line existed. Meanwhile, `stg_tfl__arrivals` legitimately
returns Hammersmith & City predictions at King's Cross, Liverpool Street,
and Victoria, because TfL's Arrivals endpoint returns everything serving
a station, not just the lines a caller happens to be polling status for.
The `fct_arrivals -> dim_lines` `relationships` test — correctly — failed
on every run: 18 rows in `fct_arrivals` referenced a `line_id` with no
matching row in `dim_lines`.

**Fix.** Two changes, because either alone leaves a gap:

1. Add the missing line to `DEFAULT_LINES` — the actual data-completeness
   bug. Verified live: a manual `ingest_tfl_realtime` trigger landed the
   first-ever `hammersmith-city` row in `raw.tfl_line_status` within
   seconds of deploying the fix.
2. Rebuild `dim_lines` from the **union** of `stg_tfl__line_status` and
   `stg_tfl__arrivals`, instead of `stg_tfl__line_status` alone, so the
   dimension is structurally guaranteed to be a superset of anything any
   fact table references. Fix #1 resolves the known instance; fix #2
   resolves the class of bug, since the same failure mode is equally
   possible for a National Rail or Elizabeth line service surfacing at
   one of the interchange stations this project already polls.

**Verification.** `dbt build` against the live database went from
`PASS=35 ERROR=1` to `PASS=36 ERROR=0` immediately after the fix (the
`dbt/` directory is bind-mounted into the Airflow containers, so the
model change took effect without a rebuild). The Airflow image was then
rebuilt and the containers recreated to deploy the ingestion-side fix,
without touching the `postgres` container or its volume — the 47 hours
of already-ingested data were never at risk.

**Follow-up.** A regression test
(`ingestion/tests/test_ingest_line_status.py::test_default_lines_cover_the_full_underground_network`)
now asserts `DEFAULT_LINES` covers all eleven real Underground lines, so
this specific gap can't silently reopen.
