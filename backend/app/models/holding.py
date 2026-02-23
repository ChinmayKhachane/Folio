"""
Holding model — a single position in a brokerage account.
Linked to an Upload record for traceability.
"""

import enum
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AssetType(str, enum.Enum):
    STOCK = "stock"
    ETF = "etf"
    MUTUAL_FUND = "mutual_fund"
    BOND = "bond"
    CASH = "cash"
    OPTION = "option"
    CRYPTO = "crypto"
    OTHER = "other"


class Holding(Base):
    __tablename__ = "holdings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    upload_id: Mapped[str] = mapped_column(String(36), ForeignKey("uploads.id"), nullable=False, index=True)
    brokerage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    account: Mapped[str] = mapped_column(String(128), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), default="")
    quantity: Mapped[float] = mapped_column(Float, default=0.0)
    current_price: Mapped[float] = mapped_column(Float, default=0.0)
    market_value: Mapped[float] = mapped_column(Float, default=0.0)
    cost_basis_per_share: Mapped[float] = mapped_column(Float, default=0.0)
    cost_basis_total: Mapped[float] = mapped_column(Float, default=0.0)
    gain_loss_dollar: Mapped[float] = mapped_column(Float, default=0.0)
    gain_loss_percent: Mapped[float] = mapped_column(Float, default=0.0)
    asset_type: Mapped[AssetType] = mapped_column(Enum(AssetType), default=AssetType.STOCK)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationship back to upload
    upload: Mapped["Upload"] = relationship("Upload", back_populates="holdings")

    def __repr__(self) -> str:
        return f"<Holding {self.symbol} qty={self.quantity} val={self.market_value} brokerage={self.brokerage}>"

    def to_dict(self) -> dict:
        """Serialize to dictionary for API responses."""
        return {
            "id": self.id,
            "upload_id": self.upload_id,
            "brokerage": self.brokerage,
            "account": self.account,
            "symbol": self.symbol,
            "description": self.description,
            "quantity": self.quantity,
            "current_price": self.current_price,
            "market_value": self.market_value,
            "cost_basis_per_share": self.cost_basis_per_share,
            "cost_basis_total": self.cost_basis_total,
            "gain_loss_dollar": self.gain_loss_dollar,
            "gain_loss_percent": self.gain_loss_percent,
            "asset_type": self.asset_type.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
