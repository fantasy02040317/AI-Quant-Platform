# V2.4 升级步骤

## GitHub

请上传到 `v2.4` 分支，不要替换 `main`。

只上传源码文件，不上传：

```text
__pycache__
*.pyc
.env
database/*.db
database/*.json
database/history_cache/
```

## AWS 测试

```bash
sudo su - ubuntu
cd ~/AI-Quant-Platform
git fetch
git checkout v2.4
git pull
source venv/bin/activate
pip install -r requirements.txt
python run_paper.py
```

## 如果需要回滚

```bash
git checkout main
git pull
source venv/bin/activate
python run_paper.py
```

## 测试标准

1. 程序可以启动。
2. 无 `ModuleNotFoundError`。
3. 无 `Tiingo rate limit reached`。
4. 每只股票可以显示 `history=Alpaca historical daily` 或 `history=Finnhub historical daily` 或 `history cache`。
5. Paper state 正常保存。
