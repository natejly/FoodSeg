"""scripts/bouchet/szp_submit.sh in a dry run (stub `sbatch` and `szp_cells.sh` in a scratch directory, nothing is submitted).  Stage 2 found that a single-letter group (`... szp_submit.sh CODE B`)
truncated the cells file that szp_cells.sh had just written and cat-ed it onto itself: "production cells: 0" and an empty array would have been submitted."""
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SUBMIT = REPO / "scripts/bouchet/szp_submit.sh"
CELLS_STUB = """#!/bin/bash
# stub of szp_cells.sh: writes OUT/lists/cells_<G>.tsv for every letter (A: 3 cells, B: 8, C: 2, D: 2), like the real script
CODE=$1; OUT=$2; GROUPS_=${3:-ACD}
mkdir -p "$OUT/lists"
n() { case $1 in A) echo 3;; B) echo 8;; C) echo 2;; D) echo 2;; esac; }
for G in $(echo "$GROUPS_" | fold -w1); do
  : > "$OUT/lists/cells_$G.tsv"
  if [ "${STUB_EMPTY:-0}" != 1 ]; then for i in $(seq 1 $(n $G)); do printf '%s_T2_ip\\tset\\t/x/%s%02d\\n' "$G" "$G" "$i" >> "$OUT/lists/cells_$G.tsv"; done; fi
done
"""
SBATCH_STUB = """#!/bin/bash
echo "sbatch $* CELLS=${CELLS:-} lines=$( [ -n "${CELLS:-}" ] && [ -f "$CELLS" ] && wc -l < "$CELLS" || echo -)" >> "$STUB_LOG"
n=$(wc -l < "$STUB_LOG"); echo $((9000 + n))
"""


def run_submit(tmp_path, group, **env):
    code = tmp_path / "code"
    (code / "scripts/bouchet").mkdir(parents=True)
    (code / "COMMIT").write_text("deadbeef\n")
    (code / "scripts/bouchet/szp_cells.sh").write_text(CELLS_STUB)
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "sbatch").write_text(SBATCH_STUB)
    (stub / "sbatch").chmod((stub / "sbatch").stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "sbatch.log"
    root = tmp_path / "root"
    e = {**os.environ, "PATH": f"{stub}:{os.environ['PATH']}", "STUB_LOG": str(log), "ROOT": str(root), "NOPRE": "1", "NTASK": "5", **env}
    script = Path(env["SCRIPT"]) if "SCRIPT" in env else SUBMIT
    r = subprocess.run(["bash", str(script), str(code), group], capture_output=True, text=True, env=e, timeout=60)
    return r, root, log


def test_a_single_letter_group_keeps_its_cells_and_submits_the_production_array(tmp_path):
    r, root, log = run_submit(tmp_path, "B")
    assert r.returncode == 0, r.stderr
    assert "production cells: 8 in" in r.stdout and f"{root}/lists/cells_B.tsv" in r.stdout
    assert len((root / "lists/cells_B.tsv").read_text().splitlines()) == 8
    calls = log.read_text().splitlines()
    assert any("--array=0-4" in c and "szp_run" in c and "lines=8" in c for c in calls)                  # the production array runs the 8 cells
    assert any("szp_done" in c and "--dependency=afterany" in c for c in calls)
    assert "DONE_B" in r.stdout


@pytest.mark.parametrize("group,n", [("ACD", 7), ("CD", 4), ("AB", 11), ("A", 3), ("D", 2)])
def test_every_group_gives_the_sum_of_its_letters(tmp_path, group, n):
    r, root, log = run_submit(tmp_path, group)
    assert r.returncode == 0, r.stderr
    assert f"production cells: {n} in" in r.stdout
    assert len((root / f"lists/cells_{group}.tsv").read_text().splitlines()) == n
    assert any(f"lines={n}" in c for c in log.read_text().splitlines())


def test_an_empty_cells_file_stops_the_script_and_submits_nothing(tmp_path):
    r, root, log = run_submit(tmp_path, "B", STUB_EMPTY="1")
    assert r.returncode != 0 and "FATAL" in r.stderr and "is empty" in r.stderr
    assert not log.exists() or log.read_text() == ""
    (tmp_path / "multi").mkdir()
    r2, _, log2 = run_submit(tmp_path / "multi", "ACD", STUB_EMPTY="1")
    assert r2.returncode != 0 and "is empty" in r2.stderr and (not log2.exists() or log2.read_text() == "")


def test_the_unfixed_script_of_stage_2_would_have_failed_these_tests(tmp_path):
    """Regression guard of the test itself: the committed script before the fix (git history) printed 'production cells: 0' for a single-letter group."""
    old = subprocess.run(["git", "-C", str(REPO), "show", "7cd06a4c:scripts/bouchet/szp_submit.sh"], capture_output=True, text=True)
    if old.returncode != 0:
        pytest.skip("history not available")
    p = tmp_path / "old_submit.sh"
    p.write_text(old.stdout)
    (tmp_path / "old").mkdir()
    r, root, log = run_submit(tmp_path / "old", "B", SCRIPT=str(p))
    assert "production cells: 0 in" in r.stdout
