"""Smoke tests of the round-1 report helpers (pipeline/tools/voldial_round1_md.py, voldial_round1_hyp.py, voldial_render_summary.py).
The first two run on the committed round-1 tables (skipped when results/voldial/round1/tables is absent); the render summary runs on synthetic inputs."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "voldial" / "round1" / "tables"


def run(script, *args):
    return subprocess.run([sys.executable, str(ROOT / "pipeline" / "tools" / script), *map(str, args)], capture_output=True, text=True, cwd=ROOT)


@pytest.mark.skipif(not (TABLES / "round1_baseline.csv").exists(), reason="round-1 tables not present")
def test_md_and_hyp_on_committed_tables(tmp_path):
    out = tmp_path / "a.md"
    r = run("voldial_round1_md.py", TABLES, out, "--title", "t")
    assert r.returncode == 0, r.stderr
    txt = out.read_text()
    for h in ["## 1. Baseline, masks gt, rung B", "## 1. Baseline, masks sam, rung B", "## 2b. Component budget", "## 3a. Size bands", "## 4. Distance to the 5 % target"]:
        assert h in txt
    assert "Best existing combination, subset all, rung B" in txt
    out2 = tmp_path / "b.md"
    r = run("voldial_round1_hyp.py", TABLES, out2)
    assert r.returncode == 0, r.stderr
    t2 = out2.read_text()
    for k in ["H1: holds in", "H2: below T0 in", "H3: holds for", "H4 at NP:", "F7 trigger:"]:
        assert k in t2


def test_render_summary_synthetic(tmp_path):
    q = tmp_path / "q"; q.mkdir(); o = tmp_path / "o"; o.mkdir()
    split = tmp_path / "split.tsv"
    split.write_text("category\tobject\tscene_id\tsplit\napple\ta1\ts998000\tDEV\nkiwi\tk1\ts998001\tDEV\npear\tp1\ts998002\tTEST\n")
    gpu = "billing=150,cpu=6,gres/gpu:h100=1,gres/gpu=1,mem=32G,node=1"
    (q / "sacct_render.txt").write_text("\n".join([
        f"35788244_0|gpu_h100|COMPLETED|2026-12-05T01:00:00|2026-12-05T01:30:00|00:30:00|{gpu}|n1",
        f"35788244_1|gpu_h100|COMPLETED|2026-12-05T01:00:00|2026-12-05T02:00:00|01:00:00|{gpu}|n2",
        f"35788244_2|gpu_h100|COMPLETED|2026-12-05T01:00:00|2026-12-05T03:00:00|02:00:00|{gpu}|n3"]) + "\n")
    rows = [("s998000", "gen", 400), ("s998000", "T2", 500), ("s998000", "T6", 900), ("s998000", "qa", 10), ("s998000", "variants", 60), ("s998001", "gen", 400), ("s998001", "qa", 10)]
    (q / "render_times_dev.tsv").write_text("".join(f"{s}\t{st}\t{sec}\thost\tNVIDIA_H100_80GB_HBM3\t0\t0\n" for s, st, sec in rows))
    r = run("voldial_render_summary.py", q, split, o)
    assert r.returncode == 0, r.stderr
    txt = (o / "render_summary.md").read_text()
    assert "DEV tasks 2 " in txt and "scenes done 1, dead 1" in txt          # the TEST task (index 2) is not counted
    assert "s998002" not in (o / "render_tasks_dev.tsv").read_text()
