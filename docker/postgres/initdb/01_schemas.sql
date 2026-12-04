-- Warehouse layers. Runs once on first container start (empty volume).
--   raw           : 1:1 landing of source files (loaded by the Python/DuckDB ingest)
--   staging       : dbt, cleaned + typed views over raw
--   intermediate  : dbt, reusable joins/business logic
--   marts         : dbt, consumer-facing facts/dims (per-domain marts get their own schema, e.g. mart_fleet)
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS intermediate;
CREATE SCHEMA IF NOT EXISTS marts;
