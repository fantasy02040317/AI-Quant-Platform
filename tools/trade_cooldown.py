from datetime import datetime, timedelta
from typing import Optional

from database.db import get_conn


def last_trade_time(db_path: str, symbol: str) -> Optional[datetime]:
    conn = get_conn(db_path)
    try:
        row = conn.execute(
            "SELECT timestamp FROM trades WHERE symbol=? ORDER BY id DESC LIMIT 1",
            (symbol,),
        ).fetchone()
    finally:
        conn.close()
    if not row or not row[0]:
        return None
    try:
        return datetime.fromisoformat(row[0])
    except ValueError:
        return None


def cooldown_remaining_days(db_path: str, symbol: str, cooldown_days: int) -> int:
    last = last_trade_time(db_path, symbol)
    if last is None:
        return 0
    end = last + timedelta(days=max(0, int(cooldown_days)))
    remaining = end - datetime.now()
    if remaining.total_seconds() <= 0:
        return 0
    return max(1, remaining.days + (1 if remaining.seconds else 0))
