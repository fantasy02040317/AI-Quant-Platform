from dataclasses import dataclass


@dataclass(frozen=True)
class ExitAssessment:
    score: int
    level: str
    reason: str


def assess_exit(df, ai_score: int, loss_pct: float = 0.0) -> ExitAssessment:
    """Score technical deterioration for an existing long position.

    Higher values mean stronger evidence that the trend is damaged.  The score
    intentionally combines several confirmations so one weak session does not
    force an otherwise strong position out.
    """
    if df is None or df.empty:
        return ExitAssessment(0, "HOLD", "No data for exit assessment")

    latest = df.iloc[-1]
    close = float(latest["close"])
    ma_fast = float(latest.get("ma_fast", close))
    ma_slow = float(latest.get("ma_slow", close))
    rsi = float(latest.get("rsi", 50) or 50)
    volume = float(latest.get("volume", 0) or 0)
    vol_avg = float(latest.get("vol_avg", 0) or 0)

    points = 0
    reasons = []

    if close < ma_slow:
        points += 25
        reasons.append("price below slow MA")
    if ma_fast < ma_slow:
        points += 25
        reasons.append("fast MA below slow MA")
    if rsi < 40:
        points += 15
        reasons.append("RSI below 40")
    if vol_avg > 0 and volume > vol_avg * 1.25 and close < ma_fast:
        points += 15
        reasons.append("heavy-volume weakness")

    if len(df) >= 6:
        close_5d = float(df.iloc[-6]["close"])
        if close_5d > 0 and close / close_5d - 1 <= -0.08:
            points += 15
            reasons.append("5-day decline >=8%")

    if loss_pct >= 0.15:
        points += 10
        reasons.append("position loss >=15%")

    # Strong AI score is a protection factor, but it cannot override a fully
    # broken trend. This delays premature exits without allowing unlimited loss.
    if ai_score >= 90:
        points -= 20
        reasons.append("high AI-score protection")
    elif ai_score >= 82:
        points -= 10
        reasons.append("AI-score protection")

    points = max(0, min(100, int(points)))
    text = ", ".join(reasons) if reasons else "No confirmed technical damage"

    if points >= 65:
        return ExitAssessment(points, "EXIT", text)
    if points >= 45:
        return ExitAssessment(points, "TRIM", text)
    if points >= 25:
        return ExitAssessment(points, "WATCH", text)
    return ExitAssessment(points, "HOLD", text)
