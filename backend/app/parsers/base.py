"""
Abstract base parser using the Template Method pattern.

Each brokerage parser inherits from BaseCSVParser and implements:
  - BROKERAGE_NAME: class-level identifier
  - HEADER_MARKERS: strings to locate the header row
  - _extract_row(): maps a CSV DictReader row to a HoldingCreate

The base class handles:
  - Header detection and junk-line stripping
  - CSV reading
  - Calling _extract_row() for each data row
  - Skipping invalid rows gracefully
"""

import csv
import io
from abc import ABC, abstractmethod

from app.schemas.holding import HoldingCreate


class BaseCSVParser(ABC):
    """Abstract base for brokerage-specific CSV parsers."""

    BROKERAGE_NAME: str = ""
    HEADER_MARKERS: list[str] = ["Symbol"]

    def __init__(self, account_label: str = ""):
        self._default_account = account_label or f"{self.BROKERAGE_NAME.title()} Account"

    # ── Template method ──────────────────────────────────────────────
    def parse(self, content: str) -> list[HoldingCreate]:
        """
        Public entry point. Parses raw CSV text and returns
        a list of validated HoldingCreate schemas.
        """
        lines = content.strip().splitlines()
        header_idx = self._find_header(lines)
        csv_text = "\n".join(lines[header_idx:])
        reader = csv.DictReader(io.StringIO(csv_text))

        holdings: list[HoldingCreate] = []
        for row in reader:
            try:
                holding = self._extract_row(row)
                if holding is not None:
                    holdings.append(holding)
            except Exception:
                # Skip malformed rows; log in production
                continue

        return holdings

    # ── Override in subclasses ────────────────────────────────────────
    @abstractmethod
    def _extract_row(self, row: dict) -> HoldingCreate | None:
        """
        Map a single CSV row dict to a HoldingCreate.
        Return None to skip the row.
        """
        ...

    # ── Shared helpers ───────────────────────────────────────────────
    def _find_header(self, lines: list[str]) -> int:
        """Locate the header row by scanning for marker strings."""
        for i, line in enumerate(lines):
            if all(marker.lower() in line.lower() for marker in self.HEADER_MARKERS):
                return i
        # Fallback: assume first line is the header
        return 0

    @staticmethod
    def _get(row: dict, *keys: str, default: str = "") -> str:
        """Try multiple column name variants, return first match."""
        for key in keys:
            val = row.get(key)
            if val is not None and str(val).strip():
                return str(val).strip()
        return default
