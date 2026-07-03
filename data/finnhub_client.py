from datetime import datetime, timedelta, timezone
import pandas as pd
import requests


class FinnhubClient:
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("Missing FINNHUB_API_KEY. Add it to .env.")
        self.api_key = api_key
        self.base_url = "https://finnhub.io/api/v1"
        self.session = requests.Session()

    def quote(self, symbol):
        url = f"{self.base_url}/quote"
        params = {"symbol": symbol, "token": self.api_key}
        r = self.session.get(url, params=params, timeout=20)
        if r.status_code != 200:
            raise RuntimeError(f"Finnhub error {r.status_code}: {r.text[:200]}")
        data = r.json()
        price = data.get("c", 0)
        if not price or price <= 0:
            raise RuntimeError(f"Invalid Finnhub quote for {symbol}: {data}")
        return {
            "current": float(data["c"]),
            "high": float(data.get("h", 0) or 0),
            "low": float(data.get("l", 0) or 0),
            "open": float(data.get("o", 0) or 0),
            "previous_close": float(data.get("pc", 0) or 0),
            "timestamp": data.get("t"),
            "source": "Finnhub quote",
        }

    def daily_prices(self, symbol, years=2):
        to_ts = int(datetime.now(timezone.utc).timestamp())
        from_ts = int((datetime.now(timezone.utc) - timedelta(days=max(365, int(years * 366)))).timestamp())
        url = f"{self.base_url}/stock/candle"
        params = {
            "symbol": symbol,
            "resolution": "D",
            "from": from_ts,
            "to": to_ts,
            "token": self.api_key,
        }
        r = self.session.get(url, params=params, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"Finnhub history error {r.status_code} for {symbol}: {r.text[:300]}")
        data = r.json()
        if data.get("s") != "ok":
            raise RuntimeError(f"Finnhub history unavailable for {symbol}: {data}")
        rows = []
        for i, ts in enumerate(data.get("t", [])):
            rows.append({
                "timestamp": pd.to_datetime(int(ts), unit="s", utc=True),
                "open": float(data["o"][i]),
                "high": float(data["h"][i]),
                "low": float(data["l"][i]),
                "close": float(data["c"][i]),
                "volume": float(data.get("v", [0] * len(data.get("t", [])))[i] or 0),
            })
        df = pd.DataFrame(rows).dropna(subset=["timestamp", "close"])
        df = df[df["close"] > 0].sort_values("timestamp").reset_index(drop=True)
        if len(df) < 60:
            raise RuntimeError(f"Not enough Finnhub history for {symbol}: {len(df)} rows")
        return df
