# AI Quant Platform V2.4 Pro Cloud

V2.4 的核心目标：完全绕过 Tiingo 限流问题，并保留 V2.3 的 Paper Trading、AI Score、RiskManager 和止盈止损逻辑。

## 主要变化

- 删除 Tiingo 数据依赖。
- 新增 `data/alpaca_history_client.py`，使用 Alpaca Historical Daily Bars 作为主要历史 K 线来源。
- 增强 `data/finnhub_client.py`，支持 Finnhub 日线历史数据作为备用。
- 新增 `data/history_provider.py`，提供 Alpaca → Finnhub → Cache 的自动切换。
- 重写 `data/quote_manager.py`，最新价格来源为 Alpaca → Finnhub → 历史收盘价，不再使用 Tiingo。
- 新增历史数据缓存目录 `database/history_cache/`，减少 API 请求。

## 启动

```bash
source venv/bin/activate
pip install -r requirements.txt
python run_paper.py
```

## 云端循环

```bash
python run_cloud_loop.py
```

## 验证重点

启动日志应该出现：

```text
Tiingo disabled: V2.4 does not import or request Tiingo data.
Alpaca Historical enabled
```

不应该再出现：

```text
Tiingo rate limit reached
```
