"""
WellsTrade (Wells Fargo) CSV parser.

Expected source: WellsFargo.com → Brokerage → Holdings → Export CSV

Known columns (with variants):
  Account, Symbol, Security Description, Quantity, Price,
  Market Value, Cost Basis, Unrealized Gain/Loss, Unrealized Gain/Loss %

Quirks:
  - Account number may appear as section headers between rows
  - "CASH" row represents the cash sweep balance
  - Some exports include a "Total" row at the bottom
"""

from app.parsers.base import BaseCSVParser
from app.schemas.holding import HoldingCreate
from app.utils.helpers import safe_float, classify_asset, compute_derived_fields


class WellsTradeParser(BaseCSVParser):
    BROKERAGE_NAME = "wellstrade"
    HEADER_MARKERS = ["Symbol"]

    def __init__(self, account_label: str = ""):
        super().__init__(account_label)
        self._current_account = self._default_account

    def _extract_row(self, row: dict) -> HoldingCreate | None:
        acct = self._get(row, "Account", "Account Number", "Account Name")
        if acct:
            self._current_account = acct

        symbol = self._get(row, "Symbol", "Ticker")
        if not symbol or symbol.lower() == "total":
            return None

        description = self._get(row, "Security Description", "Description", "Name")

        quantity = safe_float(self._get(row, "Quantity", "Shares", "Qty"))
        price = safe_float(self._get(row, "Price", "Last Price", "Current Price"))
        market_value = safe_float(self._get(row, "Market Value", "Value", "Current Value"))
        cost_basis = safe_float(self._get(row, "Cost Basis", "Cost Basis Total", "Total Cost"))
        gain_loss = safe_float(self._get(row, "Unrealized Gain/Loss", "Gain/Loss", "Unrealized G/L"))
        gain_loss_pct = safe_float(self._get(row, "Unrealized Gain/Loss %", "Gain/Loss %", "% Change"))

        # WellsTrade doesn't always provide per-share cost, so we derive it
        cost_per_share = (cost_basis / quantity) if quantity != 0 else 0.0

        raw = compute_derived_fields(
            quantity=quantity,
            current_price=price,
            market_value=market_value,
            cost_basis_per_share=cost_per_share,
            cost_basis_total=cost_basis,
            gain_loss_dollar=gain_loss,
            gain_loss_percent=gain_loss_pct,
        )

        return HoldingCreate(
            brokerage=self.BROKERAGE_NAME,
            account=self._current_account,
            symbol=symbol.upper(),
            description=description,
            asset_type=classify_asset(symbol, description).value,
            **raw,
        )
