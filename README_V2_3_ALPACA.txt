AI Quant Platform V2.3 Alpaca
==============================

Main upgrade:
- Alpaca Market Data is now the primary latest-price source.
- Finnhub is kept as backup.
- Tiingo remains the historical daily K-line source for indicators.

Quote priority:
1. Alpaca latest trade
2. Alpaca quote midpoint if latest trade fails
3. Finnhub quote
4. Tiingo daily adjusted close

Important settings in .env:
- APCA_API_KEY_ID
- APCA_API_SECRET_KEY
- APCA_DATA_BASE_URL=https://data.alpaca.markets
- ALPACA_DATA_FEED=iex
- USE_ALPACA_FOR_LATEST_PRICE=true
- USE_FINNHUB_FOR_LATEST_PRICE=true

Run:
    python run_paper.py

Notes:
- If your Alpaca plan supports SIP data, change ALPACA_DATA_FEED=sip.
- Free IEX feed may still differ from broker app prices for some stocks, but it should be much better than stale Finnhub-only quotes.
- Existing paper_state.json is preserved.
