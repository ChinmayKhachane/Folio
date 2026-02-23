"""Shared utility functions used across parsers and services."""

import re

from app.models.holding import AssetType


def safe_float(val: str | None, fallback: float = 0.0) -> float:
    """
    Parse a numeric string to float, stripping currency symbols,
    commas, percent signs, and handling blanks / placeholders.
    """
    if val is None:
        return fallback
    val = str(val).strip()
    val = val.replace("$", "").replace(",", "").replace("%", "").replace("+", "")
    if val in ("", "--", "n/a", "N/A", "nan", "—"):
        return fallback
    try:
        return float(val)
    except ValueError:
        return fallback


# Known cash-equivalent symbols
_CASH_SYMBOLS = frozenset({
    "CASH", "FCASH", "SPAXX", "FDRXX", "VMFXX", "SWVXX",
    "FZFXX", "SPRXX", "TTTXX", "FIGXX",
})


def classify_asset(symbol: str, description: str = "") -> AssetType:
    """
    Heuristic classification of a holding based on symbol and description.
    Returns an AssetType enum value.
    """
    sym = symbol.upper().strip()
    desc = description.upper()

    if sym in _CASH_SYMBOLS or "MONEY MARKET" in desc or desc == "CASH" or sym == "CASH":
        return AssetType.CASH
    if "BOND" in desc or "TREASURY" in desc or "FIXED INCOME" in desc or "GOVT" in desc:
        return AssetType.BOND
    if re.search(r"\d{2}/\d{2}/\d{4}", desc) or "CALL" in desc or "PUT" in desc:
        return AssetType.OPTION
    if sym in ("BTC", "ETH", "DOGE", "SOL", "ADA", "AVAX", "MATIC", "DOT", "XRP", "LINK", "UNI"):
        return AssetType.CRYPTO
    if "ETF" in desc:
        return AssetType.ETF
    # Many ETFs end in X but so do some mutual funds — check description
    if "MUTUAL FUND" in desc or "FD " in desc:
        return AssetType.MUTUAL_FUND
    # Vanguard, Schwab, iShares ETFs often have known suffixes
    if sym.endswith("X") and any(k in desc for k in ("VANGUARD", "SCHWAB", "ISHARES", "SPDR", "INDEX")):
        return AssetType.ETF

    return AssetType.STOCK


def compute_derived_fields(
    quantity: float,
    current_price: float,
    market_value: float,
    cost_basis_per_share: float,
    cost_basis_total: float,
    gain_loss_dollar: float,
    gain_loss_percent: float,
) -> dict:
    """
    Fill in any missing derived fields from whatever data is available.
    Returns a dict of all seven fields with computed values.
    """
    if market_value == 0 and quantity != 0 and current_price != 0:
        market_value = quantity * current_price

    if cost_basis_total == 0 and quantity != 0 and cost_basis_per_share != 0:
        cost_basis_total = quantity * cost_basis_per_share

    if cost_basis_per_share == 0 and quantity != 0 and cost_basis_total != 0:
        cost_basis_per_share = cost_basis_total / quantity

    if gain_loss_dollar == 0 and market_value != 0 and cost_basis_total != 0:
        gain_loss_dollar = market_value - cost_basis_total

    if gain_loss_percent == 0 and cost_basis_total != 0:
        gain_loss_percent = (gain_loss_dollar / cost_basis_total) * 100

    return {
        "quantity": quantity,
        "current_price": current_price,
        "market_value": market_value,
        "cost_basis_per_share": round(cost_basis_per_share, 4),
        "cost_basis_total": cost_basis_total,
        "gain_loss_dollar": gain_loss_dollar,
        "gain_loss_percent": round(gain_loss_percent, 2),
    }
