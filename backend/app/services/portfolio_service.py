"""
Portfolio service — computes aggregated analytics from active holdings.

All computation happens in Python over the holdings list to keep the
queries simple and database-agnostic. For very large portfolios,
these could be pushed into SQL aggregations.
"""

from app.models.holding import Holding
from app.schemas.portfolio import (
    AggregatedHolding,
    AssetBreakdown,
    BrokerageBreakdown,
    BrokerageSummary,
    PortfolioSummary,
)
from app.services.holding_service import HoldingService


class PortfolioService:
    """Computes portfolio-level analytics from raw holdings data."""

    def __init__(self, holding_service: HoldingService):
        self._holdings = holding_service

    async def get_portfolio_summary(self) -> PortfolioSummary:
        """Full cross-brokerage portfolio summary."""
        all_holdings = await self._holdings.get_all()

        if not all_holdings:
            return PortfolioSummary(
                total_value=0, total_cost_basis=0, total_gain_loss=0,
                total_gain_loss_percent=0, holdings_count=0, unique_symbols=0,
                brokerages={}, by_asset_type={}, top_holdings=[], overlapping_holdings=[],
            )

        total_value = sum(h.market_value for h in all_holdings)
        total_cost = sum(h.cost_basis_total for h in all_holdings)
        total_gl = total_value - total_cost
        total_gl_pct = (total_gl / total_cost * 100) if total_cost != 0 else 0

        brokerages = self._aggregate_by_brokerage(all_holdings, total_value)
        by_asset_type = self._aggregate_by_asset_type(all_holdings, total_value)
        symbol_map = self._aggregate_by_symbol(all_holdings, total_value)

        top_holdings = sorted(symbol_map.values(), key=lambda h: h.total_value, reverse=True)[:20]
        overlapping = [h for h in symbol_map.values() if len(h.brokerages) > 1]

        return PortfolioSummary(
            total_value=round(total_value, 2),
            total_cost_basis=round(total_cost, 2),
            total_gain_loss=round(total_gl, 2),
            total_gain_loss_percent=round(total_gl_pct, 2),
            holdings_count=len(all_holdings),
            unique_symbols=len(symbol_map),
            brokerages=brokerages,
            by_asset_type=by_asset_type,
            top_holdings=top_holdings,
            overlapping_holdings=overlapping,
        )

    async def get_brokerage_summary(self, brokerage: str) -> BrokerageSummary:
        """Detailed analytics for a single brokerage."""
        filtered = await self._holdings.get_all(brokerage=brokerage)

        if not filtered:
            raise ValueError(f"No active holdings found for brokerage: {brokerage}")

        total_value = sum(h.market_value for h in filtered)
        total_cost = sum(h.cost_basis_total for h in filtered)
        total_gl = total_value - total_cost
        total_gl_pct = (total_gl / total_cost * 100) if total_cost != 0 else 0

        sorted_by_gl = sorted(filtered, key=lambda h: h.gain_loss_dollar, reverse=True)
        winners = [h.to_dict() for h in sorted_by_gl[:5]]
        losers = [h.to_dict() for h in sorted_by_gl[-5:][::-1]]

        # Asset type breakdown
        asset_map: dict[str, float] = {}
        for h in filtered:
            key = h.asset_type.value
            asset_map[key] = asset_map.get(key, 0) + h.market_value

        # Account breakdown
        account_map: dict[str, dict] = {}
        for h in filtered:
            if h.account not in account_map:
                account_map[h.account] = {"market_value": 0, "count": 0}
            account_map[h.account]["market_value"] += h.market_value
            account_map[h.account]["count"] += 1

        return BrokerageSummary(
            brokerage=brokerage,
            total_value=round(total_value, 2),
            total_cost_basis=round(total_cost, 2),
            total_gain_loss=round(total_gl, 2),
            total_gain_loss_percent=round(total_gl_pct, 2),
            holdings_count=len(filtered),
            holdings=[h.to_dict() for h in sorted(filtered, key=lambda x: x.market_value, reverse=True)],
            top_winners=winners,
            top_losers=losers,
            by_asset_type=asset_map,
            by_account=account_map,
        )

    # ── Private aggregation helpers ──────────────────────────────────

    @staticmethod
    def _aggregate_by_brokerage(
        holdings: list[Holding], total_value: float
    ) -> dict[str, BrokerageBreakdown]:
        buckets: dict[str, dict] = {}
        for h in holdings:
            b = h.brokerage
            if b not in buckets:
                buckets[b] = {"market_value": 0, "cost_basis": 0, "gain_loss": 0, "count": 0}
            buckets[b]["market_value"] += h.market_value
            buckets[b]["cost_basis"] += h.cost_basis_total
            buckets[b]["gain_loss"] += h.gain_loss_dollar
            buckets[b]["count"] += 1

        result = {}
        for b, data in buckets.items():
            cb = data["cost_basis"]
            gl = data["gain_loss"]
            result[b] = BrokerageBreakdown(
                market_value=data["market_value"],
                cost_basis=cb,
                gain_loss=gl,
                gain_loss_percent=round((gl / cb * 100) if cb != 0 else 0, 2),
                allocation_percent=round((data["market_value"] / total_value * 100) if total_value != 0 else 0, 2),
                count=data["count"],
            )
        return result

    @staticmethod
    def _aggregate_by_asset_type(
        holdings: list[Holding], total_value: float
    ) -> dict[str, AssetBreakdown]:
        buckets: dict[str, dict] = {}
        for h in holdings:
            key = h.asset_type.value
            if key not in buckets:
                buckets[key] = {"market_value": 0, "count": 0}
            buckets[key]["market_value"] += h.market_value
            buckets[key]["count"] += 1

        return {
            key: AssetBreakdown(
                market_value=data["market_value"],
                allocation_percent=round((data["market_value"] / total_value * 100) if total_value != 0 else 0, 2),
                count=data["count"],
            )
            for key, data in buckets.items()
        }

    @staticmethod
    def _aggregate_by_symbol(
        holdings: list[Holding], total_value: float
    ) -> dict[str, AggregatedHolding]:
        buckets: dict[str, dict] = {}
        for h in holdings:
            sym = h.symbol
            if sym not in buckets:
                buckets[sym] = {
                    "symbol": sym,
                    "description": h.description,
                    "total_quantity": 0,
                    "total_value": 0,
                    "total_cost": 0,
                    "brokerages": [],
                }
            buckets[sym]["total_quantity"] += h.quantity
            buckets[sym]["total_value"] += h.market_value
            buckets[sym]["total_cost"] += h.cost_basis_total
            if h.brokerage not in buckets[sym]["brokerages"]:
                buckets[sym]["brokerages"].append(h.brokerage)

        result = {}
        for sym, data in buckets.items():
            gl = data["total_value"] - data["total_cost"]
            result[sym] = AggregatedHolding(
                symbol=sym,
                description=data["description"],
                total_quantity=data["total_quantity"],
                total_value=data["total_value"],
                total_cost=data["total_cost"],
                gain_loss=gl,
                gain_loss_percent=round((gl / data["total_cost"] * 100) if data["total_cost"] != 0 else 0, 2),
                allocation_percent=round((data["total_value"] / total_value * 100) if total_value != 0 else 0, 2),
                brokerages=data["brokerages"],
            )
        return result
