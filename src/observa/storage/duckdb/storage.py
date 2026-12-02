"""DuckDB storage facade for telemetry writers and readers."""

from __future__ import annotations

from observa.storage.duckdb.connection import DuckDBConnectionManager
from observa.storage.duckdb.reader import DuckDBReader
from observa.storage.duckdb.writer import DuckDBWriter


class DuckDBStorage:
    def __init__(self, path: str) -> None:
        self.connection_manager = DuckDBConnectionManager(path)
        self.reader = DuckDBReader(self.connection_manager)
        self.writer = DuckDBWriter(self.connection_manager)

    def initialize(self) -> None:
        self.connection_manager.execute(
            """
            CREATE TABLE IF NOT EXISTS logs (
                project_id VARCHAR NOT NULL, stream VARCHAR, ts_ns BIGINT NOT NULL,
                observed_ts_ns BIGINT, severity_number INTEGER, severity_text VARCHAR,
                body VARCHAR, attributes JSON, resource_attributes JSON,
                scope_name VARCHAR, scope_version VARCHAR, trace_id VARCHAR,
                span_id VARCHAR, flags INTEGER, dropped_attributes_count INTEGER,
                ingested_at BIGINT
            )
            """
        )
        self.connection_manager.execute(
            """
            CREATE TABLE IF NOT EXISTS metrics (
                project_id VARCHAR NOT NULL, name VARCHAR, description VARCHAR,
                unit VARCHAR, metric_type VARCHAR, ts_ns BIGINT, start_ts_ns BIGINT,
                value DOUBLE, count BIGINT, sum DOUBLE, min DOUBLE, max DOUBLE,
                quantile_values JSON, bucket_counts JSON, explicit_bounds JSON,
                attributes JSON, resource_attributes JSON, scope_name VARCHAR,
                scope_version VARCHAR, ingested_at BIGINT
            )
            """
        )
        self.connection_manager.execute(
            """
            CREATE TABLE IF NOT EXISTS spans (
                project_id VARCHAR NOT NULL, trace_id VARCHAR, span_id VARCHAR,
                parent_span_id VARCHAR, name VARCHAR, kind VARCHAR, start_ns BIGINT,
                end_ns BIGINT, attributes JSON, resource_attributes JSON,
                scope_name VARCHAR, scope_version VARCHAR, status_code VARCHAR,
                status_message VARCHAR, events JSON, links JSON, flags INTEGER,
                ingested_at BIGINT
            )
            """
        )

    def close(self) -> None:
        self.connection_manager.close()
