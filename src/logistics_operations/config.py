"""Single source of connection settings, read from `.env` at the project root."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DBT_DIR = PROJECT_ROOT / "dbt"

# Export .env into os.environ so dbt's env_var() sees the same values.
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("PG_HOST", "localhost")
    port: int = int(os.getenv("PG_PORT", "5432"))
    user: str = os.getenv("PG_USER", "warehouse")
    password: str = os.getenv("PG_PASSWORD", "warehouse")
    database: str = os.getenv("PG_DATABASE", "logistics")
    data_dir: Path = Path(os.getenv("DATA_DIR", ""))

    @property
    def libpq_dsn(self) -> str:
        """libpq key/value string, used by DuckDB's postgres extension."""
        return (
            f"host={self.host} port={self.port} dbname={self.database} "
            f"user={self.user} password={self.password}"
        )


settings = Settings()
