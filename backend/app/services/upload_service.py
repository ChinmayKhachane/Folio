"""
Upload service — orchestrates the CSV upload lifecycle.

Responsibilities:
  1. Create an Upload record
  2. Invoke the correct parser via ParserFactory
  3. Supersede any previous active uploads for the same brokerage
  4. Persist parsed holdings to the database
  5. Update upload metadata (count, total value)
"""

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.holding import Holding, AssetType
from app.models.upload import Upload, UploadStatus
from app.parsers.factory import ParserFactory
from app.schemas.holding import HoldingCreate


class UploadService:
    """Handles CSV upload processing and persistence."""

    def __init__(self, session: AsyncSession):
        self._session = session

    async def process_upload(
        self,
        brokerage: str,
        filename: str,
        content: str,
        account_label: str = "",
        is_demo: bool = False,
    ) -> Upload:
        """
        Full upload pipeline:
          parse CSV → supersede old uploads → persist new holdings → return Upload.
        
        Raises ValueError if parsing fails or yields no results.
        """
        # 1. Parse the CSV
        parser = ParserFactory.create(brokerage, account_label)
        parsed_holdings = parser.parse(content)

        if not parsed_holdings:
            raise ValueError(
                f"No holdings found in {brokerage} CSV. "
                "Check the file format and column headers."
            )

        # 2. If this is a real upload, supersede ALL demo data first
        if not is_demo:
            await self._supersede_demo_data()

        # 3. Supersede previous active uploads for this brokerage (same source type)
        await self._supersede_previous(brokerage, is_demo)

        # 4. Create the Upload record
        total_value = sum(h.market_value for h in parsed_holdings)
        upload = Upload(
            brokerage=brokerage,
            filename=filename,
            status=UploadStatus.ACTIVE,
            is_demo=is_demo,
            holdings_count=len(parsed_holdings),
            total_value=total_value,
        )
        self._session.add(upload)
        await self._session.flush()  # get upload.id assigned

        # 5. Create Holding records linked to this upload
        holding_models = [
            self._schema_to_model(h, upload.id)
            for h in parsed_holdings
        ]
        self._session.add_all(holding_models)

        # 6. Commit the transaction
        await self._session.commit()
        await self._session.refresh(upload)

        return upload

    async def process_direct_import(
            self,
            brokerage: str,
            holdings: list[HoldingCreate],
            source_label: str = "API Import",
            account_label: str = "",
            is_demo: bool = False,
    ) -> Upload:
        """
        Persist pre-parsed holdings (e.g. from an API integration) through
        the standard upload pipeline without requiring raw CSV content.

        Raises ValueError if the holdings list is empty.
        """
        if not holdings:
            raise ValueError(f"No holdings provided for {brokerage} import.")

        # If this is a real upload, supersede ALL demo data first
        if not is_demo:
            await self._supersede_demo_data()

        # Supersede previous active uploads for this brokerage
        await self._supersede_previous(brokerage, is_demo)

        # Create the Upload record
        total_value = sum(h.market_value for h in holdings)
        upload = Upload(
            brokerage=brokerage,
            filename=source_label,
            status=UploadStatus.ACTIVE,
            is_demo=is_demo,
            holdings_count=len(holdings),
            total_value=total_value,
        )
        self._session.add(upload)
        await self._session.flush()

        # Create Holding records linked to this upload
        holding_models = [
            self._schema_to_model(h, upload.id)
            for h in holdings
        ]
        self._session.add_all(holding_models)

        # Commit the transaction
        await self._session.commit()
        await self._session.refresh(upload)

        return upload

    async def get_upload_history(self) -> list[Upload]:
        """Return all uploads ordered by creation date desc."""
        result = await self._session.execute(
            select(Upload).order_by(Upload.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_active_uploads(self) -> list[Upload]:
        """Return only active (non-superseded) uploads."""
        result = await self._session.execute(
            select(Upload)
            .where(Upload.status == UploadStatus.ACTIVE)
            .order_by(Upload.created_at.desc())
        )
        return list(result.scalars().all())

    # ── Private helpers ──────────────────────────────────────────────

    async def _supersede_previous(self, brokerage: str, is_demo: bool = False) -> None:
        """Mark all existing active uploads for this brokerage (and same source type) as superseded."""
        await self._session.execute(
            update(Upload)
            .where(
                Upload.brokerage == brokerage,
                Upload.status == UploadStatus.ACTIVE,
                Upload.is_demo == is_demo,
            )
            .values(status=UploadStatus.SUPERSEDED)
        )

    async def _supersede_demo_data(self) -> None:
        """Supersede ALL active demo uploads across all brokerages."""
        await self._session.execute(
            update(Upload)
            .where(Upload.is_demo == True, Upload.status == UploadStatus.ACTIVE)
            .values(status=UploadStatus.SUPERSEDED)
        )

    @staticmethod
    def _schema_to_model(schema: HoldingCreate, upload_id: str) -> Holding:
        """Convert a HoldingCreate pydantic schema to a Holding ORM model."""
        return Holding(
            upload_id=upload_id,
            brokerage=schema.brokerage,
            account=schema.account,
            symbol=schema.symbol,
            description=schema.description,
            quantity=schema.quantity,
            current_price=schema.current_price,
            market_value=schema.market_value,
            cost_basis_per_share=schema.cost_basis_per_share,
            cost_basis_total=schema.cost_basis_total,
            gain_loss_dollar=schema.gain_loss_dollar,
            gain_loss_percent=schema.gain_loss_percent,
            asset_type=AssetType(schema.asset_type),
        )
