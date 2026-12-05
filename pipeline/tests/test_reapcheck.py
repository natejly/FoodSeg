"""docs/REAP_CHECK.md: the recomputation of the primary contrast from the published rows, and the shell self-test of scripts/bouchet/reapcheck.sh."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools import reapcheck_recompute as RR

REPO = Path(__file__).resolve().parents[2]


def _tables():
    base = {"s1": [30.0, 20.0], "s2": [10.0], "s3": [40.0, 25.0], "s4": [15.0]}
    froz = {"s1": [20.0, 18.0], "s2": [12.0], "s3": [22.0, 20.0], "s4": [5.0]}
    items, scenes = [], []
    for arm, d in (("BASE", base), ("FROZEN1", froz)):
        for sc, v in d.items():
            scenes.append({"arm": arm, "scene": sc})
            items += [{"arm": arm, "scene": sc, "gid": str(i + 1), "ape": str(x)} for i, x in enumerate(v)]
    return items, scenes


def test_c1_point_estimate_and_removal():
    items, scenes = _tables()
    r = RR.c1(items, scenes, 200)
    assert r["n"] == 6 and r["n_scenes"] == 4
    assert r["point"] == pytest.approx(19.0 - 22.5)          # medians of [5,12,18,20,20,22] and [10,15,20,25,30,40]
    assert r["removed_present_in_rows"] == []
    r3 = RR.c1(items, scenes, 200, ["s3"])
    assert r3["n"] == 4 and r3["n_scenes"] == 3 and r3["point"] == pytest.approx(15.0 - 17.5)
    assert r3["removed_present_in_rows"] == ["s3"]
    r9 = RR.c1(items, scenes, 200, ["s9"])                   # a scene that is not in the rows changes nothing
    assert r9["point"] == r["point"] and r9["n"] == 6 and r9["removed_present_in_rows"] == [] and r9["removed_requested"] == 1


def test_main_reproduces_the_published_primary_contrast(tmp_path):
    rows = REPO / "results" / "confirm" / "main"
    if not (rows / "rows_items.csv").exists() or not (rows / "summary.json").exists():
        pytest.skip("published rows not present")
    out = tmp_path / "o.json"
    ids = tmp_path / "ids.txt"
    ids.write_text("s991037\ns999999\n")
    assert RR.main(["--rows", str(rows), "--summary", str(rows / "summary.json"), "--remove", f"x={ids}", "--out", str(out)]) == 0
    d = json.loads(out.read_text())
    assert d["reproduces_published"] is True and d["published"]["n_scenes"] == 285
    assert d["removed"]["x"]["removed_present_in_rows"] == ["s991037"] and d["removed"]["x"]["n_scenes"] == 284


def test_reapcheck_shell_selftest():
    r = subprocess.run(["bash", str(REPO / "scripts" / "bouchet" / "reapcheck_selftest.sh")], capture_output=True, text=True, timeout=300)
    if r.returncode == 77:
        pytest.skip(r.stdout.strip())                          # jq / gawk not installed here: run it on the cluster login node
    assert r.returncode == 0 and r.stdout.strip().endswith("PASS"), r.stdout + r.stderr
