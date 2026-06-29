class RiskManager:
    def __init__(self, min_cash_reserve_pct=0.20, max_position_pct=0.12):
        self.min_cash_reserve_pct = float(min_cash_reserve_pct)
        self.max_position_pct = float(max_position_pct)

    def available_buying_budget(self, broker, equity, requested_budget):
        """Return budget allowed after keeping minimum cash reserve."""
        min_cash = equity * self.min_cash_reserve_pct
        available = max(0.0, broker.state.get("cash", 0.0) - min_cash)
        return max(0.0, min(float(requested_budget), available))

    def cash_reserve_warning(self, broker, equity):
        if equity <= 0:
            return ""
        cash = broker.state.get("cash", 0.0)
        cash_pct = cash / equity
        if cash_pct < self.min_cash_reserve_pct:
            return (
                f"Cash reserve low: cash=${cash:,.2f} ({cash_pct * 100:.2f}%) < "
                f"target {self.min_cash_reserve_pct * 100:.0f}%. New buys will be blocked."
            )
        return ""
