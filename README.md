# Logistics Operations Data Platform

An end-to-end, local-first data platform for the Kaggle
[`yogape/logistics-operations-database`](https://www.kaggle.com/datasets/yogape/logistics-operations-database)
dataset (trucking: loads, trips, drivers, fleet, fuel, maintenance and safety, 2022–2024).

Raw CSVs are ingested with **DuckDB** into a **PostgreSQL** warehouse and modelled with **dbt** into domain
datamarts. From there the pipeline **forks into two consumers**: a **Streamlit** BI dashboard for recurring
reporting, and **Jupyter** notebooks for ad-hoc analytics.

```
CSV files ──DuckDB──▶ Postgres raw ──dbt──▶ staging ▶ intermediate ▶ marts ▶ mart_* ──┬──▶ Streamlit (BI reporting)
                                                                                     └──▶ Jupyter   (analytics)
```

## Screenshots

| | |
|---|---|
| **Dashboard: overview** ![Dashboard overview](docs/screenshots/dashboard_overview.png) | **Dashboard: lanes & customers** ![Lane and customer profitability](docs/screenshots/dashboard_lanes_customers.png) |
| **Dashboard: fleet** ![Fleet utilization and maintenance](docs/screenshots/dashboard_fleet.png) | **Dashboard: drivers** ![Driver scorecard](docs/screenshots/dashboard_drivers.png) |
| **Dashboard: safety** ![Safety incidents](docs/screenshots/dashboard_safety.png) | **Notebook: findings** ![Notebook findings](docs/screenshots/notebook_findings.png) |
| **Notebook: lane margin vs rate** ![Lane profitability analysis](docs/screenshots/notebook_lane_profitability.png) | **Notebook: fuel price sensitivity** ![Fuel sensitivity analysis](docs/screenshots/notebook_fuel_sensitivity.png) |

**Architecture** ![Architecture](docs/screenshots/architecture_components.png)

**Warehouse layers** ![Warehouse layers](docs/screenshots/architecture_layers.png)

<details><summary><b>Core star schema (marts)</b></summary>

![Core star schema](docs/screenshots/erd_core_marts.png)

</details>

Regenerate everything with the stack running: `uv run --group docs python scripts/take_screenshots.py`
(uses Playwright with the local Google Chrome; diagrams load mermaid.js from jsDelivr).

## Direction and approach

- **Postgres is the single source of truth.** Everything downstream reads the warehouse. Nothing reads the CSVs
  except the ingest.
- **ELT, with SQL doing the work.** DuckDB lands the files as-is (`raw`). All cleaning, joins and business
  logic live in dbt SQL, version-controlled and tested.
- **Layered modelling.** `staging` (clean 1:1 views) → `intermediate` (reusable logic) → `marts` (conformed
  Kimball dims and facts) → `mart_<domain>` (consumer-ready tables per business area).
- **Python stays thin.** It only orchestrates (`logistics-operations` CLI), provides one read-only
  query helper for consumers, and renders the dashboard and notebooks. Python holds no business logic.
- **Consumers read datamarts, read-only.** Streamlit and notebooks query the warehouse through
  `logistics_operations.warehouse.query`, which attaches Postgres to DuckDB in `READ_ONLY` mode.
  BI shows *what* is happening; the notebook digs into *why*.
- **Trust through tests.** 169 dbt nodes run on every build: keys, relationships, accepted values, and
  reconciliation tests showing the rebuilt monthly driver and truck metrics match the source system's own aggregates.
- **One access point.** Every tool (Docker, ingest, dbt, Streamlit, notebooks, psql) reads its connection
  settings from `.env`.

## Quick start

Prerequisites: Docker (with Compose) and the dataset downloaded via kagglehub.
[uv](https://docs.astral.sh/uv/) is only needed for the notebooks and for local development.

```bash
cp .env.example .env              # set credentials, DATA_DIR (path to the CSVs) and ports
docker compose up -d --build      # warehouse -> pipeline (ingest + dbt build) -> dashboard
```

Open the dashboard at http://localhost:8501. Postgres is on `localhost:5432`.

`docker compose up` starts three services in order:

| Service | Container | Lifecycle | Does |
|---|---|---|---|
| `warehouse` | `logistics-warehouse` | long-running | Postgres 19, data in the `warehouse_data` volume |
| `pipeline` | `logistics-pipeline` | one-shot, exits 0 | Ingests `DATA_DIR` (mounted read-only) into `raw`, then runs `dbt build` (169 models/tests) |
| `bi` | `logistics-bi` | long-running | Streamlit dashboard; starts only after `pipeline` succeeds |

`pipeline` and `bi` share one image (`docker/app/Dockerfile`). The DuckDB postgres extension and dbt
packages are baked in, so nothing is downloaded at runtime. Notebooks run on the host (`uv sync`, then
`uv run logistics-operations notebook`).

## How to run things

**With Docker (default)**

| Task | Command |
|---|---|
| Start everything (and refresh the data) | `docker compose up -d --build` |
| Re-run the pipeline only | `docker compose run --rm pipeline` (then **Reload data** in the dashboard) |
| Run one step in the container | `docker compose run --rm pipeline logistics-operations ingest` (or `transform`) |
| Ad-hoc dbt in the container | `docker compose run --rm pipeline dbt test --project-dir dbt --profiles-dir dbt` |
| Pipeline logs | `docker compose logs pipeline` |
| Rebuild after code or model changes | `docker compose up -d --build` |
| Stop (keep data) / stop and wipe | `docker compose down` / `docker compose down -v` |
| SQL shell | `docker exec -it logistics-warehouse psql -U warehouse -d logistics` |

**On the host (development and notebooks)**: start just the database with `docker compose up -d warehouse`, then:

| Task | Command |
|---|---|
| Install dependencies | `uv sync` (pipeline + BI + analytics) |
| Full pipeline (ingest + transform) | `uv run logistics-operations` (same as `… all`) |
| Ingest only (CSV → `raw.*`, contents replaced) | `uv run logistics-operations ingest` |
| Transform only (`dbt build`) | `uv run logistics-operations transform` |
| BI dashboard (dev, hot reload) | `uv run logistics-operations bi`. If the `bi` container already uses port 8501, run `docker compose stop bi` first |
| Analytics notebooks | `uv run logistics-operations notebook` |
| Re-run a notebook headless | `uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_logistics_analysis.ipynb` |
| Ad-hoc dbt | `uv run --env-file .env dbt <cmd> --project-dir dbt --profiles-dir dbt` |
| dbt docs (lineage graph) | `uv run --env-file .env dbt docs generate --project-dir dbt --profiles-dir dbt && uv run --env-file .env dbt docs serve --project-dir dbt --profiles-dir dbt` |

Host processes use `PG_HOST=localhost` from `.env`. The containers override it to `warehouse` (the service name).

Querying the warehouse from Python (scripts or notebooks):

```python
from logistics_operations.warehouse import query, table

kpis = query("select * from pg.mart_operations.ops_kpis_monthly order by month_start_date")
drivers = table("mart_drivers", "driver_scorecard")
```

Tables are addressed as `pg.<schema>.<table>`. The connection is read-only.

## Consumers

### BI reporting: `bi/app.py` (Streamlit)

A single-page dashboard with a year filter, reading only the `mart_*` schemas. Data is cached for 10 minutes;
**Reload data** in the sidebar refreshes it after a pipeline run.

| Tab | Source | Shows |
|---|---|---|
| Overview | `mart_operations.ops_kpis_monthly` | Loads, revenue, margin, revenue/mile, on-time (vs prior year); monthly trends; booking mix; fuel price |
| Lanes & Customers | `ops_lane_monthly`, `ops_customer_monthly` | Most and least profitable lanes; customer revenue, margin, on-time, detention |
| Fleet | `mart_fleet.*` | Utilization and maintenance trends; cost per mile by make and truck (parked trucks excluded); fuel card spend by state |
| Drivers | `mart_drivers.*` | Scorecard (on-time vs incident rate); per-driver monthly trend |
| Safety | `mart_safety.safety_incidents_monthly` | Incident KPIs, incidents by quarter and type, claims |

### Analytics: `notebooks/` (Jupyter)

`01_logistics_analysis.ipynb` covers seasonality, lane profitability drivers, fuel price sensitivity,
driver experience against performance, and truck age and make against maintenance cost. It ends with a findings
table. Headline: lane margin is driven by **rate, not distance**, and margin is very exposed to **fuel price**
(about −0.65 pp per +$0.10/gal), because the fuel surcharge is a fixed rate per route mile rather than indexed
to pump price.

New notebooks should be numbered (`02_…`), query through `logistics_operations.warehouse`, and read from
datamarts or core facts (never `raw`).

## Project layout

```
.env.example                 connection settings template (copy to .env)
docker-compose.yml           services: warehouse, pipeline (one-shot), bi
docker/postgres/             Dockerfile (postgres:19) + initdb SQL that creates the layer schemas
docker/app/Dockerfile        app image (uv + Python 3.14): ingest, dbt and Streamlit
.dockerignore                keeps .env, .venv, notebooks and dbt artifacts out of the image
src/logistics_operations/
  __init__.py                CLI: logistics-operations [ingest|transform|all|bi|notebook]
  config.py                  loads .env → settings
  ingest.py                  DuckDB: CSV → Postgres raw.*
  warehouse.py               read-only query helper for consumers
dbt/                         dbt project (staging, intermediate, marts/core, marts/<domain>, tests)
bi/app.py                    Streamlit dashboard
notebooks/                   Jupyter analytics
scripts/take_screenshots.py  regenerates docs/screenshots/ (dashboard, notebook, diagrams)
docs/screenshots/            portfolio images
CLAUDE.md                    detailed conventions, business definitions and data quirks
```

## Architecture

### Components

```mermaid
flowchart LR
    subgraph src["Source"]
        CSV[("14 CSV files<br/>kagglehub cache<br/>(DATA_DIR)")]
    end

    subgraph orch["Container: logistics-pipeline (one-shot)"]
        ING["ingest.py<br/>DuckDB + postgres extension"]
        TRF["transform()<br/>dbtRunner"]
    end

    subgraph docker["Container: logistics-warehouse (postgres:19)"]
        PG[("Postgres<br/>db: logistics")]
    end

    ENV[/".env<br/>PG_HOST · PG_PORT · PG_USER<br/>PG_PASSWORD · PG_DATABASE · DATA_DIR"/]

    CSV -- "read_csv (bind mount, read-only)" --> ING
    ING -- "CREATE TABLE raw.*" --> PG
    TRF -- "dbt build (SQL)" --> PG

    subgraph consumers["Consumers (read-only, via warehouse.py)"]
        BI["Container: logistics-bi<br/>Streamlit · :8501<br/>BI reporting"]
        NB["Host: Jupyter<br/>notebooks/<br/>analytics"]
    end

    PG -- "mart_* (DuckDB READ_ONLY attach)" --> BI
    PG -- "mart_* + core facts" --> NB

    ENV -.-> ING
    ENV -.-> TRF
    ENV -.-> docker
    ENV -.-> consumers
```

### Warehouse layers

```mermaid
flowchart LR
    RAW["<b>raw</b><br/>tables · full replace<br/>1:1 CSV + _source_file, _loaded_at"]
    STG["<b>staging</b><br/>views · stg_*<br/>rename · cast · clean"]
    INT["<b>intermediate</b><br/>views · int_*<br/>joins · business logic"]
    MRT["<b>marts</b><br/>tables<br/>conformed dims & facts"]
    DM["<b>mart_*</b><br/>tables<br/>per-domain datamarts"]

    BI["<b>Streamlit</b><br/>BI reporting"]
    NB["<b>Jupyter</b><br/>analytics"]

    RAW --> STG --> INT --> MRT --> DM
    INT --> DM
    DM --> BI
    DM --> NB
    MRT -. "detail drill-down" .-> NB

    classDef ingest fill:#fde68a,stroke:#b45309,color:#000
    classDef dbt fill:#bfdbfe,stroke:#1d4ed8,color:#000
    classDef consumer fill:#bbf7d0,stroke:#15803d,color:#000
    class RAW ingest
    class STG,INT,MRT,DM dbt
    class BI,NB consumer
```

Yellow is loaded by the DuckDB ingest, blue is built by dbt, and green are the consumers.

### dbt models and datamarts

```mermaid
flowchart LR
    subgraph STG["staging (views)"]
        s1["stg_loads · stg_trips<br/>stg_delivery_events<br/>stg_fuel_purchases<br/>stg_maintenance_records<br/>stg_safety_incidents"]
        s2["stg_customers · stg_routes<br/>stg_drivers · stg_trucks<br/>stg_trailers · stg_facilities"]
        s3["stg_driver_monthly_metrics<br/>stg_truck_utilization_metrics"]
    end

    subgraph INT["intermediate (views)"]
        i1["int_trip_stops<br/>int_trip_incidents<br/>int_fuel_price_monthly"]
        i2["int_trips_enriched"]
    end

    subgraph CORE["marts (conformed)"]
        dims["dim_date · dim_customer · dim_route<br/>dim_facility · dim_driver<br/>dim_truck · dim_trailer"]
        facts["fct_trips · fct_delivery_events<br/>fct_fuel_purchases · fct_maintenance_events<br/>fct_safety_incidents"]
    end

    subgraph DM["datamarts"]
        ops["<b>mart_operations</b><br/>ops_lane_monthly<br/>ops_customer_monthly<br/>ops_kpis_monthly"]
        fleet["<b>mart_fleet</b><br/>fleet_truck_monthly<br/>fleet_fuel_purchases_monthly"]
        drv["<b>mart_drivers</b><br/>driver_monthly_performance<br/>driver_scorecard"]
        saf["<b>mart_safety</b><br/>safety_incidents_monthly"]
    end

    s1 --> i1 --> i2
    s1 --> i2
    s2 --> i2
    s2 --> dims
    i2 --> facts
    s1 --> facts
    dims --> DM
    facts --> DM
    s3 -. "reconciliation tests" .-> fleet
    s3 -. "reconciliation tests" .-> drv
```

| Datamart | Model | Grain | Answers |
|---|---|---|---|
| `mart_operations` | `ops_lane_monthly` | route × month | Lane profitability, revenue/mile vs rate card, on-time |
| | `ops_customer_monthly` | customer × month | Revenue, contribution, service level, detention by account |
| | `ops_kpis_monthly` | month | Network volume, revenue, margin, fuel, seasonality |
| `mart_fleet` | `fleet_truck_monthly` | truck × month | Utilization, maintenance cost/mile, downtime, revenue/mile |
| | `fleet_fuel_purchases_monthly` | state × month | Fuel card spend and price by state |
| `mart_drivers` | `driver_monthly_performance` | driver × month | Miles, MPG, idle, on-time, revenue, incidents |
| | `driver_scorecard` | driver | Lifetime productivity, efficiency, service and safety |
| `mart_safety` | `safety_incidents_monthly` | month × incident type | Incident counts, costs, rates per million miles |

Key definitions: `total_revenue` = linehaul + fuel surcharge + accessorials; `estimated_fuel_cost` = gallons burned ×
monthly average pump price; `contribution_after_fuel` = total_revenue − estimated_fuel_cost (the source has no driver
pay or overhead, so it is not a net margin).

### Core dimensional model (marts)

Star schema of the conformed `marts` layer: 5 fact tables sharing 7 dimensions. Every fact foreign key is
non-null; unassigned drivers, trucks and trailers point to an `UNKNOWN` dimension row. Generated from the dbt
models into [`dbt/core.mmd`](dbt/core.mmd) (comment lines omitted here). Re-paste it when the core models change.

```mermaid
erDiagram

  "fct_trips" {
    unknown trip_id PK
    unknown customer_id FK
    unknown route_id FK
    unknown driver_id FK
    unknown truck_id FK
    unknown trailer_id FK
    unknown pickup_facility_id FK
    unknown delivery_facility_id FK
    unknown dispatch_date FK
    unknown total_revenue
  }

  "dim_date" {
    unknown date_day PK
  }

  "dim_driver" {
    unknown driver_id PK
  }

  "dim_truck" {
    unknown truck_id PK
  }

  "dim_facility" {
    unknown facility_id PK
  }

  "fct_delivery_events" {
    unknown event_id PK
    unknown facility_id FK
    unknown driver_id FK
    unknown event_date FK
  }

  "fct_fuel_purchases" {
    unknown fuel_purchase_id PK
    unknown truck_id FK
    unknown driver_id FK
    unknown purchase_date FK
  }

  "fct_safety_incidents" {
    unknown incident_id PK
    unknown driver_id FK
    unknown truck_id FK
    unknown incident_date FK
  }

  "fct_maintenance_events" {
    unknown maintenance_id PK
    unknown truck_id FK
    unknown maintenance_date FK
  }

  "dim_customer" {
    unknown customer_id PK
  }

  "dim_route" {
    unknown route_id PK
  }

  "dim_trailer" {
    unknown trailer_id PK
  }

  "fct_trips" }o--|| "dim_customer" : "customer_id"
  "fct_trips" }o--|| "dim_date" : "dispatch_date"
  "fct_trips" }o--|| "dim_driver" : "driver_id"
  "fct_trips" }o--|| "dim_facility" : "delivery_facility_id"
  "fct_trips" }o--|| "dim_facility" : "pickup_facility_id"
  "fct_trips" }o--|| "dim_route" : "route_id"
  "fct_trips" }o--|| "dim_trailer" : "trailer_id"
  "fct_trips" }o--|| "dim_truck" : "truck_id"
  "fct_delivery_events" }o--|| "dim_date" : "event_date"
  "fct_delivery_events" }o--|| "dim_driver" : "driver_id"
  "fct_delivery_events" }o--|| "dim_facility" : "facility_id"
  "fct_fuel_purchases" }o--|| "dim_date" : "purchase_date"
  "fct_fuel_purchases" }o--|| "dim_driver" : "driver_id"
  "fct_fuel_purchases" }o--|| "dim_truck" : "truck_id"
  "fct_safety_incidents" }o--|| "dim_date" : "incident_date"
  "fct_safety_incidents" }o--|| "dim_driver" : "driver_id"
  "fct_safety_incidents" }o--|| "dim_truck" : "truck_id"
  "fct_maintenance_events" }o--|| "dim_date" : "maintenance_date"
  "fct_maintenance_events" }o--|| "dim_truck" : "truck_id"
```

### Pipeline run

```mermaid
sequenceDiagram
    actor U as User
    participant DC as docker compose
    participant PG as warehouse (Postgres)
    participant P as pipeline (DuckDB + dbt)
    participant BI as bi (Streamlit)

    U->>DC: docker compose up -d --build
    DC->>PG: start, wait until healthy
    DC->>P: start (after warehouse healthy)
    loop each CSV in /data
        P->>PG: reload raw table (DELETE + INSERT, CREATE on first load)
        P->>P: verify row count CSV = table
    end
    P->>PG: dbt build: staging → intermediate → marts → mart_*
    P-->>DC: exit 0 (on failure bi does not start)
    DC->>BI: start (after pipeline completed successfully)
    U->>BI: http://localhost:8501
    BI->>PG: read mart_* (read-only)
    Note over U,PG: Analytics: notebooks on the host query the same warehouse via localhost:5432
```

### Source data model

Relationships between the raw source tables (keys only).

```mermaid
erDiagram
    customers ||--o{ loads : places
    routes ||--o{ loads : "runs on"
    loads ||--|| trips : "fulfilled by"
    drivers ||--o{ trips : drives
    trucks ||--o{ trips : "used in"
    trailers ||--o{ trips : "used in"
    trips ||--o{ fuel_purchases : incurs
    trips ||--o{ delivery_events : has
    facilities ||--o{ delivery_events : "occurs at"
    trips ||--o{ safety_incidents : "involved in"
    trucks ||--o{ maintenance_records : receives
    drivers ||--o{ driver_monthly_metrics : "aggregated by month"
    trucks ||--o{ truck_utilization_metrics : "aggregated by month"

    customers { string customer_id PK }
    routes { string route_id PK }
    loads { string load_id PK
            string customer_id FK
            string route_id FK }
    trips { string trip_id PK
            string load_id FK
            string driver_id FK
            string truck_id FK
            string trailer_id FK }
    drivers { string driver_id PK }
    trucks { string truck_id PK }
    trailers { string trailer_id PK }
    facilities { string facility_id PK }
    fuel_purchases { string fuel_purchase_id PK
                     string trip_id FK }
    delivery_events { string event_id PK
                      string trip_id FK
                      string facility_id FK }
    safety_incidents { string incident_id PK
                       string trip_id FK }
    maintenance_records { string maintenance_id PK
                          string truck_id FK }
    driver_monthly_metrics { string driver_id FK
                             date month }
    truck_utilization_metrics { string truck_id FK
                                date month }
```
