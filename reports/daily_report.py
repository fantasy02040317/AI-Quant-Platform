from database.db import get_conn


def print_report(db_path, broker, prices, rankings=None, quote_meta=None):
    quote_meta = quote_meta or broker.state.get("quote_meta", {}) or {}
    equity = broker.equity(prices)
    cash = broker.state["cash"]
    cash_pct = (cash / equity * 100) if equity else 0
    invested_pct = 100 - cash_pct if equity else 0
    peak = broker.state.get("peak_equity", equity)
    drawdown = broker.account_drawdown(equity) * 100 if hasattr(broker, "account_drawdown") else 0

    print("=" * 110)
    print(
        f"Equity: ${equity:,.2f} | Cash: ${cash:,.2f} ({cash_pct:.2f}%) | "
        f"Invested: {invested_pct:.2f}% | Peak: ${peak:,.2f} | DD: {drawdown:.2f}%"
    )
    print("-" * 110)

    if rankings:
        print("AI SCORE RANKING - TOP 10")
        for row in rankings[:10]:
            print(f"  {row['symbol']:<6} score={row['score']:<3} action={row['action']:<16} price=${row['price']:.2f} | {row['reason']}")
        print("-" * 110)

    upcoming = []
    for symbol, meta in quote_meta.items():
        days = meta.get("earnings_days")
        earnings_date = meta.get("earnings_date")
        if earnings_date is not None and days is not None and -1 <= int(days) <= 14:
            upcoming.append((int(days), symbol, earnings_date))
    if upcoming:
        print("UPCOMING EARNINGS - NEXT 14 DAYS")
        for days, symbol, earnings_date in sorted(upcoming):
            label = "today" if days == 0 else f"{days} day(s)"
            print(f"  {symbol:<6} {earnings_date} ({label})")
        print("-" * 110)

    print("Positions:")
    if not broker.state["positions"]:
        print("  No positions")
    else:
        for symbol, pos in broker.state["positions"].items():
            last = prices.get(symbol, pos.get("last_price", pos["avg_price"]))
            pnl = (last / pos["avg_price"] - 1) * 100
            meta = quote_meta.get(symbol, {})
            source = meta.get("source", "saved")
            ts = meta.get("timestamp", "")
            warn = " WARNING" if meta.get("warning") else ""
            print(
                f"  {symbol:<6} qty={pos['qty']:<6} avg=${pos['avg_price']:.2f} "
                f"last=${last:.2f} pnl={pnl:.2f}% source={source} time={ts}{warn}"
            )

    conn = get_conn(db_path)
    cur = conn.cursor()
    rows = cur.execute("SELECT timestamp,symbol,action,qty,price,value,reason FROM trades ORDER BY id DESC LIMIT 10").fetchall()
    conn.close()

    print("-" * 110)
    print("Recent trades:")
    if not rows:
        print("  No trades")
    else:
        for r in rows:
            print(f"  {r[0][:19]} {r[1]:<6} {r[2]:<5} qty={r[3]} price=${r[4]:.2f} | {r[6]}")
