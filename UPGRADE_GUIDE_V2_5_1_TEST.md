# V2.5.1 Test Upgrade

1. Back up `database/paper_state.json` and `database/ai_quant.db` before replacing files.
2. Upload the complete package to a new Git branch named `V2.5.1-test`.
3. Keep the existing `.env`; do not upload API secrets to GitHub.
4. Install dependencies: `pip install -r requirements.txt`.
5. Run once manually: `python run_paper.py`.
6. Confirm the final line says `V2.5.1 Test finished` and inspect all REVIEW MODE messages.
7. Do not connect this release to real-money execution.

Optional environment settings:

- `POST_EARNINGS_OBSERVATION_DAYS=2`
- `HIGH_SCORE_PROTECTION=88`
