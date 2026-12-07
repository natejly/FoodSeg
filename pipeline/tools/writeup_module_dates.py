"""writeup_module_dates: the date of the last change, before the seal of the first sealed set, of every module that defines frozen configuration 1.

    python -m tools.writeup_module_dates [--sealed c07844f3] [--out docs/writeup/tables/methods_module_dates.csv] [--check]

One row per file: path, last commit that touched it at or before the sealed commit (short hash), its date (author date, ISO), and whether the file is
unchanged between that commit and HEAD.  `docs/writeup/METHODS.md` (section 1.8) names the CSV as the source of the "frozen since" column of its stage
table.  `--check` regenerates the table and compares it with the committed file (exit status 1 on a difference).
"""
from __future__ import annotations

import argparse
import csv
import io
import subprocess
import sys
from pathlib import Path

SEALED_COMMIT = "c07844f3e667ebdb88c6596232248091287bf4a9"
MODULES = [
    "capture-app/Sources/ScanRecorder.swift",
    "pipeline/foodscan/loader.py",
    "pipeline/foodscan/main.py",
    "pipeline/foodscan/run_meal.py",
    "pipeline/foodscan/pose_refine.py",
    "pipeline/foodscan/fuse.py",
    "pipeline/foodscan/volume.py",
    "pipeline/foodscan/hull_excess.py",
    "pipeline/foodscan/hull_excess_model.json",
    "pipeline/foodscan/dish_surface.py",
    "pipeline/foodscan/mask_evidence.py",
    "pipeline/foodscan/segment.py",
    "pipeline/foodscan/labels.py",
    "pipeline/foodscan/naming.py",
    "pipeline/foodscan/density_table.py",
    "pipeline/foodscan/nutrition.py",
    "pipeline/foodscan/kcal_fallback.py",
    "pipeline/eval/frozen_config.py",
    "pipeline/eval/frozen_run.py",
    "pipeline/eval/frozen_gpu.py",
    "pipeline/eval/frozen_a1.py",
    "pipeline/eval/frozen_score.py",
    "pipeline/eval/sp2_filter.py",
    "pipeline/eval/heat_field.py",
    "pipeline/eval/heat_core.py",
    "pipeline/eval/heat_name.py",
    "results/heat/names/frozen.json",
]


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=cwd).stdout.strip()


def rows(root: Path, sealed: str = SEALED_COMMIT) -> list[dict]:
    out = []
    for m in MODULES:
        line = git("log", "-1", "--format=%h %ad", "--date=short", sealed, "--", m, cwd=root)
        h, d = (line.split() + ["", ""])[:2]
        changed = bool(git("diff", "--name-only", sealed, "HEAD", "--", m, cwd=root))
        out.append({"path": m, "last_commit_before_seal": h, "date": d, "changed_after_seal": "yes" if changed else "no"})
    return out


def to_csv(rs: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, ["path", "last_commit_before_seal", "date", "changed_after_seal"], lineterminator="\n")
    w.writeheader()
    w.writerows(rs)
    return buf.getvalue()


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sealed", default=SEALED_COMMIT)
    ap.add_argument("--out", type=Path, default=Path("docs/writeup/tables/methods_module_dates.csv"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    root = Path(git("rev-parse", "--show-toplevel", cwd=Path.cwd()))
    text = to_csv(rows(root, a.sealed))
    out = root / a.out
    if a.check:
        same = out.exists() and out.read_text() == text
        print("OK: the committed table equals the regenerated one" if same else "DIFFERENT: regenerate with this tool")
        sys.exit(0 if same else 1)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(f"wrote {out} ({len(MODULES)} rows)")


if __name__ == "__main__":
    main()
