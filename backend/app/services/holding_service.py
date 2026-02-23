"""
Holding service — data access layer for holdings.

Only queries holdings from ACTIVE uploads so superseded data is excluded
from all views and analytics.
"""

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.holding import Holding
from app.models.upload import Upload, UploadStatus


class HoldingService:
    """Query and manage holdings in the database."""

    def __init__(self, session: AsyncSession):
        self._session = session

    def _active_holdings_query(self):
        """Base query: only holdings linked to active uploads."""
        return (
            select(Holding)
            .join(Upload, Holding.upload_id == Upload.id)
            .where(Upload.status == UploadStatus.ACTIVE)
        )

    async def get_all(self, brokerage: str | None = None) -> list[Holding]:
        """
        Retrieve all active holdings, optionally filtered by brokerage.
        """
        query = self._active_holdings_query()
        if brokerage:
            query = query.where(Holding.brokerage == brokerage.lower())
        query = query.order_by(Holding.market_value.desc())

        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_by_symbol(self, symbol: str) -> list[Holding]:
        """Get all active holdings for a specific symbol across brokerages."""
        query = self._active_holdings_query().where(
            Holding.symbol == symbol.upper()
        )
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_count(self, brokerage: str | None = None) -> int:
        """Count active holdings, optionally for a specific brokerage."""
        query = (
            select(func.count(Holding.id))
            .join(Upload, Holding.upload_id == Upload.id)
            .where(Upload.status == UploadStatus.ACTIVE)
        )
        if brokerage:
            query = query.where(Holding.brokerage == brokerage.lower())
        result = await self._session.execute(query)
        return result.scalar_one()

    async def delete_by_brokerage(self, brokerage: str) -> int:
        """
        Delete all holdings and uploads for a brokerage. Returns count deleted.
        """
        # Get upload IDs first
        upload_result = await self._session.execute(
            select(Upload.id).where(Upload.brokerage == brokerage.lower())
        )
        upload_ids = [row[0] for row in upload_result.all()]

        if not upload_ids:
            return 0

        # Delete holdings linked to those uploads
        count_result = await self._session.execute(
            select(func.count(Holding.id)).where(Holding.upload_id.in_(upload_ids))
        )
        count = count_result.scalar_one()

        await self._session.execute(
            delete(Holding).where(Holding.upload_id.in_(upload_ids))
        )
        await self._session.execute(
            delete(Upload).where(Upload.id.in_(upload_ids))
        )
        await self._session.commit()
        return count

    async def delete_all(self) -> int:
        """Delete all holdings and uploads. Returns count deleted."""
        count_result = await self._session.execute(select(func.count(Holding.id)))
        count = count_result.scalar_one()

        await self._session.execute(delete(Holding))
        await self._session.execute(delete(Upload))
        await self._session.commit()
        return count
