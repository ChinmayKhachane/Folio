"""Pydantic schemas for portfolio analytics / summary responses."""

from pydantic import BaseModel


class BrokerageBreakdown(BaseModel):
    market_value: float
    cost_basis: float
    gain_loss: float
    gain_loss_percent: float
    allocation_percent: float
    count: int


class AssetBreakdown(BaseModel):
    market_value: float
    allocation_percent: float
    count: int


class AggregatedHolding(BaseModel):
    """A symbol aggregated across all brokerages."""
    symbol: str
    description: str
    total_quantity: float
    total_value: float
    total_cost: float
    gain_loss: float
    gain_loss_percent: float
    allocation_percent: float
    brokerages: list[str]


class PortfolioSummary(BaseModel):
    total_value: float
    total_cost_basis: float
    total_gain_loss: float
    total_gain_loss_percent: float
    holdings_count: int
    unique_symbols: int
    brokerages: dict[str, BrokerageBreakdown]
    by_asset_type: dict[str, AssetBreakdown]
    top_holdings: list[AggregatedHolding]
    overlapping_holdings: list[AggregatedHolding]


class BrokerageSummary(BaseModel):
    brokerage: str
    total_value: float
    total_cost_basis: float
    total_gain_loss: float
    total_gain_loss_percent: float
    holdings_count: int
    holdings: list[dict]
    top_winners: list[dict]
    top_losers: list[dict]
    by_asset_type: dict[str, float]
    by_account: dict[str, dict]
