# Logistics Operations Data Warehouse

End-to-end data platform for a trucking/logistics dataset.
Stack: **Postgres 19** (Docker) as the warehouse, **DuckDB** for ingestion, **dbt (dbt-postgres)** for
all transformations, **minimal Python** (`src/logistics_operations/`) for orchestration, and two consumers
that read the datamarts: **Streamlit** BI (`bi/app.py`) and **Jupyter** analytics (`notebooks/`).

Flow: CSV → DuckDB → `raw` → dbt (`staging` → `intermediate` → `marts` → `mart_<domain>`) → Streamlit / Jupyter.

## Status
- [x] Postgres container + warehouse schemas
- [x] Ingest: 14 CSVs → `raw.*` (DuckDB `postgres` extension)
- [x] dbt project scaffold + `raw` sources declared
- [x] Data modelling v1: staging (14) → intermediate (4) → core marts (7 dims/5 facts) → 4 datamarts (8 models)
- `uv run logistics-operations transform` → 169 nodes, all passing (incl. source reconciliation tests)
- [x] BI: Streamlit dashboard (`bi/app.py`), 5 tabs over the mart_* schemas
- [x] Analytics: `notebooks/01_logistics_analysis.ipynb` (executed, with findings)
- [x] Containerized: `docker compose up -d --build` → warehouse → pipeline (one-shot) → bi

## Layout
```
docker-compose.yml              # services: warehouse (Postgres), pipeline (one-shot ingest+dbt), bi (Streamlit :8501)
docker/app/Dockerfile           # app image for pipeline + bi (uv 0.13.12, python:3.14-slim, non-root `app`)
.dockerignore                   # excludes .env, .venv, notebooks/, docker/, dbt artifacts
docker/postgres/Dockerfile      # FROM postgres:19 + initdb scripts + healthcheck
docker/postgres/initdb/*.sql    # runs ONLY on first start with an empty volume
.env / .env.example             # single access point: PG_HOST/PORT/USER/PASSWORD/DATABASE, DATA_DIR
src/logistics_operations/
  __init__.py                   # CLI entry `logistics-operations [ingest|transform|all]`
  config.py                     # loads .env into os.environ, exposes `settings`, DBT_DIR
  ingest.py                     # DuckDB: read_csv → pg.raw.<file_stem>, full replace, row-count check
  warehouse.py                  # consumers' read-only access: query(sql) / table(schema, name) → DataFrame
bi/app.py                       # Streamlit dashboard (reads mart_* only)
notebooks/                      # Jupyter analytics (numbered: 01_…, 02_…)
dbt/
  dbt_project.yml, profiles.yml # profile reads PG_* via env_var(); profiles dir = dbt/
  macros/generate_schema_name.sql  # +schema used verbatim (no <target>_ prefix)
  models/staging/_sources.yml   # source('raw', '<table>') for all 14 tables
  models/{staging,intermediate,marts}/
```

## Commands
```bash
docker compose up -d --build                 # whole stack: warehouse -> pipeline -> bi (reads .env)
docker compose up -d warehouse               # DB only, for host development
docker compose run --rm pipeline             # re-run ingest + dbt in a container
docker compose logs pipeline                 # pipeline output (it exits 0 when done)
uv run logistics-operations                  # ingest + dbt build
uv run logistics-operations ingest           # CSV → raw only
uv run logistics-operations transform        # dbt deps + build only
uv run logistics-operations bi               # Streamlit on :8501
uv run logistics-operations notebook         # JupyterLab on notebooks/
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/<nb>.ipynb   # headless re-run
# ad-hoc dbt (dbt does not read .env itself, so pass it via uv):
uv run --env-file .env dbt <cmd> --project-dir dbt --profiles-dir dbt
docker exec -it logistics-warehouse psql -U warehouse -d logistics
docker compose down -v                       # wipe DB (re-runs initdb on next start)
```
Default connection: `postgresql://warehouse:warehouse@localhost:5432/logistics`.

