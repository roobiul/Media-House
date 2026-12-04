"""PostgreSQL database connection helpers for Neon."""

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from .config import get_settings


@contextmanager
def get_db_connection() -> Iterator[psycopg.Connection]:
    """Yield a PostgreSQL connection with dict_row factory."""
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured.")
    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        yield conn


def check_db_health() -> str:
    """Verify live database connectivity."""
    settings = get_settings()
    if not settings.database_url:
        return "not_configured"
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        return "connected"
    except Exception as exc:
        return f"error: {type(exc).__name__}"
