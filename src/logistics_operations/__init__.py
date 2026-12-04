"""Minimal orchestration for the logistics warehouse.

    raw CSVs --ingest--> Postgres raw --transform (dbt)--> marts --+--> bi       (Streamlit dashboard)
                                                                   +--> notebook (Jupyter analytics)

Usage:
    uv run logistics-operations ingest     # CSV -> Postgres raw.*
    uv run logistics-operations transform  # dbt build (dbt deps first if packages are missing)
    uv run logistics-operations all        # ingest + transform (default)
    uv run logistics-operations bi         # launch the Streamlit dashboard
    uv run logistics-operations notebook   # launch JupyterLab on notebooks/
"""

import argparse
import subprocess
import sys

STEPS = ["ingest", "transform", "all", "bi", "notebook"]


def transform(*dbt_args: str) -> None:
    from dbt.cli.main import dbtRunner

    from logistics_operations.config import DBT_DIR

    args = list(dbt_args) or ["build"]
    result = dbtRunner().invoke(
        [*args, "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    )
    if not result.success:
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(prog="logistics-operations")
    parser.add_argument("step", nargs="?", default="all", choices=STEPS)
    step = parser.parse_args().step

    from logistics_operations.config import PROJECT_ROOT

    if step in ("ingest", "all"):
        from logistics_operations.ingest import ingest

        print("Ingesting CSVs into Postgres raw schema...")
        ingest()
    if step in ("transform", "all"):
        from logistics_operations.config import DBT_DIR

        print("Running dbt build...")
        if not (DBT_DIR / "dbt_packages").exists():  # already baked into the Docker image
            transform("deps")
        transform("build")
    if step == "bi":
        app = PROJECT_ROOT / "bi" / "app.py"
        sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", str(app)]))
    if step == "notebook":
        notebooks = PROJECT_ROOT / "notebooks"
        sys.exit(subprocess.call([sys.executable, "-m", "jupyter", "lab", f"--notebook-dir={notebooks}"]))
