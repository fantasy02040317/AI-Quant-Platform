from dataclasses import dataclass
from strategy.ai_score import score_stock
from strategy.core_manager import review_core_drawdown
from strategy.pullback_manager import review_position_drawdown
from strategy.exit_score import assess_exit


@dataclass
class Signal:
    symbol: str
    action: str
    price: float
    reason: str
    score: int = 0
    position_mult: float = 1.0


class V2ProStrategy:
    def __init__(
        self,
        core_holdings,
        stop_loss_pct=0.08,
        core_stop_loss_pct=0.20,
        take_profit_pct=0.20,
        buy_min_score=82,
        accumulate_min_score=75,
        pullback_min=0.10,
        pullback_max=0.35,
        earnings_warning_days=7,
        earnings_block_days=3,
        post_earnings_observation_days=2,
        high_score_protection=88,
    ):
        self.core_holdings = set(core_holdings)
        self.stop_loss_pct = stop_loss_pct
        self.core_stop_loss_pct = core_stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.buy_min_score = buy_min_score
        self.accumulate_min_score = accumulate_min_score
        self.pullback_min = pullback_min
        self.pullback_max = pullback_max
        self.earnings_warning_days = earnings_warning_days
        self.earnings_block_days = earnings_block_days
        self.post_earnings_observation_days = post_earnings_observation_days
        self.high_score_protection = high_score_protection

    def _position_mult(self, score):
        if score >= 95:
            return 1.5
        if score >= 90:
            return 1.2
        if score >= 82:
            return 1.0
        return 0.5

    def _adjust_score_for_earnings(self, score, earnings_days):
        if earnings_days is None:
            return score, "No earnings data"
        if earnings_days < 0:
            return score, f"Earnings released {abs(earnings_days)} day(s) ago"
        if earnings_days <= self.earnings_block_days:
            return score - 40, f"Earnings very near: {earnings_days} day(s)"
        if earnings_days <= self.earnings_warning_days:
            return score - 15, f"Earnings in {earnings_days} day(s)"
        return score, f"Earnings in {earnings_days} day(s)"

    @staticmethod
    def _drawdown_risk_mult(account_drawdown, score):
        """Graduated account protection instead of the old 12% hard block."""
        if account_drawdown >= 0.16:
            return 0.0, "DD >=16%: new risk positions paused"
        if account_drawdown >= 0.12:
            if score >= 95:
                return 0.35, "DD 12-16%: only score >=95 allowed at 35% size"
            return 0.0, "DD 12-16%: score below 95; no new position"
        if account_drawdown >= 0.08:
            return 0.50, "DD 8-12%: position size reduced to 50%"
        return 1.0, "DD below 8%: normal risk"

    def evaluate(
        self,
        symbol,
        df,
        latest_price=None,
        has_position=False,
        entry_price=0,
        earnings_days=None,
        account_drawdown=0,
    ):
        if df.empty or len(df) < 60:
            return Signal(symbol, "HOLD", 0, "Not enough data", 0)

        latest = df.iloc[-1]
        price = float(latest_price if latest_price else latest["close"])
        close = float(latest["close"])

        raw_score = score_stock(df, latest_price=price)
        score, earnings_msg = self._adjust_score_for_earnings(raw_score, earnings_days)

        high_52w = float(latest.get("high_52w", close) or close)
        drawdown = 0 if high_52w <= 0 else (high_52w - close) / high_52w

        is_core = symbol in self.core_holdings
        trend_ok = close > latest["ma_slow"] or latest["ma_fast"] > latest["ma_slow"]
        healthy_pullback = self.pullback_min <= drawdown <= self.pullback_max
        post_earnings_watch = (
            earnings_days is not None
            and -self.post_earnings_observation_days <= earnings_days < 0
        )

        # Existing-position logic is always evaluated, even during account drawdown.
        if has_position:
            loss_pct = 0.0
            if entry_price > 0:
                loss_pct = max(0.0, (entry_price - price) / entry_price)

            exit_assessment = assess_exit(df, score, loss_pct)

            if is_core and loss_pct >= self.core_stop_loss_pct:
                core_review = review_core_drawdown(loss_pct)
                pullback = review_position_drawdown(loss_pct, score, is_core=True)
                return Signal(
                    symbol,
                    "CORE_REVIEW",
                    price,
                    f"{core_review.level}: {core_review.message}; exit score "
                    f"{exit_assessment.score}/100; {pullback.message}",
                    score,
                )

            if post_earnings_watch and exit_assessment.level not in {"EXIT"}:
                return Signal(
                    symbol,
                    "EARNINGS_WATCH",
                    price,
                    f"Post-earnings observation; exit score {exit_assessment.score}/100; "
                    f"{exit_assessment.reason}",
                    score,
                )

            # Non-core hard stop now requires confirmation, except for a deep emergency loss.
            if not is_core and loss_pct >= self.stop_loss_pct:
                emergency_loss = loss_pct >= max(self.stop_loss_pct + 0.10, 0.20)
                if emergency_loss or exit_assessment.level == "EXIT":
                    return Signal(
                        symbol,
                        "SELL",
                        price,
                        f"Confirmed exit: loss {loss_pct:.1%}, exit score "
                        f"{exit_assessment.score}/100; {exit_assessment.reason}",
                        score,
                    )
                if exit_assessment.level == "TRIM":
                    return Signal(
                        symbol,
                        "REDUCE",
                        price,
                        f"Stop threshold reached but damage not fully confirmed; trim 50%. "
                        f"Exit score {exit_assessment.score}/100; {exit_assessment.reason}",
                        score,
                    )
                if score >= self.high_score_protection:
                    return Signal(
                        symbol,
                        "RECOVERY_WATCH",
                        price,
                        f"Loss {loss_pct:.1%}, but AI score {score} remains high; wait for "
                        f"trend confirmation. Exit score {exit_assessment.score}/100",
                        score,
                    )
                return Signal(
                    symbol,
                    "REDUCE",
                    price,
                    f"Stop threshold reached; trim 33% while monitoring. Exit score "
                    f"{exit_assessment.score}/100; {exit_assessment.reason}",
                    score,
                )

            if earnings_days is not None and 0 <= earnings_days <= 3:
                return Signal(symbol, "TAKE_PROFIT", price, f"Earnings risk: {earnings_msg}; trim 30%", score)

            if entry_price > 0 and price >= entry_price * (1 + self.take_profit_pct):
                return Signal(symbol, "TAKE_PROFIT", price, "Profit above +20%; trim 33%", score)

            if exit_assessment.level == "EXIT":
                return Signal(
                    symbol, "SELL", price,
                    f"Trend damage confirmed; exit score {exit_assessment.score}/100; {exit_assessment.reason}",
                    score,
                )
            if exit_assessment.level == "TRIM":
                return Signal(
                    symbol, "REDUCE", price,
                    f"Trend weakening; trim 33%. Exit score {exit_assessment.score}/100; {exit_assessment.reason}",
                    score,
                )

            if is_core:
                return Signal(symbol, "CORE_HOLD", price, f"Core position held; exit score {exit_assessment.score}/100", score)
            return Signal(symbol, "HOLD", price, f"Position held; exit score {exit_assessment.score}/100", score)

        # No new buys immediately before or just after earnings.
        if earnings_days is not None and 0 <= earnings_days <= self.earnings_block_days:
            return Signal(symbol, "HOLD", price, f"Blocked new buy: {earnings_msg}", score, 0)
        if post_earnings_watch:
            return Signal(symbol, "HOLD", price, f"Post-earnings observation: {earnings_msg}", score, 0)

        risk_mult, risk_msg = self._drawdown_risk_mult(account_drawdown, score)
        mult = self._position_mult(score) * risk_mult

        if risk_mult == 0:
            return Signal(symbol, "HOLD", price, risk_msg, score, 0)

        if score >= self.buy_min_score and trend_ok:
            return Signal(
                symbol, "BUY", price,
                f"AI score {score} >= {self.buy_min_score}; {earnings_msg}; {risk_msg}",
                score, mult,
            )

        if score >= self.accumulate_min_score and healthy_pullback and trend_ok:
            return Signal(
                symbol, "ACCUMULATE", price,
                f"Healthy pullback + AI score {score}; {earnings_msg}; {risk_msg}",
                score, mult,
            )

        if is_core and score >= 65 and trend_ok:
            return Signal(
                symbol, "CORE_ACCUMULATE", price,
                f"Core candidate + score {score}; {earnings_msg}; {risk_msg}",
                score, 0.5 * risk_mult,
            )

        return Signal(symbol, "HOLD", price, "No buy signal", score)
