import json
from pathlib import Path
from datetime import datetime
from database.db import get_conn

class PaperBroker:
    def __init__(self, db_path, state_path="database/paper_state.json", starting_cash=100000):
        self.db_path = db_path
        self.state_path = Path(state_path)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.starting_cash = starting_cash
        self.state = self._load()
        self.state.setdefault("cash", self.starting_cash)
        self.state.setdefault("positions", {})
        self.state.setdefault("quote_meta", {})
        self.state.setdefault("peak_equity", self.starting_cash)

    def _load(self):
        if self.state_path.exists():
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        return {"cash": self.starting_cash, "positions": {}, "quote_meta": {}, "peak_equity": self.starting_cash}

    def save(self):
        self.state_path.write_text(json.dumps(self.state, indent=2), encoding="utf-8")

    def has_position(self, symbol):
        return symbol in self.state["positions"]

    def entry_price(self, symbol):
        return self.state["positions"].get(symbol, {}).get("avg_price", 0)

    def position_value(self, symbol, prices):
        if symbol not in self.state["positions"]:
            return 0
        pos = self.state["positions"][symbol]
        return pos["qty"] * prices.get(symbol, pos.get("last_price", pos["avg_price"]))

    def equity(self, prices):
        total = self.state["cash"]
        for symbol, pos in self.state["positions"].items():
            total += pos["qty"] * prices.get(symbol, pos.get("last_price", pos["avg_price"]))
        return total

    def update_peak_equity(self, equity):
        self.state["peak_equity"] = max(float(self.state.get("peak_equity", self.starting_cash)), float(equity))
        self.save()
        return self.state["peak_equity"]

    def account_drawdown(self, equity):
        peak = float(self.state.get("peak_equity", self.starting_cash) or self.starting_cash)
        if peak <= 0:
            return 0
        return max(0, (peak - float(equity)) / peak)

    def log_trade(self, symbol, action, qty, price, value, reason):
        conn = get_conn(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO trades(timestamp,symbol,action,qty,price,value,reason) VALUES(?,?,?,?,?,?,?)",
            (datetime.now().isoformat(), symbol, action, qty, price, value, reason)
        )
        conn.commit()
        conn.close()

    def buy(self, symbol, price, target_value, reason):
        spend = min(self.state["cash"], target_value)
        qty = int(spend // price)
        if qty <= 0:
            return None

        value = qty * price
        self.state["cash"] -= value

        if symbol in self.state["positions"]:
            pos = self.state["positions"][symbol]
            old_value = pos["qty"] * pos["avg_price"]
            new_qty = pos["qty"] + qty
            new_avg = (old_value + value) / new_qty
            pos["qty"] = new_qty
            pos["avg_price"] = new_avg
            pos["last_price"] = price
        else:
            self.state["positions"][symbol] = {"qty": qty, "avg_price": price, "last_price": price}

        self.log_trade(symbol, "BUY", qty, price, value, reason)
        self.save()
        return qty

    def sell(self, symbol, price, pct, reason):
        if symbol not in self.state["positions"]:
            return None
        pos = self.state["positions"][symbol]
        qty = int(pos["qty"] * pct)
        if qty <= 0:
            return None

        value = qty * price
        self.state["cash"] += value
        pos["qty"] -= qty
        pos["last_price"] = price
        if pos["qty"] <= 0:
            del self.state["positions"][symbol]
            self.state.get("quote_meta", {}).pop(symbol, None)

        self.log_trade(symbol, "SELL", qty, price, value, reason)
        self.save()
        return qty

    def update_prices(self, prices, quote_meta=None):
        quote_meta = quote_meta or {}
        self.state.setdefault("quote_meta", {})
        for symbol, price in prices.items():
            if symbol in self.state["positions"]:
                self.state["positions"][symbol]["last_price"] = price
                if symbol in quote_meta:
                    self.state["quote_meta"][symbol] = quote_meta[symbol]
        self.save()

    def log_equity(self, equity):
        conn = get_conn(self.db_path)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO equity_curve(timestamp,equity,cash) VALUES(?,?,?)",
            (datetime.now().isoformat(), equity, self.state["cash"])
        )
        conn.commit()
        conn.close()
