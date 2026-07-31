from datetime import datetime
import time

from config.settings import (
    FINNHUB_API_KEY, STARTING_CASH, DB_PATH, STATE_PATH, UNIVERSE,
    CORE_HOLDINGS, MA_FAST, MA_SLOW, RSI_PERIOD, MAX_POSITION_PCT,
    STOP_LOSS_PCT, TAKE_PROFIT_PCT, BUY_MIN_SCORE, ACCUMULATE_MIN_SCORE,
    PULLBACK_FROM_HIGH_MIN, PULLBACK_FROM_HIGH_MAX, MAX_DATA_STALENESS_DAYS,
    QUOTE_DIVERGENCE_WARNING_PCT, USE_FINNHUB_FOR_LATEST_PRICE,
    MIN_CASH_RESERVE_PCT, PRINT_QUOTE_DETAILS, APCA_API_KEY_ID, APCA_API_SECRET_KEY,
    APCA_DATA_BASE_URL, ALPACA_DATA_FEED, USE_ALPACA_FOR_LATEST_PRICE,
    USE_ALPACA_FOR_HISTORY, USE_FINNHUB_FOR_HISTORY, HISTORY_CACHE_DIR,
    HISTORY_YEARS, HISTORY_CACHE_MAX_AGE_HOURS, EARNINGS_CALENDAR_PATH,
    EARNINGS_WARNING_DAYS, EARNINGS_BLOCK_DAYS, TRADE_COOLDOWN_DAYS,
    ENABLE_TRADE_COOLDOWN, POST_EARNINGS_OBSERVATION_DAYS, HIGH_SCORE_PROTECTION,
)
from database.db import init_db, get_conn
from data.finnhub_client import FinnhubClient
from data.alpaca_client import AlpacaMarketDataClient
from data.alpaca_history_client import AlpacaHistoryClient
from data.history_provider import HistoryProvider
from data.quote_manager import QuoteManager
from factors.indicators import add_indicators
from strategy.v2_strategy import V2ProStrategy
from strategy.earnings_guard import EarningsCalendar
from broker.paper_broker import PaperBroker
from reports.daily_report import print_report
from tools.data_freshness import data_age_days, is_data_fresh
from risk_manager import RiskManager
from tools.trade_cooldown import cooldown_remaining_days


VERSION = "AI Quant Platform V2.5.1 Test - Graduated Risk + Exit Score + Earnings Watch + Recovery Watch"


def log_signal(symbol, action, price, reason):
    conn = get_conn(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO signals(timestamp,symbol,action,price,reason) VALUES(?,?,?,?,?)",
        (datetime.now().isoformat(), symbol, action, price, reason),
    )
    conn.commit()
    conn.close()


def log_ranking(symbol, score, price, action, reason):
    conn = get_conn(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO rankings(timestamp,symbol,score,price,action,reason) VALUES(?,?,?,?,?,?)",
        (datetime.now().isoformat(), symbol, score, price, action, reason),
    )
    conn.commit()
    conn.close()


def quote_to_meta(q, history_source="", history_warning=""):
    return {
        "source": q.source,
        "timestamp": q.timestamp,
        "history_close": q.reference_close,
        "tiingo_close": q.reference_close,  # backward compatibility with old state/report readers
        "divergence_pct": q.divergence_pct,
        "warning": q.warning,
        "history_source": history_source,
        "history_warning": history_warning,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }


