import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Dict, Optional


@dataclass(frozen=True)
class EarningsStatus:
    symbol: str
    earnings_date: Optional[date]
    days_until: Optional[int]
    source: str


class EarningsCalendar:
    """Small, dependency-free earnings calendar for test operation.

    Dates are loaded from JSON so the strategy never guesses an earnings date.
    Format: {"NVDA": "2026-08-19", "NOK": "2026-07-23"}
    """

    def __init__(self, path: str = "config/earnings_calendar.json"):
        self.path = Path(path)
        self._dates: Dict[str, date] = {}
        self.reload()

    def reload(self) -> None:
        self._dates = {}
        if not self.path.exists():
            return
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            for symbol, raw_date in payload.items():
                if not raw_date:
                    continue
                self._dates[str(symbol).upper()] = datetime.strptime(
                    str(raw_date), "%Y-%m-%d"
                ).date()
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            print(f"EARNINGS CALENDAR WARNING: {exc}")

    def status(self, symbol: str, today: Optional[date] = None) -> EarningsStatus:
        symbol = symbol.upper()
        today = today or date.today()
        earnings_date = self._dates.get(symbol)
        if earnings_date is None:
            return EarningsStatus(symbol, None, None, "calendar_missing")
        return EarningsStatus(
            symbol=symbol,
            earnings_date=earnings_date,
            days_until=(earnings_date - today).days,
            source=str(self.path),
        )
