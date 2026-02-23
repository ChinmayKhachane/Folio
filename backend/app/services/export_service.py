"""
Export service — generates downloadable CSV files from active holdings.
"""

import csv
from pathlib import Path

from app.config import settings
from app.models.holding import Holding
from app.services.holding_service import HoldingService


class ExportService:
    """Generates CSV exports of portfolio data."""

    FIELDNAMES = [
        "brokerage", "account", "symbol", "description", "quantity",
        "current_price", "market_value", "cost_basis_per_share",
        "cost_basis_total", "gain_loss_dollar", "gain_loss_percent", "asset_type",
    ]

    def __init__(self, holding_service: HoldingService):
        self._holdings = holding_service

    async def export_combined_csv(self) -> Path:
        """
        Write all active holdings to a combined CSV and return the file path.
        """
        all_holdings = await self._holdings.get_all()
        output_path = settings.EXPORT_DIR / "combined_holdings.csv"

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            writer.writeheader()
            for h in all_holdings:
                writer.writerow(self._holding_to_row(h))

        return output_path

    async def export_brokerage_csv(self, brokerage: str) -> Path:
        """Export holdings for a single brokerage."""
        holdings = await self._holdings.get_all(brokerage=brokerage)
        output_path = settings.EXPORT_DIR / f"{brokerage}_holdings.csv"

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            writer.writeheader()
            for h in holdings:
                writer.writerow(self._holding_to_row(h))

        return output_path

    @staticmethod
    def _holding_to_row(h: Holding) -> dict:
        return {
            "brokerage": h.brokerage,
            "account": h.account,
            "symbol": h.symbol,
            "description": h.description,
            "quantity": h.quantity,
            "current_price": h.current_price,
            "market_value": h.market_value,
            "cost_basis_per_share": h.cost_basis_per_share,
            "cost_basis_total": h.cost_basis_total,
            "gain_loss_dollar": h.gain_loss_dollar,
            "gain_loss_percent": h.gain_loss_percent,
            "asset_type": h.asset_type.value,
        }