## dbt model inventory
```
staging/        stg_<source_table>            14 views, 1:1 with raw; rename/cast only (+ derived flags, minutes_late)
intermediate/   int_fuel_price_monthly        volume-weighted pump price per month
                int_trip_stops                pickup/delivery events pivoted to trip
                int_trip_incidents            incidents rolled up to trip
                int_trips_enriched            trip + load + route + stops + incidents + estimated fuel cost
marts/core/     dim_date, dim_customer, dim_route, dim_facility, dim_driver*, dim_truck*, dim_trailer*
                fct_trips (trip = load), fct_delivery_events, fct_fuel_purchases,
                fct_maintenance_events, fct_safety_incidents          (* has UNKNOWN member)
marts/operations → mart_operations: ops_lane_monthly, ops_customer_monthly, ops_kpis_monthly
marts/fleet      → mart_fleet:      fleet_truck_monthly, fleet_fuel_purchases_monthly
marts/drivers    → mart_drivers:    driver_monthly_performance, driver_scorecard
marts/safety     → mart_safety:     safety_incidents_monthly
tests/          assert_driver_monthly_reconciles, assert_fleet_truck_monthly_reconciles,
                assert_trip_revenue_matches_loads
```
Modelling rules:
- Facts are Kimball-style: natural string IDs as keys; FK columns never NULL (coalesce to `var('unknown_key')`
  = `'UNKNOWN'`, which exists as a row in dim_driver/dim_truck/dim_trailer).
- Facts hold additive measures. Ratios (rates, per-mile, margin) live in datamarts, computed as sum/sum.
- Money: always `{{ money('col') }}` macro → `numeric(…,2)`.
- New datamart = new `models/marts/<domain>/` folder + `+schema: mart_<domain>` in dbt_project.yml +
  entries in `models/marts/_datamarts.yml`. Datamarts select from core dims/facts, not from staging.
- Project vars: `unknown_key`, `date_spine_start/end` (2022-01-01..2025-12-31), `as_of_date` (2024-12-31).
- PII (driver license_number, date_of_birth; fuel_card_number) stays in staging and is not exposed in marts.

## Business definitions
- `linehaul_revenue` = source `loads.revenue`. `total_revenue` = linehaul + fuel_surcharge + accessorial_charges.
  The source monthly metric tables' `total_revenue` is **linehaul only**.
- `estimated_fuel_cost` = trip `fuel_gallons_used` × month's volume-weighted fuel card price. Fuel card
  purchases are NOT trip consumption (purchased gallons are ~2.8× gallons burned, and 8.5k trips have no
  purchases), so actual spend is reported separately (`fct_fuel_purchases`, `fleet_fuel_purchases_monthly`).
- `contribution_after_fuel` = total_revenue − estimated_fuel_cost. The source has no driver pay, insurance
  or overhead, so this is not a net margin.
- On-time: use source `is_on_time` (no fixed lateness threshold reproduces it). `on_time_delivery_rate`
  = share of Delivery events on time (matches source driver metrics). `minutes_late` is actual − scheduled.
- `utilization_rate` = trips in month / days in month (exactly reproduces source).
- `average_mpg` in monthly marts = mean of trip MPG (source definition). Scorecards use miles/gallons.
- Safety rates are per million fleet miles of the same month (exposure from fct_trips).

## Warehouse layers (schemas)
| schema | owner | materialization | purpose |
|---|---|---|---|
| `raw` | Python/DuckDB ingest | tables (full replace) | 1:1 CSV landing + `_source_file`, `_loaded_at` |
| `staging` | dbt | view | rename/cast/clean, one model per source (`stg_<table>`) |
| `intermediate` | dbt | view | reusable joins & business logic (`int_…`) |
| `marts` | dbt | table | shared conformed dims/facts (`models/marts/core/`) |
| `mart_<domain>` | dbt | table | per-domain datamarts. Set `+schema: mart_<domain>` in a `models/marts/<domain>/` folder |

## Source data
- Location: `DATA_DIR` = `~/.cache/kagglehub/datasets/yogape/logistics-operations-database/versions/1`
  (kaggle `yogape/logistics-operations-database`). `DATABASE_SCHEMA.txt` there documents keys and relationships.
- Tables (rows): customers 200, drivers 150, trucks 120, trailers 180, facilities 50, routes 58,
  loads 85,410, trips 85,410, delivery_events 170,820, fuel_purchases 196,442, maintenance_records 2,920,
  safety_incidents 170, driver_monthly_metrics 4,464 (driver_id+month), truck_utilization_metrics 3,312 (truck_id+month).
- Grain/keys: loads→customers, routes; trips 1:1 loads; trips→drivers/trucks/trailers; fuel_purchases,
  delivery_events, safety_incidents → trips; maintenance_records → trucks.
- Dates span roughly 2022–2024.

## Docker
- One app image serves `pipeline` (`command: logistics-operations all`) and `bi` (default CMD = streamlit).
  `bi` depends on `pipeline: service_completed_successfully`, so a failing dbt test keeps the dashboard down.
- In containers, `PG_HOST=warehouse` and `PG_PORT=5432` are set by compose (`x-app-env`). They override `.env`,
  which is not copied into the image. `DATA_DIR` is bind-mounted read-only at `/data`.
