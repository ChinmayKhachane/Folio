"""
Holdings router — query and manage holdings.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.holding_service import HoldingService

router = APIRouter(prefix="/holdings", tags=["holdings"])


@router.get("/")
async def get_holdings(
    brokerage: str | None = Query(default=None, description="Filter by brokerage"),
    session: AsyncSession = Depends(get_session),
):
    """Get all active holdings, optionally filtered by brokerage."""
    service = HoldingService(session)
    holdings = await service.get_all(brokerage=brokerage)
    return [h.to_dict() for h in holdings]


@router.get("/symbol/{symbol}")
async def get_holdings_by_symbol(
    symbol: str,
    session: AsyncSession = Depends(get_session),
):
    """Get all active holdings for a specific symbol across brokerages."""
    service = HoldingService(session)
    holdings = await service.get_by_symbol(symbol)
    if not holdings:
        raise HTTPException(404, f"No holdings found for symbol: {symbol}")
    return [h.to_dict() for h in holdings]


@router.delete("/{brokerage}")
async def delete_brokerage_holdings(
    brokerage: str,
    session: AsyncSession = Depends(get_session),
):
    """Remove all holdings and uploads for a brokerage."""
    service = HoldingService(session)
    count = await service.delete_by_brokerage(brokerage.lower())
    return {"message": f"Removed {count} holdings from {brokerage}"}


@router.delete("/")
async def clear_all_holdings(
    session: AsyncSession = Depends(get_session),
):
    """Delete all holdings and uploads."""
    service = HoldingService(session)
    count = await service.delete_all()
    return {"message": f"Cleared {count} holdings"}