def init_clients():
    finnhub = None
    if FINNHUB_API_KEY:
        try:
            finnhub = FinnhubClient(FINNHUB_API_KEY)
            print("Finnhub enabled: quote/history backup")
        except Exception as e:
            print(f"FINNHUB INIT WARNING: {e}")
    else:
        print("FINNHUB INIT WARNING: FINNHUB_API_KEY is empty; backup disabled")

    alpaca_quote = None
    if USE_ALPACA_FOR_LATEST_PRICE:
        try:
            alpaca_quote = AlpacaMarketDataClient(
                APCA_API_KEY_ID,
                APCA_API_SECRET_KEY,
                base_url=APCA_DATA_BASE_URL,
                feed=ALPACA_DATA_FEED,
            )
            print(f"Alpaca Market Data enabled: latest price feed={ALPACA_DATA_FEED}")
        except Exception as e:
            print(f"ALPACA QUOTE INIT WARNING: {e}. Falling back to Finnhub/history close.")

    alpaca_history = None
    if USE_ALPACA_FOR_HISTORY:
        try:
            alpaca_history = AlpacaHistoryClient(
                APCA_API_KEY_ID,
                APCA_API_SECRET_KEY,
                base_url=APCA_DATA_BASE_URL,
                feed=ALPACA_DATA_FEED,
            )
            print(f"Alpaca Historical enabled: daily bars feed={ALPACA_DATA_FEED}")
        except Exception as e:
            print(f"ALPACA HISTORY INIT WARNING: {e}. Falling back to Finnhub/cache.")

    return alpaca_quote, alpaca_history, finnhub


