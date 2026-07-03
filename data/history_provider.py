from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


@dataclass
class HistoryResult:
    symbol: str
    df: pd.DataFrame
    source: str
    warning: str = ""


class HistoryProvider:
    """Historical daily K-line provider with cache and automatic failover.

    Priority:
      1. Fresh local cache, if available.
      2. Alpaca historical daily bars.
      3. Finnhub daily candles.
      4. Stale local cache, if available.

    This replaces Tiingo as the historical indicator data source.
    """

    def __init__(
        self,
        alpaca_history=None,
        finnhub=None,
        cache_dir="database/history_cache",
        years=2,
        max_cache_age_hours=18,
        use_alpaca=True,
        use_finnhub=True,
    ):
        self.alpaca_history = alpaca_history
        self.finnhub = finnhub
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.years = years
        self.max_cache_age_hours = max_cache_age_hours
        self.use_alpaca = use_alpaca
        self.use_finnhub = use_finnhub

    def _cache_path(self, symbol):
        return self.cache_dir / f"{symbol.upper()}_daily.csv"

    def _read_cache(self, symbol):
        path = self._cache_path(symbol)
        if not path.exists():
            return None
        df = pd.read_csv(path)
        if "timestamp" not in df.columns or "close" not in df.columns:
            return None
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        df = df.dropna(subset=["timestamp", "close"]).sort_values("timestamp").reset_index(drop=True)
        return df if len(df) >= 60 else None

    def _cache_is_fresh(self, symbol):
        path = self._cache_path(symbol)
        if not path.exists():
            return False
        age_hours = (datetime.now(timezone.utc).timestamp() - path.stat().st_mtime) / 3600
        return age_hours <= self.max_cache_age_hours

    def _write_cache(self, symbol, df):
        path = self._cache_path(symbol)
        out = df.copy()
        out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        out.to_csv(path, index=False)

    def daily_prices(self, symbol, force_refresh=False):
        errors = []
        cached = self._read_cache(symbol)
        if cached is not None and self._cache_is_fresh(symbol) and not force_refresh:
            return HistoryResult(symbol=symbol, df=cached, source="history cache")

        if self.use_alpaca and self.alpaca_history is not None:
            try:
                df = self.alpaca_history.daily_prices(symbol, years=self.years)
                self._write_cache(symbol, df)
                note = ""
                if cached is not None:
                    note = "cache refreshed"
                return HistoryResult(symbol=symbol, df=df, source="Alpaca historical daily", warning=note)
            except Exception as e:
                errors.append(f"Alpaca history failed: {e}")

        if self.use_finnhub and self.finnhub is not None:
            try:
                df = self.finnhub.daily_prices(symbol, years=self.years)
                self._write_cache(symbol, df)
                return HistoryResult(symbol=symbol, df=df, source="Finnhub historical daily")
            except Exception as e:
                errors.append(f"Finnhub history failed: {e}")

        if cached is not None:
            return HistoryResult(
                symbol=symbol,
                df=cached,
                source="stale history cache",
                warning="; ".join(errors) + "; using stale cache",
            )

        raise RuntimeError("; ".join(errors) if errors else f"No historical data available for {symbol}")
