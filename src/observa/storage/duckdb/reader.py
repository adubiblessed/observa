"""Read helpers for telemetry stored in DuckDB."""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from observa.storage.duckdb.connection import DuckDBConnectionManager


class DuckDBReader:
    def __init__(self, connection_manager: DuckDBConnectionManager) -> None:
        self._connection_manager = connection_manager

    def search_logs(
        self,
        *,
        project_ids: list[UUID],
        query: str | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        if not project_ids:
            return []
        placeholders = ", ".join("?" for _ in project_ids)
        statement = f"""
            SELECT project_id, stream, ts_ns, severity_number, severity_text,
                   body, attributes, resource_attributes, trace_id, span_id
            FROM logs
            WHERE project_id IN ({placeholders})
        """
        parameters: list[Any] = [str(project_id) for project_id in project_ids]
        if query:
            statement += " AND body ILIKE ?"
            parameters.append(f"%{query}%")
        statement += " ORDER BY ts_ns DESC LIMIT ?"
        parameters.append(limit)

        with self._connection_manager._lock:
            cursor = self._connection_manager._connection.execute(statement, parameters)
            names = [column[0] for column in cursor.description]
            rows = [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
        for row in rows:
            for field in ("attributes", "resource_attributes"):
                value = row[field]
                row[field] = json.loads(value) if isinstance(value, str) else value
        return rows

    def query_metrics(
        self,
        *,
        project_ids: list[UUID],
        expr: str | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        if not project_ids:
            return []
        placeholders = ", ".join("?" for _ in project_ids)
        statement = f"""
            SELECT name, unit, ts_ns AS timestamp_unix_nano, value, attributes
            FROM metrics
            WHERE project_id IN ({placeholders}) AND value IS NOT NULL
        """
        parameters: list[Any] = [str(project_id) for project_id in project_ids]
        if expr:
            # The current explorer accepts a metric name. Expressions are
            # matched as names rather than interpolated into SQL.
            statement += " AND name = ?"
            parameters.append(expr.strip())
        statement += " ORDER BY ts_ns DESC LIMIT ?"
        parameters.append(limit)
        rows = self._query_dicts(statement, parameters)
        for row in rows:
            row["attributes"] = self._decode_json(row["attributes"])
        return rows

    def list_trace_spans(
        self,
        *,
        project_ids: list[UUID],
        limit: int,
        offset: int = 0,
    ) -> tuple[list[list[dict[str, Any]]], int]:
        if not project_ids:
            return [], 0
        placeholders = ", ".join("?" for _ in project_ids)
        where = f"project_id IN ({placeholders}) AND trace_id IS NOT NULL"
        parameters: list[Any] = [str(project_id) for project_id in project_ids]
        with self._connection_manager._lock:
            count_row = self._connection_manager._connection.execute(
                f"SELECT COUNT(DISTINCT trace_id) FROM spans WHERE {where}", parameters
            ).fetchone()
            total = int(count_row[0]) if count_row else 0
            trace_rows = self._connection_manager._connection.execute(
                f"""
                SELECT trace_id, MAX(start_ns) AS latest
                FROM spans WHERE {where}
                GROUP BY trace_id ORDER BY latest DESC LIMIT ? OFFSET ?
                """,
                [*parameters, limit, offset],
            ).fetchall()
            trace_ids = [row[0] for row in trace_rows]
            if not trace_ids:
                return [], total
            trace_placeholders = ", ".join("?" for _ in trace_ids)
            cursor = self._connection_manager._connection.execute(
                f"""
                SELECT project_id, trace_id, span_id, parent_span_id, name, kind,
                       start_ns, end_ns, attributes, resource_attributes,
                       status_code, status_message, events, links
                FROM spans WHERE project_id IN ({placeholders})
                  AND trace_id IN ({trace_placeholders})
                ORDER BY start_ns ASC
                """,
                [*parameters, *trace_ids],
            )
            names = [column[0] for column in cursor.description]
            rows = [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
        grouped: dict[str, list[dict[str, Any]]] = {trace_id: [] for trace_id in trace_ids}
        for row in rows:
            for field in ("attributes", "resource_attributes", "events", "links"):
                row[field] = self._decode_json(row[field])
            grouped[row["trace_id"]].append(row)
        return [grouped[trace_id] for trace_id in trace_ids], total

    def get_trace_spans(
        self,
        *,
        project_ids: list[UUID],
        trace_id: str,
    ) -> list[dict[str, Any]]:
        if not project_ids:
            return []
        placeholders = ", ".join("?" for _ in project_ids)
        statement = f"""
            SELECT project_id, trace_id, span_id, parent_span_id, name, kind,
                   start_ns, end_ns, attributes, resource_attributes,
                   status_code, status_message, events, links
            FROM spans
            WHERE project_id IN ({placeholders}) AND trace_id = ?
            ORDER BY start_ns ASC
        """
        rows = self._query_dicts(statement, [*(str(pid) for pid in project_ids), trace_id])
        for row in rows:
            for field in ("attributes", "resource_attributes", "events", "links"):
                row[field] = self._decode_json(row[field])
        return rows

    def _query_dicts(self, statement: str, parameters: list[Any]) -> list[dict[str, Any]]:
        with self._connection_manager._lock:
            cursor = self._connection_manager._connection.execute(statement, parameters)
            names = [column[0] for column in cursor.description]
            return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]

    @staticmethod
    def _decode_json(value: Any) -> Any:
        return json.loads(value) if isinstance(value, str) else value
