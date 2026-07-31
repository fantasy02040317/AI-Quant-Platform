from datetime import datetime, timedelta, timezone
import pandas as pd
import requests


class AlpacaHistoryClient:
    """Alpaca historical daily bar client.

    Returns a dataframe compatible with the old Tiingo daily dataframe:
    timestamp, open, high, low, close, volume.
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

    def daily_prices(self, symbol, years=2):
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=max(365, int(years * 366)))
        url = f"{self.base_url}/v2/stocks/{symbol}/bars"
        params = {
            "timeframe": "1Day",
            "start": start.date().isoformat(),
            "end": end.date().isoformat(),
            "adjustment": "all",
            "feed": self.feed,
            "sort": "asc",
            "limit": 10000,
        }
        r = self.session.get(url, params=params, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"Alpaca history error {r.status_code} for {symbol}: {r.text[:300]}")
        data = r.json()
        bars = data.get("bars") or []
        if not bars:
            raise RuntimeError(f"No Alpaca daily bars for {symbol}: {data}")
        rows = []
        for b in bars:
            rows.append({
                "timestamp": pd.to_datetime(b.get("t"), utc=True),
                "open": float(b.get("o") or 0),
                "high": float(b.get("h") or 0),
                "low": float(b.get("l") or 0),
                "close": float(b.get("c") or 0),
                "volume": float(b.get("v") or 0),
            })
        df = pd.DataFrame(rows).dropna(subset=["timestamp", "close"])
        df = df[df["close"] > 0].sort_values("timestamp").reset_index(drop=True)
        if len(df) < 60:
            raise RuntimeError(f"Not enough Alpaca history for {symbol}: {len(df)} rows")
        return df
