def score_stock(df, latest_price=None):
    latest = df.iloc[-1]
    price = float(latest_price if latest_price else latest["close"])
    close = float(latest["close"])

    score = 50

    if close > latest["ma_slow"]:
        score += 12
    if latest["ma_fast"] > latest["ma_slow"]:
        score += 12

    rsi = float(latest.get("rsi", 50))
    if 45 <= rsi <= 70:
        score += 12
    elif 35 <= rsi < 45:
        score += 6
    elif rsi > 80:
        score -= 8

    high_52w = float(latest.get("high_52w", close) or close)
    drawdown = 0 if high_52w <= 0 else (high_52w - close) / high_52w

    # Reward healthy growth-stock pullbacks, penalize crashes.
    if 0.10 <= drawdown <= 0.30:
        score += 14
    elif drawdown > 0.45:
        score -= 15

    if latest["volume"] > latest["vol_avg"] * 1.2:
        score += 8

    # Momentum confirmation
    if len(df) >= 22:
        mom_1m = close / float(df.iloc[-21]["close"]) - 1
        if mom_1m > 0.05:
            score += 8
        elif mom_1m < -0.15:
            score -= 8

    return min(100, max(0, int(score)))
