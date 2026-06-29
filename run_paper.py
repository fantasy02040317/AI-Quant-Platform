from datetime import datetime
import time
from config.settings import (
    TIINGO_API_TOKEN, FINNHUB_API_KEY, STARTING_CASH, DB_PATH, STATE_PATH, UNIVERSE,
    CORE_HOLDINGS, MA_FAST, MA_SLOW, RSI_PERIOD, MAX_POSITION_PCT,
    STOP_LOSS_PCT, TAKE_PROFIT_PCT, BUY_MIN_SCORE, ACCUMULATE_MIN_SCORE,
    PULLBACK_FROM_HIGH_MIN, PULLBACK_FROM_HIGH_MAX, MAX_DATA_STALENESS_DAYS,
    QUOTE_DIVERGENCE_WARNING_PCT, USE_FINNHUB_FOR_LATEST_PRICE,
    MIN_CASH_RESERVE_PCT, PRINT_QUOTE_DETAILS, APCA_API_KEY_ID, APCA_API_SECRET_KEY,
    APCA_DATA_BASE_URL, ALPACA_DATA_FEED, USE_ALPACA_FOR_LATEST_PRICE
)
from database.db import init_db, get_conn
from data.tiingo_client import TiingoClient
from data.finnhub_client import FinnhubClient
from data.alpaca_client import AlpacaMarketDataClient
from data.quote_manager import QuoteManager
from factors.indicators import add_indicators
from strategy.v2_strategy import V2ProStrategy
from broker.paper_broker import PaperBroker
from reports.daily_report import print_report
from tools.data_freshness import data_age_days, is_data_fresh
from risk_manager import RiskManager


VERSION = "AI Quant Platform V2.3 Alpaca - Alpaca Market Data + Finnhub Backup + Cash Guard"


def log_signal(symbol, action, price, reason):
    conn = get_conn(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO signals(timestamp,symbol,action,price,reason) VALUES(?,?,?,?,?)",
        (datetime.now().isoformat(), symbol, action, price, reason)
    )
    conn.commit()
    conn.close()


def log_ranking(symbol, score, price, action, reason):
    conn = get_conn(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO rankings(timestamp,symbol,score,price,action,reason) VALUES(?,?,?,?,?,?)",
        (datetime.now().isoformat(), symbol, score, price, action, reason)
    )
    conn.commit()
    conn.close()


def quote_to_meta(q):
    return {
        "source": q.source,
        "timestamp": q.timestamp,
        "tiingo_close": q.tiingo_close,
        "divergence_pct": q.divergence_pct,
        "warning": q.warning,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }


