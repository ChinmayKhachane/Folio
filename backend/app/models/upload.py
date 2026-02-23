"""
Upload model — records each CSV import event.
Each upload belongs to a brokerage. When a user re-uploads for the same
brokerage, the previous upload is marked superseded so only the latest
data is used in analytics while preserving full history.
"""

import enum
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Enum, Float, Integer, String, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UploadStatus(str, enum.Enum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    FAILED = "failed"


class Upload(Base):
    __tablename__ = "uploads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    brokerage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[UploadStatus] = mapped_column(
        Enum(UploadStatus), nullable=False, default=UploadStatus.ACTIVE
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    holdings_count: Mapped[int] = mapped_column(Integer, default=0)
    total_value: Mapped[float] = mapped_column(Float, default=0.0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationship: one upload → many holdings
    holdings: Mapped[list["Holding"]] = relationship(
        "Holding", back_populates="upload", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Upload {self.id[:8]} brokerage={self.brokerage} status={self.status.value} count={self.holdings_count}>"

    def mark_superseded(self) -> None:
        self.status = UploadStatus.SUPERSEDED

    def mark_failed(self, error: str) -> None:
        self.status = UploadStatus.FAILED
        self.error_message = error
