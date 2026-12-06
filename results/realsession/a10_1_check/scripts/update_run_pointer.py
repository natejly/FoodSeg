"""update_run_pointer.py WORKTREE : update the A10 pointer in docs/REAL_SESSION_RUN.md (section 11, the three numbered lines that follow the A9 rehearsal paragraph) after A10.1 is registered:
the tool commit 7ecf718a replaces aa1dc2fe, the command with the F2 options as registered, the two data files a clean checkout needs.  The time is read from the heading of A10.1 in
docs/REAL_SESSION_PREREG.md of the same WORKTREE.  Exactly three lines of the run sheet are replaced; everything else is kept byte for byte (checked)."""
import re
import sys
from pathlib import Path

WT = Path(sys.argv[1])
run, pre = WT / "docs" / "REAL_SESSION_RUN.md", WT / "docs" / "REAL_SESSION_PREREG.md"
m = re.search(r"^### A10\.1, (\d{4}-\d\d-\d\d \d\d:\d\d) CST: ", pre.read_text(encoding="utf-8"), re.M)
assert m, "A10.1 is not registered in the pre-registration of this worktree"
ts = m.group(1)
old = run.read_text(encoding="utf-8")
REPL = [
    ("1. **A10, mass and density read-outs (text by track PAR/kcal, registered by MAIN in `docs/REAL_SESSION_PREREG.md` section 8 before any scan; made after the session; nothing changes for the owner or for the chain).**",
     f"1. **A10, mass and density read-outs (text by track PAR/kcal, registered by MAIN in `docs/REAL_SESSION_PREREG.md` section 8 before any scan; with its dated note A10.1, registered {ts} CST before any scan, which names the freeze commit of F2 and the tool commit; made after the session; nothing changes for the owner or for the chain).**"),
    ("2. PAR/kcal then runs its A10 read-out on branch `par-tracks` (point 7 of A10: `eval.par_kcal_session readout` on `SESSION_DIR/out/results/three_volumes.csv`, `SESSION_DIR/out/results/per_item_all.csv`, `SESSION_DIR/items.csv` and, if A9 was made, `--arm-file` its `support_items.csv`); it reads these files and nothing before them, and MAIN does not run it.",
     "2. PAR/kcal then runs its A10 read-out on branch `par-tracks` (point 7 of A10 with the two options of A10.1: `eval.par_kcal_session readout` on `SESSION_DIR/out/results/three_volumes.csv`, `SESSION_DIR/out/results/per_item_all.csv`, `SESSION_DIR/items.csv` and, if A9 was made, `--arm-file` its `support_items.csv`, then `--version2 --f2-status registered --out results/par_kcal/session/part1`; from a checkout of the tool commit `7ecf718a6a2963ec3c8a4d2814bec86fbedfa747`, which replaces `aa1dc2fef3037a150333ec52c7df287efb10cc93` for every run on the session; the checkout needs the two data files `data/nutrition_local.csv` and `data/fndds/fndds_2019_2020_per100g.csv`, which `par-tracks` does not track: links from the main checkout's `data/`, and without them the run stops with exit status 2); it reads these files and nothing before them, and MAIN does not run it."),
    ("3. MAIN's optional re-run for the hash comparison (every output but `run.json` is deterministic): `git archive aa1dc2fef3037a150333ec52c7df287efb10cc93` of `par-tracks` into an empty folder COPY, plus `data/nutrition_local.csv` and `data/fndds/fndds_2019_2020_per100g.csv` copied from MAIN's tree (a bare archive lacks them), then `PYTHONPATH=COPY:COPY/pipeline python -m eval.par_kcal_session readout ... --out OUT` from a scratch folder and `sha256sum` of OUT against PAR's files (done on the rehearsal: `results/realsession/a10_check/hash_comparison_rehearsal.txt`).",
     "3. MAIN's optional re-run for the hash comparison (every output but `run.json` is deterministic): `git archive 7ecf718a6a2963ec3c8a4d2814bec86fbedfa747` (the tool commit of A10.1; it replaces `aa1dc2fe`) of `par-tracks` into an empty folder COPY, plus `data/nutrition_local.csv` and `data/fndds/fndds_2019_2020_per100g.csv` linked or copied from MAIN's tree (a bare archive lacks them and stops with exit status 2), then `PYTHONPATH=COPY:COPY/pipeline python -m eval.par_kcal_session readout ... --version2 --f2-status registered --out OUT` from a scratch folder (not from inside COPY) and `sha256sum` of OUT against PAR's files (done on the rehearsal inputs: `results/realsession/a10_check/hash_comparison_rehearsal.txt` for `aa1dc2fe`; for `7ecf718a` `results/realsession/a10_1_check/VERIFICATION.md`)."),
]
new = old
for a, b in REPL:
    assert new.count(a) == 1, a[:60]
    new = new.replace(a, b)
run.write_text(new, encoding="utf-8")
got = run.read_text(encoding="utf-8")
ol, nl = old.split("\n"), got.split("\n")
diff = [i for i in range(len(ol)) if ol[i] != nl[i]]
print(f"RUN sheet: lines {len(ol)} before, {len(nl)} after; lines changed: {[i + 1 for i in diff]}; time of A10.1 used: {ts} CST")
assert len(ol) == len(nl) and len(diff) == 3
assert all(got.count(b) == 1 for _, b in REPL) and got.replace(REPL[0][1], REPL[0][0]).replace(REPL[1][1], REPL[1][0]).replace(REPL[2][1], REPL[2][0]) == old
print("RUN sheet: old text kept byte for byte outside the three lines: True")
