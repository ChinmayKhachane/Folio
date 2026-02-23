"""
Parser factory.

Maintains a registry of brokerage name → parser class mappings.
New brokerages are added by creating a parser class and registering it here.
"""

from app.parsers.base import BaseCSVParser
from app.parsers.fidelity import FidelityParser
from app.parsers.wellstrade import WellsTradeParser
from app.parsers.robinhood import RobinhoodParser


class ParserFactory:
    """
    Factory for creating brokerage-specific CSV parsers.
    
    Usage:
        parser = ParserFactory.create("fidelity", account_label="My Roth IRA")
        holdings = parser.parse(csv_content)
    """

    _registry: dict[str, type[BaseCSVParser]] = {
        "fidelity": FidelityParser,
        "wellstrade": WellsTradeParser,
        "robinhood": RobinhoodParser,
    }

    @classmethod
    def create(cls, brokerage: str, account_label: str = "") -> BaseCSVParser:
        """Instantiate a parser for the given brokerage."""
        brokerage = brokerage.lower().strip()
        parser_class = cls._registry.get(brokerage)
        if parser_class is None:
            raise ValueError(
                f"Unsupported brokerage: '{brokerage}'. "
                f"Supported: {list(cls._registry.keys())}"
            )
        return parser_class(account_label=account_label)

    @classmethod
    def supported_brokerages(cls) -> list[str]:
        """Return list of supported brokerage identifiers."""
        return list(cls._registry.keys())

    @classmethod
    def register(cls, name: str, parser_class: type[BaseCSVParser]) -> None:
        """Register a new parser at runtime (for plugins / extensions)."""
        cls._registry[name.lower().strip()] = parser_class
