from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class QuoteResult:
    symbol: str
    price: float
    source: str
    timestamp: str = ""
    reference_close: float = 0.0
    divergence_pct: float = 0.0
    warning: str = ""

    @property
    def tiingo_close(self):
        # Backward-compatible field used by older reports/state readers.
        return self.reference_close


def _format_timestamp(ts):
    if not ts:
        return ""
    if isinstance(ts, (int, float)) or (isinstance(ts, str) and ts.isdigit()):
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        except Exception:
            return str(ts)
    return str(ts)


class QuoteManager:
    """Central latest-price selector for V2.4.

    Priority:
      1. Alpaca Market Data latest trade / quote midpoint.
      2. Finnhub quote current price.
      3. Historical-data latest close fallback.

    Tiingo is completely removed from the latest-price fallback chain.
    """

    def __init__(self, alpaca=None, finnhub=None, use_alpaca=True, use_finnhub=True, divergence_warning_pct=0.05):
        self.alpaca = alpaca
        self.finnhub = finnhub
        self.use_alpaca = use_alpaca
        self.use_finnhub = use_finnhub
        self.divergence_warning_pct = divergence_warning_pct

    def _result_from_live_quote(self, symbol, q, reference_close, fallback_note=""):
        price = float(q["current"])
        divergence = abs(price / reference_close - 1) if reference_close > 0 else 0.0
        warning_parts = []
        if fallback_note:
            warning_parts.append(fallback_note)
        if q.get("warning"):
            warning_parts.append(str(q.get("warning")))
        if divergence >= self.divergence_warning_pct:
            warning_parts.append(
                f"Quote divergence: {q.get('source', 'live quote')} ${price:.2f} vs "
                f"history close ${reference_close:.2f}, diff={divergence * 100:.2f}%"
            )
        return QuoteResult(
            symbol=symbol,
            price=price,
            source=q.get("source", "Live quote"),
            timestamp=_format_timestamp(q.get("timestamp")),
            reference_close=reference_close,
            divergence_pct=divergence * 100,
            warning=" | ".join(warning_parts),
        )

    def get_latest_price(self, symbol, reference_close):
        reference_close = float(reference_close)
        alpaca_error = None
        finnhub_error = None

        if self.use_alpaca and self.alpaca is not None:
            try:
                q = self.alpaca.quote(symbol)
                return self._result_from_live_quote(symbol, q, reference_close)
            except Exception as e:
                alpaca_error = e

        if self.use_finnhub and self.finnhub is not None:
            try:
                q = self.finnhub.quote(symbol)
                q["source"] = q.get("source") or "Finnhub quote"
                fallback_note = f"Alpaca failed; used Finnhub. Error: {alpaca_error}" if alpaca_error else ""
                return self._result_from_live_quote(symbol, q, reference_close, fallback_note=fallback_note)
            except Exception as e:
                finnhub_error = e

        notes = []
        if alpaca_error:
            notes.append(f"Alpaca failed: {alpaca_error}")
        if finnhub_error:
            notes.append(f"Finnhub failed: {finnhub_error}")
        notes.append("using historical close fallback")
        return QuoteResult(
            symbol=symbol,
            price=reference_close,
            source="historical close fallback",
            reference_close=reference_close,
            warning="; ".join(notes),
        )
