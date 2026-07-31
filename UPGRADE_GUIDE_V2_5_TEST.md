# V2.5 Test Upgrade

This package is an overlay built from V2.4. It intentionally excludes runtime account files.

## New test features
- JSON-based earnings guard; no guessed dates.
- Core-position drawdown review levels.
- Deep-pullback warnings without blind automatic averaging down.
- Three-day trade cooldown for new buys.
- Earnings section in the console report.
- NOK and GLW added to the test universe.

## Runtime files to preserve on AWS
Do not delete or overwrite:
- `.env`
- `database/paper_state.json`
- `database/ai_quant.db`
- `database/history_cache/`

## GitHub upload
Upload the extracted contents to branch `V2.5`. Because this is an overlay, existing unchanged V2.4 files remain in the branch.

## AWS test
```bash
cd ~/AI-Quant-Platform
git fetch origin
git checkout V2.5
git pull origin V2.5
source venv/bin/activate
python -m compileall .
python run_paper.py
```

## Earnings calendar
Edit `config/earnings_calendar.json` using `YYYY-MM-DD`. Missing symbols are reported as `No earnings data`; the program does not invent a date.

## Rollback
```bash
git checkout v2.4
python run_paper.py
```
