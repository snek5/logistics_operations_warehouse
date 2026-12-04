# Logistics app image: ingest (DuckDB) + transform (dbt) + BI (Streamlit).
# One image, two compose services: `pipeline` (one-shot) and `bi` (long-running).
FROM ghcr.io/astral-sh/uv:0.13.12 AS uv
FROM python:3.14-slim-bookworm

COPY --from=uv /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 1000 app
WORKDIR /app
RUN chown app:app /app
USER app

# Dependencies first (cached layer). Notebooks/Jupyter stay on the host: skip that group.
COPY --chown=app:app pyproject.toml uv.lock .python-version README.md ./
RUN uv sync --locked --no-install-project --no-group analytics

COPY --chown=app:app src ./src
RUN uv sync --locked --no-group analytics

# Bake the DuckDB postgres extension and dbt packages into the image (no downloads at runtime).
RUN python -c "import duckdb; duckdb.sql('INSTALL postgres')"
COPY --chown=app:app dbt ./dbt
RUN dbt deps --project-dir dbt --profiles-dir dbt

COPY --chown=app:app bi ./bi

EXPOSE 8501
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "bi/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
