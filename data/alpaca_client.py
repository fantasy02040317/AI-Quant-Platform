import requests
from datetime import datetime, timezone


class AlpacaMarketDataClient:
    """Alpaca Market Data client for latest US stock prices.

    Uses the latest trade first. If latest trade is unavailable, falls back to
    latest quote mid-price. Works with the free IEX feed when ALPACA_DATA_FEED=iex.
    """

    def __init__(self, api_key, secret_key, base_url="https://data.alpaca.markets", feed="iex"):
        if not api_key:
            raise ValueError("Missing APCA_API_KEY_ID / ALPACA_API_KEY_ID. Add it to .env.")
        if not secret_key:
            raise ValueError("Missing APCA_API_SECRET_KEY / ALPACA_API_SECRET_KEY. Add it to .env.")
        self.api_key = api_key
        self.secret_key = secret_key
        self.base_url = base_url.rstrip("/")
        self.feed = feed or "iex"
        self.session = requests.Session()
        self.session.headers.update({
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.secret_key,
            "Accept": "application/json",
        })

    def _get(self, path, params=None):
        url = f"{self.base_url}{path}"
        params = dict(params or {})
        if self.feed:
            params.setdefault("feed", self.feed)
        r = self.session.get(url, params=params, timeout=20)
        if r.status_code != 200:
            raise RuntimeError(f"Alpaca error {r.status_code}: {r.text[:300]}")
        return r.json()

    def latest_trade(self, symbol):
        data = self._get(f"/v2/stocks/{symbol}/trades/latest")
        trade = data.get("trade") or {}
        price = trade.get("p")
        if price is None or float(price) <= 0:
            raise RuntimeError(f"Invalid Alpaca latest trade for {symbol}: {data}")
        return {
            "current": float(price),
            "timestamp": trade.get("t") or data.get("timestamp") or "",
            "source": f"Alpaca latest trade ({self.feed})",
            "raw": data,
        }

    def latest_quote_mid(self, symbol):
        data = self._get(f"/v2/stocks/{symbol}/quotes/latest")
        quote = data.get("quote") or {}
        bid = float(quote.get("bp") or 0)
        ask = float(quote.get("ap") or 0)
        if bid > 0 and ask > 0:
            price = (bid + ask) / 2
        else:
            price = bid or ask
        if not price or price <= 0:
            raise RuntimeError(f"Invalid Alpaca latest quote for {symbol}: {data}")
        return {
            "current": float(price),
            "bid": bid,
            "ask": ask,
            "timestamp": quote.get("t") or data.get("timestamp") or "",
            "source": f"Alpaca quote mid ({self.feed})",
            "raw": data,
        }

    def quote(self, symbol):
        """Return a Finnhub-compatible dict with current/timestamp/source."""
        try:
            t = self.latest_trade(symbol)
            return {
                "current": t["current"],
                "timestamp": t.get("timestamp", ""),
                "source": t.get("source", "Alpaca latest trade"),
                "high": 0.0,
                "low": 0.0,
                "open": 0.0,
                "previous_close": 0.0,
            }
        except Exception as trade_error:
            q = self.latest_quote_mid(symbol)
            return {
                "current": q["current"],
                "timestamp": q.get("timestamp", ""),
                "source": q.get("source", "Alpaca quote mid"),
                "high": 0.0,
                "low": 0.0,
                "open": 0.0,
                "previous_close": 0.0,
                "warning": f"Latest trade failed; used quote mid. Error: {trade_error}",
            }
