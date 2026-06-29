AI Quant Platform V2.0 Pro

新增功能：
1. AI评分系统，输出 Top 10 排行榜
2. 成长股回调买入 ACCUMULATE
3. 核心仓机制 CORE_HOLD / CORE_ACCUMULATE
4. Finnhub 最新报价用于估值、止损、止盈
5. Tiingo 历史日线用于 MA20 / MA50 / RSI / 52周高点
6. SQLite 保留历史交易、信号、排名、净值曲线

迁移旧账户：
从旧版本复制这3个到新文件夹：
1. .env
2. database/ai_quant.db
3. database/paper_state.json

运行：
cd /d D:\Trading\AI_Quant_Platform_V2_Pro
pip install -r requirements.txt
python run_paper.py

注意：
- 不复制 database/paper_state.json 会重新开始100000美元账户。
- 本系统仍是模拟盘，不会真实下单。
