"""
Robinhood CSV parser.

Expected source: Robinhood.com → Account → Statements & History → Download CSV

Known columns (format A — newer):
  Instrument, Symbol, Quantity, Average Cost, Total Cost,
  Current Price, Equity, Total Return, Percent Change

Known columns (format B — older):
  Name, Symbol, Shares, Average Cost, Market Value, ...

Quirks:
  - Instrument may contain full company name with ticker in parens: "Apple Inc. (AAPL)"
  - Crypto holdings use symbols like BTC, ETH directly
  - Some exports separate Symbol into its own column, others embed it in Instrument
"""

import re

from app.parsers.base import BaseCSVParser
from app.schemas.holding import HoldingCreate
from app.utils.helpers import safe_float, classify_asset, compute_derived_fields


class RobinhoodParser(BaseCSVParser):
    BROKERAGE_NAME = "robinhood"
    HEADER_MARKERS = ["Quantity"]

    def _find_header(self, lines: list[str]) -> int:
        """Override: Robinhood headers can use Instrument or Symbol."""
        for i, line in enumerate(lines):
            lower = line.lower()
            if ("instrument" in lower or "symbol" in lower) and (
                "quantity" in lower or "shares" in lower or "equity" in lower
            ):
                return i
        return 0

    def _extract_row(self, row: dict) -> HoldingCreate | None:
        instrument = self._get(row, "Instrument", "Name")
        symbol = self._get(row, "Symbol")

        # Extract symbol from instrument if not in its own column
        if not symbol and instrument:
            match = re.search(r"\(([A-Z]{1,5})\)", instrument)
            if match:
                symbol = match.group(1)
            elif re.match(r"^[A-Z]{1,5}$", instrument):
                symbol = instrument
            else:
                symbol = instrument[:10]

        if not symbol:
            return None

        description = instrument if instrument != symbol else ""

        raw = compute_derived_fields(
            quantity=safe_float(self._get(row, "Quantity", "Shares")),
            current_price=safe_float(self._get(row, "Current Price", "Price", "Last Price")),
            market_value=safe_float(self._get(row, "Equity", "Market Value", "Total Value")),
            cost_basis_per_share=safe_float(self._get(row, "Average Cost", "Avg Cost")),
            cost_basis_total=safe_float(self._get(row, "Total Cost", "Cost Basis")),
            gain_loss_dollar=safe_float(self._get(row, "Total Return", "Gain/Loss", "Return")),
            gain_loss_percent=safe_float(self._get(row, "Percent Change", "% Change", "Percent Return")),
        )

        return HoldingCreate(
            brokerage=self.BROKERAGE_NAME,
            account=self._default_account,
            symbol=symbol.upper(),
            description=description,
            asset_type=classify_asset(symbol, description).value,
            **raw,
        )