def main():
    print("=" * 110)
    print(VERSION)
    print("=" * 110)
    print("Tiingo disabled: V2.4 does not import or request Tiingo data.")

    init_db(DB_PATH)
    alpaca_quote, alpaca_history, finnhub = init_clients()

    history_provider = HistoryProvider(
        alpaca_history=alpaca_history,
        finnhub=finnhub,
        cache_dir=HISTORY_CACHE_DIR,
        years=HISTORY_YEARS,
        max_cache_age_hours=HISTORY_CACHE_MAX_AGE_HOURS,
        use_alpaca=USE_ALPACA_FOR_HISTORY,
        use_finnhub=USE_FINNHUB_FOR_HISTORY,
    )

    quote_manager = QuoteManager(
        alpaca=alpaca_quote,
        finnhub=finnhub,
        use_alpaca=USE_ALPACA_FOR_LATEST_PRICE,
        use_finnhub=USE_FINNHUB_FOR_LATEST_PRICE,
        divergence_warning_pct=QUOTE_DIVERGENCE_WARNING_PCT,
    )
    broker = PaperBroker(DB_PATH, state_path=STATE_PATH, starting_cash=STARTING_CASH)
    risk = RiskManager(min_cash_reserve_pct=MIN_CASH_RESERVE_PCT, max_position_pct=MAX_POSITION_PCT)
    earnings_calendar = EarningsCalendar(EARNINGS_CALENDAR_PATH)

    strategy = V2ProStrategy(
        core_holdings=CORE_HOLDINGS,
        stop_loss_pct=STOP_LOSS_PCT,
        take_profit_pct=TAKE_PROFIT_PCT,
        buy_min_score=BUY_MIN_SCORE,
        accumulate_min_score=ACCUMULATE_MIN_SCORE,
        pullback_min=PULLBACK_FROM_HIGH_MIN,
        pullback_max=PULLBACK_FROM_HIGH_MAX,
        earnings_warning_days=EARNINGS_WARNING_DAYS,
        earnings_block_days=EARNINGS_BLOCK_DAYS,
        post_earnings_observation_days=POST_EARNINGS_OBSERVATION_DAYS,
        high_score_protection=HIGH_SCORE_PROTECTION,
    )

    prices = {}
    quote_meta = {}
    signals = []
    rankings = []
    stale_symbols = []
    failed_symbols = []

    print("Refreshing holdings and evaluating signals...")

    for symbol in UNIVERSE:
        try:
            h = history_provider.daily_prices(symbol)
            df = h.df
            latest_ts = df["timestamp"].max()
            age = data_age_days(latest_ts)

            df = add_indicators(df, MA_FAST, MA_SLOW, RSI_PERIOD)
            history_close = float(df.iloc[-1]["close"])

            q = quote_manager.get_latest_price(symbol, history_close)
            latest_price = float(q.price)
            prices[symbol] = latest_price
            quote_meta[symbol] = quote_to_meta(q, history_source=h.source, history_warning=h.warning)

            if PRINT_QUOTE_DETAILS:
                print(
                    f"QUOTE {symbol:<6} price=${latest_price:>10.2f} source={q.source:<24} "
                    f"quote_time={q.timestamp or 'n/a'} history_close=${history_close:.2f} "
                    f"history={h.source} diff={q.divergence_pct:.2f}%"
                )
            if h.warning:
                print(f"HISTORY WARNING {symbol}: {h.warning}")
            if q.warning:
                print(f"PRICE WARNING {symbol}: {q.warning}")

            current_equity = broker.equity(prices)
            broker.update_peak_equity(current_equity)
            account_drawdown = broker.account_drawdown(current_equity)

            if not is_data_fresh(latest_ts, MAX_DATA_STALENESS_DAYS):
                stale_symbols.append((symbol, str(latest_ts), age, h.source))
                if not broker.has_position(symbol):
                    print(f"STALE {symbol}: latest daily={latest_ts} age={age} days. New BUY skipped.")
                    continue

            earnings = earnings_calendar.status(symbol)
            earnings_days = earnings.days_until

            signal = strategy.evaluate(
                symbol,
                df,
                latest_price=latest_price,
                has_position=broker.has_position(symbol),
                entry_price=broker.entry_price(symbol),
                earnings_days=earnings_days,
                account_drawdown=account_drawdown,
            )

            if earnings.earnings_date is not None:
                quote_meta[symbol]["earnings_date"] = earnings.earnings_date.isoformat()
                quote_meta[symbol]["earnings_days"] = earnings.days_until

            if ENABLE_TRADE_COOLDOWN and signal.action in ["BUY", "ACCUMULATE", "CORE_ACCUMULATE"]:
                remaining = cooldown_remaining_days(DB_PATH, symbol, TRADE_COOLDOWN_DAYS)
                if remaining > 0:
                    signal.action = "HOLD"
                    signal.position_mult = 0
                    signal.reason = f"Trade cooldown active: {remaining} day(s) remaining"

            if (
                not is_data_fresh(latest_ts, MAX_DATA_STALENESS_DAYS)
                and signal.action in ["BUY", "ACCUMULATE", "CORE_ACCUMULATE"]
            ):
                signal.action = "HOLD"
                signal.reason = "New buy blocked because historical data is stale"

            signals.append(signal)
            rankings.append({
                "symbol": symbol,
                "score": signal.score,
                "price": signal.price,
                "action": signal.action,
                "reason": signal.reason,
            })

            log_signal(signal.symbol, signal.action, signal.price, signal.reason)
            log_ranking(signal.symbol, signal.score, signal.price, signal.action, signal.reason)

        except Exception as e:
            failed_symbols.append((symbol, str(e)))
            print(f"ERROR {symbol}: {e}")

        time.sleep(0.35)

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
        print("WARNING: Stale historical daily data detected:")
        for s, ts, age, source in stale_symbols[:20]:
            print(f"  {s:<6} latest_daily={ts} age={age} days source={source}")

    if failed_symbols:
        print("-" * 110)
        print("WARNING: Symbols skipped because all data sources failed:")
        for s, err in failed_symbols[:20]:
            print(f"  {s:<6} {err[:180]}")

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

        elif s.action == "REDUCE":
            trim_pct = 0.50 if "trim 50%" in s.reason else 0.33
            qty = broker.sell(s.symbol, s.price, trim_pct, s.reason)
            if qty:
                print(f"  EXECUTED RISK REDUCTION: {qty} shares")

        elif s.action in ["CORE_REVIEW", "RECOVERY_WATCH", "EARNINGS_WATCH"]:
            print(f"  REVIEW MODE: {s.action}; no automatic full exit")

    broker.update_prices(prices, quote_meta=quote_meta)
    final_equity = broker.equity(prices)
    broker.update_peak_equity(final_equity)
    broker.log_equity(final_equity)
    print_report(DB_PATH, broker, prices, rankings=rankings, quote_meta=quote_meta)
    print("-" * 110)
    print("V2.5.1 Test finished. Existing database/paper_state.json is preserved and updated.")
    print("Tiingo check: disabled; no Tiingo API requests were made.")


if __name__ == "__main__":
    main()
