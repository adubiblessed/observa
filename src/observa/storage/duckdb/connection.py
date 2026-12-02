"""Small synchronous DuckDB connection wrapper used by telemetry storage."""

from __future__ import annotations

from pathlib import Path
from threading import RLock
from typing import Any, Iterable

import duckdb


class DuckDBConnectionManager:
    """Own a DuckDB connection and serialize access to it."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = RLock()
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = duckdb.connect(path)

    def execute(self, query: str, parameters: Iterable[Any] | None = None) -> list[tuple[Any, ...]]:
        with self._lock:
            result = self._connection.execute(query, parameters or ())
            return result.fetchall()

    def executemany(self, query: str, rows: list[tuple[Any, ...]]) -> None:
        with self._lock:
            self._connection.executemany(query, rows)

    def close(self) -> None:
        with self._lock:
            self._connection.close()
