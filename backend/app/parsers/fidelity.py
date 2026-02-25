"""
Fidelity CSV parser.

Expected source: Fidelity.com → Accounts & Trade → Portfolio → Download (CSV)

Known columns:
  Account Number, Account Name, Symbol, Description, Quantity, Last Price,
  Current Value, Average Cost Basis, Total Gain/Loss Dollar, Total Gain/Loss Percent

Quirks:
  - Account number and name are in separate columns
  - Dollar values prefixed with $ and comma-separated
  - Cash positions (FCASH**, SPAXX) may have empty quantity/price
  - Cost Basis Total column doesn't exist - must be derived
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
        # Track account - combine Account Number and Account Name
        acct_number = self._get(row, "Account Number")
        acct_name = self._get(row, "Account Name")

        if acct_number and acct_name:
            self._current_account = f"{acct_name} ({acct_number})"
        elif acct_number:
            self._current_account = acct_number
        elif acct_name:
            self._current_account = acct_name

        symbol = self._get(row, "Symbol")
        if not symbol or symbol.startswith("Account") or symbol.startswith("---"):
            return None

        # Clean symbol - remove trailing asterisks (FCASH** → FCASH)
        symbol = symbol.rstrip('*')

        description = self._get(row, "Description")

        # Extract fields that map directly
        quantity = safe_float(self._get(row, "Quantity"))
        price = safe_float(self._get(row, "Last Price"))
        market_value = safe_float(self._get(row, "Current Value"))
        cost_basis_per_share = safe_float(self._get(row, "Average Cost Basis"))
        gain_loss_dollar = safe_float(self._get(row, "Total Gain/Loss Dollar"))
        gain_loss_percent = safe_float(self._get(row, "Total Gain/Loss Percent"))

        # Special handling for cash positions with empty quantity/price
        if quantity == 0 and price == 0 and market_value > 0:
            if symbol in ("FCASH", "SPAXX", "FDRXX", "CASH"):
                quantity = market_value
                price = 1.0

        # compute_derived_fields will calculate cost_basis_total from quantity × cost_basis_per_share
        raw = compute_derived_fields(
            quantity=quantity,
            current_price=price,
            market_value=market_value,
            cost_basis_per_share=cost_basis_per_share,
            cost_basis_total=0.0,  # Will be computed
            gain_loss_dollar=gain_loss_dollar,
            gain_loss_percent=gain_loss_percent,
        )

        return HoldingCreate(
            brokerage=self.BROKERAGE_NAME,
            account=self._current_account,
            symbol=symbol.upper(),
            description=description,
            asset_type=classify_asset(symbol, description).value,
            **raw,
        )