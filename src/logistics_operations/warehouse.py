"""Read-only access to the warehouse for consumers (Streamlit BI, notebooks).

Queries run in DuckDB against Postgres attached READ_ONLY, so consumers can
neither modify the warehouse nor need a separate Postgres driver. Reference tables
as `pg.<schema>.<table>`, e.g. `pg.mart_operations.ops_kpis_monthly`.

    from logistics_operations.warehouse import query
    df = query("select * from pg.mart_operations.ops_kpis_monthly order by 1")
"""

from functools import cache

import duckdb
import pandas as pd

from logistics_operations.config import settings


@cache
def _connection() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("INSTALL postgres; LOAD postgres;")
    # DuckDB 2.0.1's remote pushdown crashes on some queries (e.g. `select * ... order by 1`).
    # Scan the tables instead and run the query in DuckDB; the marts are small.
    con.execute("SET pg_enable_remote_pushdown = false")
    con.execute("ATTACH ? AS pg (TYPE postgres, READ_ONLY)", [settings.libpq_dsn])
    return con


def query(sql: str, params: list | None = None) -> pd.DataFrame:
    """Run a DuckDB SQL query against the attached warehouse and return a DataFrame."""
    # cursor() gives each caller (e.g. Streamlit's threads) its own handle on the shared DB.
    return _connection().cursor().execute(sql, params or []).df()


def table(schema: str, name: str) -> pd.DataFrame:
    """Load a whole warehouse table, e.g. table("mart_drivers", "driver_scorecard")."""
    return query(f'select * from pg."{schema}"."{name}"')
