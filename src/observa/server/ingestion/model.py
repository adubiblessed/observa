from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Index,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Enum as SqlEnum

from observa.common.model.base import BaseModel, UTCDateTime, utc_now
from observa.server.model.project import Project
from observa.server.model.projectingestionkey import ProjectIngestionKey



class SignalType(str, enum.Enum):
    LOG = "log"
    METRIC = "metric"
    TRACE = "trace"


class IngestionMetadata(BaseModel):
    __tablename__ = "ingestion_metadata"

    __table_args__ = (
        Index(
            "ix_ingestion_metadata_received_at",
            "received_at",
        ),
        Index(
            "ix_ingestion_metadata_project_received_at",
            "project_id",
            "received_at",
        ),
        Index(
            "ix_ingestion_metadata_api_key_received_at",
            "api_key_id",
            "received_at",
        ),
    )

    api_key_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "project_ingestion_keys.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    project_id: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "projects.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    signal_type: Mapped[SignalType] = mapped_column(
        SqlEnum(SignalType),
        nullable=False,
    )

    record_count: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
    )

    source_ip: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True,
    )

    content_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    received_at: Mapped[datetime] = mapped_column(
        UTCDateTime,
        default=utc_now,
        nullable=False,
    )

    api_key: Mapped[ProjectIngestionKey | None] = relationship()

    project: Mapped[Project | None] = relationship()

    def __str__(self) -> str:
        api_key_name = self.api_key.name if self.api_key else "unknown"

        return (
            f"[{self.signal_type.value}] "
            f"{self.record_count} records via "
            f"{api_key_name} at {self.received_at}"
        )