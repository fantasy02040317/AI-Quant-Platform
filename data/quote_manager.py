from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class QuoteResult:
    symbol: str
    price: float
    source: str
    timestamp: str = ""
    tiingo_close: float = 0.0
    divergence_pct: float = 0.0
    warning: str = ""


def _format_timestamp(ts):
    if not ts:
        return ""
    # Alpaca returns ISO-8601 nanosecond timestamps. Finnhub returns Unix seconds.
    if isinstance(ts, (int, float)) or (isinstance(ts, str) and ts.isdigit()):
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        except Exception:
            return str(ts)
    return str(ts)


class QuoteManager:
    """Central quote selector for V2.3.

    Priority:
    1) Alpaca Market Data latest trade / quote midpoint.
    2) Finnhub quote current price.
    3) Tiingo daily adjusted close fallback.

    Tiingo remains the historical daily K-line source for indicators.
    """

    def __init__(self, alpaca=None, finnhub=None, use_alpaca=True, use_finnhub=True, divergence_warning_pct=0.05):
        self.alpaca = alpaca
        self.finnhub = finnhub
        self.use_alpaca = use_alpaca
        self.use_finnhub = use_finnhub
        self.divergence_warning_pct = divergence_warning_pct

    def _result_from_live_quote(self, symbol, q, tiingo_close, fallback_note=""):
        price = float(q["current"])
        divergence = abs(price / tiingo_close - 1) if tiingo_close > 0 else 0.0
        warning_parts = []
        if fallback_note:
            warning_parts.append(fallback_note)
        if q.get("warning"):
            warning_parts.append(str(q.get("warning")))
        if divergence >= self.divergence_warning_pct:
            warning_parts.append(
                f"Quote divergence: {q.get('source', 'live quote')} ${price:.2f} vs "
                f"Tiingo daily close ${tiingo_close:.2f}, diff={divergence * 100:.2f}%"
            )
        return QuoteResult(
            symbol=symbol,
            price=price,
            source=q.get("source", "Live quote"),
            timestamp=_format_timestamp(q.get("timestamp")),
            tiingo_close=tiingo_close,
            divergence_pct=divergence * 100,
            warning=" | ".join(warning_parts),
        )

    def get_latest_price(self, symbol, tiingo_close):
        tiingo_close = float(tiingo_close)
        alpaca_error = None

        if self.use_alpaca and self.alpaca is not None:
            try:
                q = self.alpaca.quote(symbol)
                return self._result_from_live_quote(symbol, q, tiingo_close)
            except Exception as e:
                alpaca_error = e

        if self.use_finnhub and self.finnhub is not None:
            try:
                q = self.finnhub.quote(symbol)
                q["source"] = q.get("source") or "Finnhub quote"
                fallback_note = f"Alpaca failed; used Finnhub. Error: {alpaca_error}" if alpaca_error else ""
                return self._result_from_live_quote(symbol, q, tiingo_close, fallback_note=fallback_note)
            except Exception as e:
                note = f"Alpaca failed: {alpaca_error}; Finnhub failed: {e}" if alpaca_error else f"Finnhub failed: {e}"
                return QuoteResult(
                    symbol=symbol,
                    price=tiingo_close,
                    source="Tiingo daily close",
                    tiingo_close=tiingo_close,
                    warning=f"{note}; using Tiingo daily close",
                )

        warning = "Live quotes disabled; using Tiingo daily close"
        if alpaca_error:
            warning = f"Alpaca failed: {alpaca_error}; using Tiingo daily close"
        return QuoteResult(
            symbol=symbol,
            price=tiingo_close,
            source="Tiingo daily close",
            tiingo_close=tiingo_close,
            warning=warning,
        )
