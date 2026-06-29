from pathlib import Path

for path in ["database/paper_state.json", "database/ai_quant.db"]:
    p = Path(path)
    if p.exists():
        p.unlink()
        print(f"Deleted {path}")
print("Reset complete.")
