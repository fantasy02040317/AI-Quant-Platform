# Changelog V2.4

## Added

- Alpaca historical daily bar client.
- Finnhub historical daily candle fallback.
- HistoryProvider with cache and failover.
- V2.4 startup messages and Tiingo-disabled confirmation.
- `.gitignore` to prevent API keys, pycache, database state, and logs from being committed.

## Changed

- `run_paper.py` now uses `HistoryProvider` instead of `TiingoClient`.
- `QuoteManager` now uses Alpaca/Finnhub/history close only.
- Runtime warnings renamed from Tiingo stale data to historical stale data.

## Removed

- Tiingo API from the trading data path.
- `TIINGO_API_TOKEN` from `.env.example` and settings.
