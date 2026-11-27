"""held-out key list (cells.py rule) + oracle-name files for the B-with-oracle-names run (mf3d_e2e_run --names-from)."""
import json
import re
from pathlib import Path

L = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder")
keys = sorted(L.joinpath("keys_mf3d.txt").read_text().strip().split(","))
cats = {k: re.sub(r"\(bowl\)", "", k.split("__")[0]).strip().lower() for k in keys}
uc = sorted(set(cats.values()))
dev = {c for i, c in enumerate(uc) if i % 2 == 0}
held = [k for k in keys if cats[k] not in dev]
print(len(keys), len(held))
(L / "keys_mf3d_heldout.txt").write_text(",".join(held))
d = L / "bnames/names/orbit"
d.mkdir(parents=True, exist_ok=True)
for k in held:   # oracle_name(gt): category lower, '(bowl)' dropped, '_' -> ' '
    n = k.split("__")[0].lower().replace("(bowl)", "").replace("_", " ").strip()
    (d / f"{k}.json").write_text(json.dumps({"key": k, "variant": "orbit", "mode": "names", "names": [n], "items": []}))
print(sorted({json.loads(p.read_text())["names"][0] for p in d.glob("*.json")}))
