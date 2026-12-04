# Logistics data warehouse: PostgreSQL 19 with warehouse schemas pre-created.
FROM postgres:19

# Scripts here run once, on first start against an empty data volume.
COPY initdb/ /docker-entrypoint-initdb.d/

HEALTHCHECK --interval=5s --timeout=5s --start-period=10s --retries=10 \
  CMD pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" || exit 1
