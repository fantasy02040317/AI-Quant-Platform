from dataclasses import dataclass
from strategy.ai_score import score_stock
from strategy.core_manager import review_core_drawdown
from strategy.pullback_manager import review_position_drawdown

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
        earnings_block_days=3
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

        if earnings_days <= self.earnings_block_days:
            return score - 40, f"Earnings very near: {earnings_days} day(s)"

        if earnings_days <= 2:
            return score - 30, f"Earnings in {earnings_days} day(s)"

        if earnings_days <= self.earnings_warning_days:
            return score - 15, f"Earnings in {earnings_days} day(s)"

        return score, f"Earnings in {earnings_days} day(s)"

    def evaluate(
        self,
        symbol,
        df,
        latest_price=None,
        has_position=False,
        entry_price=0,
        earnings_days=None,
        account_drawdown=0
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

        # Account protection mode
        if account_drawdown >= 0.15:
            return Signal(symbol, "HOLD", price, "Account drawdown >15%; stop new trading", score, 0)

        risk_mult = 1.0
        if account_drawdown >= 0.12:
            risk_mult = 0.0
        elif account_drawdown >= 0.08:
            risk_mult = 0.5

        # Existing position logic
        if has_position:
            if entry_price > 0:
                loss_pct = (entry_price - price) / entry_price

                if is_core and loss_pct >= self.core_stop_loss_pct:
                    core_review = review_core_drawdown(loss_pct)
                    pullback = review_position_drawdown(loss_pct, score, is_core=True)
                    return Signal(
                        symbol,
                        "CORE_REVIEW",
                        price,
                        f"{core_review.level}: {core_review.message}; {pullback.message}",
                        score,
                    )

                if not is_core and price <= entry_price * (1 - self.stop_loss_pct):
                    pullback = review_position_drawdown(loss_pct, score, is_core=False)
                    return Signal(
                        symbol,
                        "SELL",
                        price,
                        f"Hard stop loss using latest quote; {pullback.message}",
                        score,
                    )

            if earnings_days is not None and earnings_days <= 3:
                return Signal(symbol, "TAKE_PROFIT", price, f"Earnings risk: {earnings_msg}; trim 30%", score)

            if entry_price > 0 and price >= entry_price * (1 + self.take_profit_pct):
                return Signal(symbol, "TAKE_PROFIT", price, "Profit above +20%; trim 33%", score)

            if is_core:
                return Signal(symbol, "CORE_HOLD", price, "Core position held", score)

            return Signal(symbol, "HOLD", price, "Position held", score)

        # No new buys near earnings
        if earnings_days is not None and earnings_days <= self.earnings_block_days:
            return Signal(symbol, "HOLD", price, f"Blocked new buy: {earnings_msg}", score, 0)

        # New position logic
        mult = self._position_mult(score) * risk_mult

        if risk_mult == 0:
            return Signal(symbol, "HOLD", price, "Account drawdown >12%; new buys disabled", score, 0)

        if score >= self.buy_min_score and trend_ok:
            return Signal(symbol, "BUY", price, f"AI score {score} >= {self.buy_min_score}; {earnings_msg}", score, mult)

        if score >= self.accumulate_min_score and healthy_pullback and trend_ok:
            return Signal(symbol, "ACCUMULATE", price, f"Healthy pullback + AI score {score}; {earnings_msg}", score, mult)

        if is_core and score >= 65 and trend_ok:
            return Signal(symbol, "CORE_ACCUMULATE", price, f"Core candidate + score {score}; {earnings_msg}", score, 0.5 * risk_mult)

        return Signal(symbol, "HOLD", price, "No buy signal", score)