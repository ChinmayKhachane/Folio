"""
Portfolio router — aggregated analytics and summaries.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.holding_service import HoldingService
from app.services.portfolio_service import PortfolioService

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("/summary")
async def get_portfolio_summary(session: AsyncSession = Depends(get_session)):
    """
    Full portfolio summary across all brokerages.
    
    Includes: totals, per-brokerage breakdown, asset type allocation,
    top holdings (aggregated by symbol), and overlap detection.
    """
    holding_service = HoldingService(session)
    portfolio_service = PortfolioService(holding_service)
    summary = await portfolio_service.get_portfolio_summary()
    return summary.model_dump()


@router.get("/brokerage/{brokerage}")
async def get_brokerage_summary(
    brokerage: str,
    session: AsyncSession = Depends(get_session),
):
    """Detailed analytics for a single brokerage."""
    holding_service = HoldingService(session)
    portfolio_service = PortfolioService(holding_service)
    try:
        summary = await portfolio_service.get_brokerage_summary(brokerage.lower())
    except ValueError as e:
        raise HTTPException(404, str(e))
    return summary.model_dump()
