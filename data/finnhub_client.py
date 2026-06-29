import requests

class FinnhubClient:
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("Missing FINNHUB_API_KEY. Add it to .env.")
        self.api_key = api_key
        self.base_url = "https://finnhub.io/api/v1"

    def quote(self, symbol):
        url = f"{self.base_url}/quote"
        params = {"symbol": symbol, "token": self.api_key}
        r = requests.get(url, params=params, timeout=20)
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
            "timestamp": data.get("t")
        }
