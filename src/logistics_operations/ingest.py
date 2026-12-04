"""Load every source CSV into Postgres `raw.<file_stem>` via DuckDB.

DuckDB reads and type-infers the CSVs, then writes them straight into Postgres
through its `postgres` extension. Each run fully replaces the raw tables' contents.

Existing tables are emptied and reloaded in a transaction rather than dropped, because
dbt staging views depend on them. A CSV whose columns no longer match its table fails
loudly; recreate it deliberately (DROP ... CASCADE, then re-run ingest and dbt).
"""

from pathlib import Path

import duckdb

from logistics_operations.config import settings

RAW_SCHEMA = "raw"


def ingest(data_dir: Path | None = None) -> dict[str, int]:
    data_dir = data_dir or settings.data_dir
    files = sorted(data_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {data_dir!s}")

    con = duckdb.connect()
    con.execute("INSTALL postgres; LOAD postgres;")
    con.execute("ATTACH ? AS pg (TYPE postgres)", [settings.libpq_dsn])
    con.execute(f"CREATE SCHEMA IF NOT EXISTS pg.{RAW_SCHEMA}")

    counts: dict[str, int] = {}
    existing = {
        name
        for (name,) in con.execute(
            "SELECT table_name FROM duckdb_tables() WHERE database_name = 'pg' AND schema_name = ?",
            [RAW_SCHEMA],
        ).fetchall()
    }

    for path in files:
        table = path.stem.lower()
        target = f"pg.{RAW_SCHEMA}.{table}"
        select = """
            SELECT *, ? AS _source_file, now() AS _loaded_at
            FROM read_csv(?, header = true, sample_size = -1)
        """
        con.execute("BEGIN")
        if table in existing:
            con.execute(f"DELETE FROM {target}")
            con.execute(f"INSERT INTO {target} BY NAME {select}", [path.name, str(path)])
        else:
            con.execute(f"CREATE TABLE {target} AS {select}", [path.name, str(path)])
        con.execute("COMMIT")
        source_rows = con.execute(
            "SELECT count(*) FROM read_csv(?, header = true)", [str(path)]
        ).fetchone()[0]
        loaded_rows = con.execute(f"SELECT count(*) FROM {target}").fetchone()[0]
        if source_rows != loaded_rows:
            raise RuntimeError(f"{table}: {source_rows} rows in CSV, {loaded_rows} loaded")
        counts[table] = loaded_rows
        print(f"  {RAW_SCHEMA}.{table:<28} {loaded_rows:>9,} rows")

    con.close()
    return counts


if __name__ == "__main__":
    ingest()
