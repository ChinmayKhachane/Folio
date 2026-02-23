"""
Export router — file download endpoints.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.holding_service import HoldingService
from app.services.export_service import ExportService

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/csv")
async def export_combined_csv(session: AsyncSession = Depends(get_session)):
    """Download a combined CSV of all active holdings."""
    holding_service = HoldingService(session)
    export_service = ExportService(holding_service)
    path = await export_service.export_combined_csv()
    return FileResponse(path, media_type="text/csv", filename="combined_holdings.csv")


@router.get("/csv/{brokerage}")
async def export_brokerage_csv(
    brokerage: str,
    session: AsyncSession = Depends(get_session),
):
    """Download CSV for a specific brokerage's holdings."""
    holding_service = HoldingService(session)
    export_service = ExportService(holding_service)
    path = await export_service.export_brokerage_csv(brokerage.lower())
    return FileResponse(
        path, media_type="text/csv", filename=f"{brokerage}_holdings.csv"
    )
