"""
Fidelity CSV parser.

Expected source: Fidelity.com → Accounts & Trade → Portfolio → Download (CSV)

Known columns (with common variants):
  Account Number/Name, Symbol, Description, Quantity, Last Price,
  Current Value, Today's Gain/Loss Dollar, Today's Gain/Loss Percent,
  Total Gain/Loss Dollar, Total Gain/Loss Percent,
  Cost Basis Per Share, Cost Basis Total, Type

Quirks:
  - File often has disclaimer lines at top/bottom
  - Account number embedded in each row or as section headers
  - Dollar values prefixed with $ and comma-separated
  - Cash positions may use "SPAXX" or "FCASH" as symbol
"""

from app.parsers.base import BaseCSVParser
from app.schemas.holding import HoldingCreate
from app.utils.helpers import safe_float, classify_asset, compute_derived_fields


class FidelityParser(BaseCSVParser):
    BROKERAGE_NAME = "fidelity"
    HEADER_MARKERS = ["Symbol", "Quantity"]

    def __init__(self, account_label: str = ""):
        super().__init__(account_label)
        self._current_account = self._default_account

    def _extract_row(self, row: dict) -> HoldingCreate | None:
        # Track account from row data
        acct = self._get(row, "Account Number/Name", "Account Name/Number", "Account Number")
        if acct:
            self._current_account = acct

        symbol = self._get(row, "Symbol")
        if not symbol or symbol.startswith("Account") or symbol.startswith("---"):
            return None

        description = self._get(row, "Description", "Security Description")
        raw = compute_derived_fields(
            quantity=safe_float(self._get(row, "Quantity", "Shares")),
            current_price=safe_float(self._get(row, "Last Price", "Price")),
            market_value=safe_float(self._get(row, "Current Value", "Market Value")),
            cost_basis_per_share=safe_float(self._get(row, "Cost Basis Per Share", "Average Cost Basis")),
            cost_basis_total=safe_float(self._get(row, "Cost Basis Total", "Cost Basis")),
            gain_loss_dollar=safe_float(self._get(row, "Total Gain/Loss Dollar", "Gain/Loss Dollar", "Unrealized Gain/Loss")),
            gain_loss_percent=safe_float(self._get(row, "Total Gain/Loss Percent", "Gain/Loss Percent")),
        )

        return HoldingCreate(
            brokerage=self.BROKERAGE_NAME,
            account=self._current_account,
            symbol=symbol.upper(),
            description=description,
            asset_type=classify_asset(symbol, description).value,
            **raw,
        )
