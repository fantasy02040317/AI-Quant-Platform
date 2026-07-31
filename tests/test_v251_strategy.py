import unittest
import pandas as pd

from strategy.v2_strategy import V2ProStrategy


def frame(uptrend=True, heavy_drop=False):
    rows = []
    for i in range(80):
        close = 100 + i * 0.5 if uptrend else 140 - i * 0.5
        rows.append({
            "close": close,
            "ma_fast": close - 1 if uptrend else close + 4,
            "ma_slow": close - 3 if uptrend else close + 8,
            "rsi": 58 if uptrend else 32,
            "volume": 130 if uptrend else 100,
            "vol_avg": 100,
            "high_52w": 180 if uptrend else 150,
        })
    if heavy_drop:
        rows[-1]["close"] = rows[-6]["close"] * 0.88
        rows[-1]["ma_fast"] = rows[-1]["close"] + 5
        rows[-1]["ma_slow"] = rows[-1]["close"] + 10
        rows[-1]["rsi"] = 30
        rows[-1]["volume"] = 150
    return pd.DataFrame(rows)


class Strategy251Tests(unittest.TestCase):
    def setUp(self):
        self.s = V2ProStrategy(core_holdings={"QQQ"})

    def test_high_score_allowed_at_13pct_drawdown_with_small_size(self):
        sig = self.s.evaluate("TEST", frame(True), latest_price=139.5, account_drawdown=0.13)
        self.assertEqual(sig.action, "BUY")
        self.assertLessEqual(sig.position_mult, 0.525)

    def test_low_score_blocked_at_13pct_drawdown(self):
        sig = self.s.evaluate("TEST", frame(False), latest_price=100, account_drawdown=0.13)
        self.assertEqual(sig.action, "HOLD")
        self.assertEqual(sig.position_mult, 0)

    def test_high_score_stop_enters_recovery_watch(self):
        sig = self.s.evaluate(
            "TEST", frame(True), latest_price=90, has_position=True,
            entry_price=100, account_drawdown=0.05,
        )
        self.assertIn(sig.action, {"RECOVERY_WATCH", "REDUCE"})

    def test_confirmed_damage_sells(self):
        sig = self.s.evaluate(
            "TEST", frame(False, heavy_drop=True), latest_price=80,
            has_position=True, entry_price=100,
        )
        self.assertEqual(sig.action, "SELL")

    def test_post_earnings_observation_blocks_new_buy(self):
        sig = self.s.evaluate("TEST", frame(True), latest_price=139.5, earnings_days=-1)
        self.assertEqual(sig.action, "HOLD")
        self.assertIn("Post-earnings", sig.reason)


if __name__ == "__main__":
    unittest.main()