- The DuckDB `postgres` extension and `dbt deps` are baked in at build time. `transform` runs `dbt deps` only
  when `dbt/dbt_packages` is missing. After changing `packages.yml`, run `dbt deps` locally and rebuild.
- Code, model or dashboard changes need `docker compose up -d --build` (nothing is mounted for hot reload).
- Keep the uv version in the Dockerfile in step with the local uv that writes `uv.lock`.
- Port clash: the `bi` container and `uv run logistics-operations bi` both default to 8501.

## Consumers (BI + analytics)
- Always go through `logistics_operations.warehouse` (DuckDB attaches Postgres `READ_ONLY`; tables are
  `pg.<schema>.<table>`; SQL is the DuckDB dialect). Don't add psycopg/SQLAlchemy.
- `pg_enable_remote_pushdown` is disabled there. DuckDB 2.0.1's postgres extension crashes (INTERNAL Error)
  on `select * … order by 1` with pushdown on.
- Charts use Altair (`hbar`, `lines`, `monthly_bars` helpers): bars sorted by value, full labels
  (`alt.Step` height per bar), `zero=False` only on line charts and labelled "(axis not from zero)".
- Streamlit reads `mart_*` only; keep business logic in dbt. If the dashboard needs a new measure, add it to a datamart.
  Cache: `st.cache_data(ttl=600)`; ratios are re-aggregated as sum/sum (or volume-weighted) after filtering.
- Verify the dashboard headless with `streamlit.testing.v1.AppTest.from_file('bi/app.py').run()` (check `at.exception`).
- Notebooks read datamarts or core facts (never `raw`/`staging`), are committed with outputs, and end with a
  findings section whose numbers come from the executed outputs.
- Dependency groups `bi` and `analytics` are installed by default (`[tool.uv] default-groups`).

## Screenshots (portfolio)
- `uv run --group docs python scripts/take_screenshots.py` (stack must be up) → `docs/screenshots/*.png`:
  5 dashboard tabs, 4 notebook cells (indices in `NOTEBOOK_CELLS`; update if notebook cells move),
  `dbt/core.mmd` ERD (forced `direction LR`) and the first two README mermaid blocks.
- Uses Playwright with system Chrome (`channel="chrome"`); mermaid.js comes from jsDelivr. Diagrams need a fresh
  page: after visiting the notebook's file:// URL, `set_content` keeps that origin and the CDN module won't load.
- After changing `bi/app.py`, rebuild the container (`docker compose up -d --build --no-deps bi`) before shooting.

## Conventions & gotchas
- Python stays thin: orchestration only. Put all business logic in dbt SQL.
- Raw types are DuckDB-inferred (`sample_size=-1`): dates/timestamps/booleans come through typed, but
  **money columns land as `double precision`**. Cast them to `numeric(12,2)` in staging.
- Empty CSV fields (e.g. `drivers.termination_date`) land as NULL.
- `driver_monthly_metrics` / `truck_utilization_metrics` are pre-aggregated in the source. The marts rebuild
  them from transactions, and singular tests in `dbt/tests/` assert they reconcile.
- ~2% of trips have NULL driver/truck/trailer (unassigned, not orphans).
- `delivery_events.location_city` rarely matches the facility's city (synthetic data). Use `dim_facility` for location.
- On-time delivery is only ~45% across the board. That's a property of the data, not a bug.
- **Names are not unique**: 25 driver names and many customer names repeat (e.g. 7 different "First Group"
  customers, 2 different "Thomas Gonzalez" drivers). Always group and select by `*_id`, and label with name · id.
- 28 trucks (status Inactive/Maintenance) never ran a trip but carry 24.5% of maintenance cost. Exclude them from
  per-mile ratios (their cost would be divided by other trucks' miles); report them separately.
- Notebook markdown: never write `$` (Jupyter/nbconvert treat `$…$` as math and it breaks tables). Write `USD`.
  Avoid bare `|` inside markdown table cells.
- When selecting partial builds, remember `dim_date` has no upstream (`--select staging+` skips it).
- Ingest is idempotent: existing `raw` tables are emptied and reloaded (DELETE + INSERT BY NAME, one transaction
  per table), never dropped, because dbt staging views depend on them. A changed CSV schema fails loudly. To
  recreate a table, `DROP TABLE raw.<t> CASCADE`, then run ingest + transform.
- initdb SQL only runs on an empty volume. To change it later, use `docker compose down -v` or a migration.
- Python 3.14 + dbt-core 1.x (`dbt-postgres` adapter). dbt prints a "v2 available" banner; ignore it.
- `.env` is gitignored. Keep `.env.example` in sync when adding variables.
