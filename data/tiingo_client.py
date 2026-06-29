import time
import requests
import pandas as pd
from datetime import date, timedelta

class TiingoClient:
    def __init__(self, token):
        if not token:
            raise ValueError("Missing TIINGO_API_TOKEN. Create .env from .env.example.")
        self.token = token
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Token {self.token}"
        })

    def daily_prices(self, symbol, years=2, retries=3):
        end = date.today()
        start = end - timedelta(days=365 * years)
        url = f"https://api.tiingo.com/tiingo/daily/{symbol}/prices"
        params = {
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "resampleFreq": "daily",
        }

        last_error = None
        for attempt in range(1, retries + 1):
            try:
                r = self.session.get(url, params=params, timeout=45)
                if r.status_code == 429:
                    raise RuntimeError("Tiingo rate limit reached. Wait and retry.")
                if r.status_code != 200:
                    raise RuntimeError(f"Tiingo error {r.status_code}: {r.text[:300]}")

                data = r.json()
                if not data:
                    raise RuntimeError(f"No data returned for {symbol}")

                raw = pd.DataFrame(data)
                if all(c in raw.columns for c in ["date", "adjOpen", "adjHigh", "adjLow", "adjClose", "adjVolume"]):
                    df = pd.DataFrame({
                        "timestamp": pd.to_datetime(raw["date"], utc=True),
                        "open": pd.to_numeric(raw["adjOpen"], errors="coerce"),
                        "high": pd.to_numeric(raw["adjHigh"], errors="coerce"),
                        "low": pd.to_numeric(raw["adjLow"], errors="coerce"),
                        "close": pd.to_numeric(raw["adjClose"], errors="coerce"),
                        "volume": pd.to_numeric(raw["adjVolume"], errors="coerce"),
                    })
                else:
                    df = pd.DataFrame({
                        "timestamp": pd.to_datetime(raw["date"], utc=True),
                        "open": pd.to_numeric(raw["open"], errors="coerce"),
                        "high": pd.to_numeric(raw["high"], errors="coerce"),
                        "low": pd.to_numeric(raw["low"], errors="coerce"),
                        "close": pd.to_numeric(raw["close"], errors="coerce"),
                        "volume": pd.to_numeric(raw["volume"], errors="coerce"),
                    })

                df = df.dropna().sort_values("timestamp").reset_index(drop=True)
                if len(df) < 60:
                    raise RuntimeError(f"Not enough data for {symbol}")
                return df

            except Exception as e:
                last_error = e
                if attempt < retries:
                    time.sleep(3 * attempt)
                else:
                    raise last_error