def main():
    print("=" * 110)
    print(VERSION)
    print("=" * 110)

    init_db(DB_PATH)
    tiingo = TiingoClient(TIINGO_API_TOKEN)
    finnhub = FinnhubClient(FINNHUB_API_KEY)
    alpaca = None
    if USE_ALPACA_FOR_LATEST_PRICE:
        try:
            alpaca = AlpacaMarketDataClient(
                APCA_API_KEY_ID,
                APCA_API_SECRET_KEY,
                base_url=APCA_DATA_BASE_URL,
                feed=ALPACA_DATA_FEED,
            )
            print(f"Alpaca Market Data enabled: feed={ALPACA_DATA_FEED}")
        except Exception as e:
            print(f"ALPACA INIT WARNING: {e}. Falling back to Finnhub/Tiingo.")

    quote_manager = QuoteManager(
        alpaca=alpaca,
        finnhub=finnhub,
        use_alpaca=USE_ALPACA_FOR_LATEST_PRICE,
        use_finnhub=USE_FINNHUB_FOR_LATEST_PRICE,
        divergence_warning_pct=QUOTE_DIVERGENCE_WARNING_PCT,
    )
    broker = PaperBroker(DB_PATH, state_path=STATE_PATH, starting_cash=STARTING_CASH)
    risk = RiskManager(min_cash_reserve_pct=MIN_CASH_RESERVE_PCT, max_position_pct=MAX_POSITION_PCT)

    strategy = V2ProStrategy(
        core_holdings=CORE_HOLDINGS,
        stop_loss_pct=STOP_LOSS_PCT,
        take_profit_pct=TAKE_PROFIT_PCT,
        buy_min_score=BUY_MIN_SCORE,
        accumulate_min_score=ACCUMULATE_MIN_SCORE,
        pullback_min=PULLBACK_FROM_HIGH_MIN,
        pullback_max=PULLBACK_FROM_HIGH_MAX
    )

    prices = {}
    quote_meta = {}
    signals = []
    rankings = []
    stale_symbols = []

    # First refresh current holdings so the opening equity/drawdown is based on the newest available quote.
    # This does not place trades; it only updates pricing for positions that already exist.
    print("Refreshing current holdings before signal evaluation...")

    for symbol in UNIVERSE:
        try:
            df = tiingo.daily_prices(symbol)
            latest_ts = df["timestamp"].max()
            age = data_age_days(latest_ts)

            df = add_indicators(df, MA_FAST, MA_SLOW, RSI_PERIOD)
            tiingo_close = float(df.iloc[-1]["close"])

            q = quote_manager.get_latest_price(symbol, tiingo_close)
            latest_price = float(q.price)
            prices[symbol] = latest_price
            quote_meta[symbol] = quote_to_meta(q)

            if PRINT_QUOTE_DETAILS:
                print(
                    f"QUOTE {symbol:<6} price=${latest_price:>10.2f} source={q.source:<18} "
                    f"quote_time={q.timestamp or 'n/a'} tiingo_close=${tiingo_close:.2f} diff={q.divergence_pct:.2f}%"
                )
            if q.warning:
                print(f"PRICE WARNING {symbol}: {q.warning}")

            current_equity = broker.equity(prices)
            broker.update_peak_equity(current_equity)
            account_drawdown = broker.account_drawdown(current_equity)

            if not is_data_fresh(latest_ts, MAX_DATA_STALENESS_DAYS):
                stale_symbols.append((symbol, str(latest_ts), age))
                if not broker.has_position(symbol):
                    print(f"STALE {symbol}: latest daily={latest_ts} age={age} days. New BUY skipped.")
                    continue

            # Earnings API not connected yet. Keep None for now. V2.4 will connect earnings calendar.
            earnings_days = None

            signal = strategy.evaluate(
                symbol,
                df,
                latest_price=latest_price,
                has_position=broker.has_position(symbol),
                entry_price=broker.entry_price(symbol),
                earnings_days=earnings_days,
                account_drawdown=account_drawdown
            )

            if (
                not is_data_fresh(latest_ts, MAX_DATA_STALENESS_DAYS)
                and signal.action in ["BUY", "ACCUMULATE", "CORE_ACCUMULATE"]
            ):
                signal.action = "HOLD"
                signal.reason = "New buy blocked because Tiingo historical data is stale"

            signals.append(signal)
            rankings.append({
                "symbol": symbol,
                "score": signal.score,
                "price": signal.price,
                "action": signal.action,
                "reason": signal.reason
            })

            log_signal(signal.symbol, signal.action, signal.price, signal.reason)
            log_ranking(signal.symbol, signal.score, signal.price, signal.action, signal.reason)

        except Exception as e:
            print(f"ERROR {symbol}: {e}")

        time.sleep(0.7)

    broker.update_prices(prices, quote_meta=quote_meta)
    equity = broker.equity(prices)
    broker.update_peak_equity(equity)
    rankings = sorted(rankings, key=lambda x: x["score"], reverse=True)

    reserve_warning = risk.cash_reserve_warning(broker, equity)
    if reserve_warning:
        print("-" * 110)
        print(f"RISK WARNING: {reserve_warning}")

    if stale_symbols:
        print("-" * 110)
        print("WARNING: Stale Tiingo daily data detected:")
        for s, ts, age in stale_symbols[:20]:
            print(f"  {s:<6} latest_daily={ts} age={age} days")

    print("-" * 110)
    print("Signals:")
    for s in sorted(signals, key=lambda x: x.score, reverse=True):
        position_mult = getattr(s, "position_mult", 1.0)
        print(
            f"{s.symbol:<6} {s.action:<16} "
            f"score={s.score:<3} mult={position_mult:<4} "
            f"${s.price:>10.2f} | {s.reason}"
        )

        if s.action in ["BUY", "ACCUMULATE"]:
            requested_budget = equity * MAX_POSITION_PCT * position_mult
            budget = risk.available_buying_budget(broker, equity, requested_budget)
            if budget <= 0:
                print(f"  BUY BLOCKED: cash reserve target {MIN_CASH_RESERVE_PCT * 100:.0f}% would be violated")
                continue
            qty = broker.buy(s.symbol, s.price, budget, s.reason)
            if qty:
                print(f"  EXECUTED BUY: {qty} shares | budget=${budget:,.2f}")

        elif s.action == "CORE_ACCUMULATE":
            requested_budget = equity * (MAX_POSITION_PCT / 2) * position_mult
            budget = risk.available_buying_budget(broker, equity, requested_budget)
            if budget <= 0:
                print(f"  CORE BUY BLOCKED: cash reserve target {MIN_CASH_RESERVE_PCT * 100:.0f}% would be violated")
                continue
            qty = broker.buy(s.symbol, s.price, budget, s.reason)
            if qty:
                print(f"  EXECUTED CORE BUY: {qty} shares | budget=${budget:,.2f}")

        elif s.action == "SELL":
            qty = broker.sell(s.symbol, s.price, 1.0, s.reason)
            if qty:
                print(f"  EXECUTED SELL: {qty} shares")

        elif s.action == "TAKE_PROFIT":
            qty = broker.sell(s.symbol, s.price, 0.33, s.reason)
            if qty:
                print(f"  EXECUTED TAKE PROFIT: {qty} shares")

        elif s.action == "CORE_REVIEW":
            print("  CORE REVIEW REQUIRED: do not auto-sell core holding")

    # Recalculate after any trades.
    broker.update_prices(prices, quote_meta=quote_meta)
    final_equity = broker.equity(prices)
    broker.update_peak_equity(final_equity)
    broker.log_equity(final_equity)
    print_report(DB_PATH, broker, prices, rankings=rankings, quote_meta=quote_meta)
    print("-" * 110)
    print("V2.3 Alpaca finished. Existing database/paper_state.json is preserved and updated with quote_meta/peak_equity.")


if __name__ == "__main__":
    main()
