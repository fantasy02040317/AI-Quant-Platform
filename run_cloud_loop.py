import subprocess
import sys
import time
from datetime import datetime, timezone

SLEEP_SECONDS = 300

while True:
    print("=" * 110)
    print(f"[{datetime.now(timezone.utc).isoformat()} UTC] Starting AI Quant V2.4 cycle...")
    print("=" * 110)
    try:
        result = subprocess.run([sys.executable, "run_paper.py"], check=False)
        print(f"[{datetime.now(timezone.utc).isoformat()} UTC] Cycle finished, return code={result.returncode}")
    except Exception as e:
        print(f"[{datetime.now(timezone.utc).isoformat()} UTC] Loop error: {e}")
    print(f"Sleeping {SLEEP_SECONDS} seconds...")
    time.sleep(SLEEP_SECONDS)
