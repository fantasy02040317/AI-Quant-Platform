AI Quant Platform V2.2 Stable Update
====================================

Main upgrades:
1. Quote visibility
   - New data/quote_manager.py centralizes latest quote selection.
   - Report now prints quote source, quote timestamp, Tiingo daily close divergence, and warnings.
   - This helps identify delayed pre-market/after-hours quotes from Finnhub.

2. Cash guard
   - New risk_manager.py prevents new buys if they would break MIN_CASH_RESERVE_PCT.
   - Default reserve is 20% cash.
   - Current positions are not automatically sold to restore cash; new buys are blocked until cash recovers or you sell/trim.

3. Peak-equity drawdown
   - broker/paper_broker.py now stores peak_equity in paper_state.json.
   - run_paper.py uses peak equity instead of the original STARTING_CASH baseline.

4. Enhanced daily report
   - reports/daily_report.py shows equity, cash %, invested %, peak equity, drawdown, quote source and quote time.

Notes:
- Finnhub free quote may not match broker-app pre-market/after-hours prices.
- V2.2 does not scrape Google prices. It records quote source/time so delayed quotes are visible.
- V2.3 can add an additional paid realtime source such as Polygon or Alpaca Market Data.

How to run:
1. Unzip this project.
2. Keep your .env file in the project root.
3. Run: python run_paper.py

Optional .env controls:
MIN_CASH_RESERVE_PCT=0.20
PRINT_QUOTE_DETAILS=true
