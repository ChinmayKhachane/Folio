"""Pydantic schemas for Holding data."""

from pydantic import BaseModel, Field


class HoldingCreate(BaseModel):
    """Schema produced by parsers before DB insertion."""
    brokerage: str
    account: str
    symbol: str
    description: str = ""
    quantity: float = 0.0
    current_price: float = 0.0
    market_value: float = 0.0
    cost_basis_per_share: float = 0.0
    cost_basis_total: float = 0.0
    gain_loss_dollar: float = 0.0
    gain_loss_percent: float = 0.0
    asset_type: str = "stock"


class HoldingResponse(BaseModel):
    """Schema returned by the API."""
    id: str
    upload_id: str
    brokerage: str
    account: str
    symbol: str
    description: str
    quantity: float
    current_price: float
    market_value: float
    cost_basis_per_share: float
    cost_basis_total: float
    gain_loss_dollar: float
    gain_loss_percent: float
    asset_type: str
    created_at: str | None = None

    model_config = {"from_attributes": True}
