"""
Robinhood API integration service using robin_stocks.

Authenticates with Robinhood via robin_stocks, fetches positions
using build_holdings(), and converts them into HoldingCreate schemas
compatible with the existing upload pipeline.
"""

import logging
import robin_stocks.robinhood as rh

from app.schemas.holding import HoldingCreate
from app.utils.helpers import classify_asset, compute_derived_fields

logger = logging.getLogger(__name__)


class RobinhoodService:
    """Fetches live portfolio data from the Robinhood API."""

    BROKERAGE_NAME = "robinhood"

    @staticmethod
    def login(username: str, password: str) -> bool:
        """
        Authenticate with Robinhood.

        According to robin_stocks documentation, the library automatically handles:
        - SMS verification codes (prompts user for input)
        - Email verification codes (prompts user for input)
        - App-based push notifications (automatically polls until approved)

        This is an interactive process and may not work well in a web API context.

        Args:
            username: Robinhood email/username.
            password: Robinhood password.

        Returns:
            True if login succeeded.

        Raises:
            ValueError: If login fails.
        """
        logger.info(f"Attempting Robinhood login for user: {username[:3]}***")

        try:
            # The latest robin_stocks handles MFA/verification workflows automatically
            # It will print prompts to console for SMS/email codes or poll for app approval
            login_result = rh.login(
                username=username,
                password=password,
                store_session=True,  # Store session to avoid re-authentication
            )

            logger.info(f"Login result type: {type(login_result)}")
            logger.info(f"Login result: {login_result}")

            # Check if we got a valid response
            if login_result is None:
                raise ValueError(
                    "Robinhood login failed. Possible reasons:\n"
                    "• Incorrect username or password\n"
                    "• Robinhood blocking API access\n"
                    "• Verification workflow timed out\n"
                    "• robin_stocks library needs an update\n\n"
                    "Alternative: Use CSV export (Account → Statements → Export Holdings)"
                )

            if isinstance(login_result, dict):
                # Check for various success indicators
                if "access_token" in login_result:
                    logger.info("Robinhood login successful!")
                    return True

                # Check for challenge/verification still pending
                if "challenge" in login_result or "verification_workflow" in login_result:
                    logger.error("Verification workflow not completed")
                    raise ValueError(
                        "Verification required but not completed. "
                        "The library may have prompted for input on the console. "
                        "For web-based usage, please use CSV export instead."
                    )

                # Check for error messages
                if "detail" in login_result:
                    error_msg = login_result["detail"]
                    logger.error(f"Robinhood API error: {error_msg}")
                    raise ValueError(f"Robinhood login failed: {error_msg}")

            # If we got here, response format was unexpected
            logger.error(f"Unexpected response format: {login_result}")
            raise ValueError(
                "Unexpected API response. Robinhood may have changed their API. "
                "Please use CSV export method instead."
            )

        except ValueError:
            # Re-raise ValueError as-is
            raise
        except Exception as e:
            logger.error(f"Robinhood login exception: {type(e).__name__}: {str(e)}")
            logger.exception("Full traceback:")

            error_msg = str(e).lower()
            if "challenge" in error_msg or "verification" in error_msg:
                raise ValueError(
                    "Robinhood requires additional verification. "
                    "The automatic verification flow may not work in a web API context. "
                    "Please use CSV export: Robinhood App → Account → Statements → Export Holdings"
                )

            raise ValueError(
                f"Robinhood login failed: {str(e)}\n\n"
                "Note: Robinhood frequently blocks unofficial API access. "
                "Recommended: Use CSV export method instead."
            )

    @staticmethod
    def logout() -> None:
        """Log out of the current Robinhood session."""
        logger.info("Logging out of Robinhood")
        try:
            rh.logout()
        except Exception as e:
            logger.warning(f"Logout error (non-critical): {e}")

    @classmethod
    def fetch_holdings(cls, account_label: str = "") -> list[HoldingCreate]:
        """
        Fetch current holdings from Robinhood via build_holdings().

        Must be called after a successful login().

        Returns:
            List of HoldingCreate schemas ready for database insertion.

        Raises:
            ValueError: If no holdings are returned.
        """
        account = account_label or "Robinhood Account"

        logger.info("Fetching holdings from Robinhood API...")

        try:
            # build_holdings() returns {symbol: {price, quantity, average_buy_price,
            #   equity, percent_change, pe_ratio, type, name, id}}
            raw_holdings: dict = rh.build_holdings()

            logger.info(f"Received {len(raw_holdings) if raw_holdings else 0} holdings from API")
            logger.debug(f"Raw holdings keys: {list(raw_holdings.keys()) if raw_holdings else 'None'}")

            if not raw_holdings:
                raise ValueError(
                    "No holdings found in your Robinhood account. "
                    "This could mean:\n"
                    "• You have no open stock positions\n"
                    "• The API session expired\n"
                    "• Robinhood blocked the request"
                )

            holdings: list[HoldingCreate] = []
            for symbol, data in raw_holdings.items():
                holding = cls._convert_holding(symbol, data, account)
                if holding is not None:
                    holdings.append(holding)
                    logger.debug(f"Converted holding: {symbol}")

            if not holdings:
                raise ValueError("Could not parse any holdings from Robinhood API.")

            logger.info(f"Successfully converted {len(holdings)} holdings")
            return holdings

        except Exception as e:
            logger.error(f"Error fetching holdings: {e}")
            raise ValueError(f"Failed to fetch holdings: {str(e)}")

    @classmethod
    def _convert_holding(
            cls, symbol: str, data: dict, account: str
    ) -> HoldingCreate | None:
        """Convert a single robin_stocks holding dict to a HoldingCreate schema."""
        if not symbol:
            return None

        quantity = cls._safe_float(data.get("quantity"))
        current_price = cls._safe_float(data.get("price"))
        equity = cls._safe_float(data.get("equity"))
        average_buy_price = cls._safe_float(data.get("average_buy_price"))
        percent_change = cls._safe_float(data.get("percent_change"))
        name = data.get("name", "")

        raw = compute_derived_fields(
            quantity=quantity,
            current_price=current_price,
            market_value=equity,
            cost_basis_per_share=average_buy_price,
            cost_basis_total=quantity * average_buy_price if quantity and average_buy_price else 0.0,
            gain_loss_dollar=0.0,  # will be computed by compute_derived_fields
            gain_loss_percent=percent_change,
        )

        return HoldingCreate(
            brokerage=cls.BROKERAGE_NAME,
            account=account,
            symbol=symbol.upper(),
            description=name,
            asset_type=classify_asset(symbol, name).value,
            **raw,
        )

    @staticmethod
    def _safe_float(val, fallback: float = 0.0) -> float:
        """Safely convert a value to float."""
        if val is None:
            return fallback
        try:
            return float(val)
        except (ValueError, TypeError):
            return fallback