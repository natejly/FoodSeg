"""voldial_test_gates: the gates of the hand-off (`/home/nate/data/foodseg_main/voldial/STATUS_test.md`, step 2) before the one TEST scoring of amendment A7, written down as a small JSON (counts, hashes and cell metadata only: no volume, no item row).

    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_gates --collect-dir $V/collect --out-dir $V/out --repo . --out results/voldial/test/gates_before_scoring.json

What is read: the two collector reports `tst_gt_report.json` and `tst_sam_report.json` (counts), the DONE markers of the two batches, `tst_gt_scenes.csv` / `tst_sam_scenes.csv` (one row per cell; metadata columns only: celltag, scene, capture, sensor, rung, masks, knob, gate_used, fingerprint_ok, commit, harness, frozen_sha256),
`results/voldial/test/inputs/inputs_check.json`, `results/voldial/frozen.json` and its blob in the freeze commit, the scorer module and the recorded module hash in `results/voldial/test/mutants.json`.  The items files are only hashed (sha256 of the bytes), and for the chain's masks the unscored rows are counted (columns scored, n_gt, scene) so that the record shows they are the files of
`results/voldial/test/meta.json`.  Exit 1 if a gate fails.  The first run of these checks was made by the scoring worker on 2026-12-05 at 08:52 CST, before the scorer ran; this file repeats them on the unchanged files and says when it did.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd

FREEZE = "9885bb870469e8c07cf56f105cdae70492c11be9"
EXPECT = {"tst_gt": dict(cells=504, per_scene=18, tags=18), "tst_sam": dict(cells=168, per_scene=6, tags=6)}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(repo: Path, *a: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True).stdout


def batch(name: str, collect: Path, out: Path, inputs_check: dict, frozen_sha: str) -> dict:
    ex = EXPECT[name]
    rep = json.loads((collect / f"{name}_report.json").read_text())
    done = sorted(f.name for f in (out / name).iterdir() if f.name.startswith(("DONE", "INCOMPLETE")))
    marker = (out / name / done[0]).read_text().strip() if done else None
    sc = pd.read_csv(collect / f"{name}_scenes.csv", usecols=["celltag", "scene", "capture", "sensor", "rung", "masks", "knob", "fingerprint_ok", "commit", "harness", "frozen_sha256", "gate_used"])
    per_scene = sc.groupby("scene").size()
    f = inputs_check["files"][name]
    r = {
        "cells_in_inputs_check": f["cells"], "scenes_in_inputs_check": f["scenes"], "categories_in_inputs_check": f["categories"],
        "done_markers": done, "done_marker_text": marker,
        "n_error_cells": rep["n_error_cells"], "missing_cells": len(rep["missing_cells"]), "error_groups": len(rep["error_groups"]), "test_rows_dropped": rep["test_rows_dropped"],
        "unjoined_scenes": len(rep["unjoined_scenes"]), "split_mismatch_rows": rep["split_mismatch_rows"], "forbidden": len(rep["forbidden"]),
        "celltags": len(rep["celltags"]), "group_cells": len(rep["group_cells"]),
        "celltags_all_ok_28_error_0": all(v == {"ok": 28, "error": 0} for v in rep["celltags"].values()),
        "n_items_collected": rep["n_items"], "n_items_scored": rep["n_scored"],
        "scenes_csv_rows": int(len(sc)), "scenes": int(sc.scene.nunique()), "cells_per_scene_min": int(per_scene.min()), "cells_per_scene_max": int(per_scene.max()),
        "frozen_sha256_values": sorted(map(str, sc.frozen_sha256.unique())), "commit_values": sorted(map(str, sc.commit.unique())), "harness_values": sorted(map(str, sc.harness.unique())),
        "knob_values": sorted(map(str, sc.knob.unique())), "fingerprint_ok_values": sorted(map(str, sc.fingerprint_ok.unique())),
        "gate_used_by_capture": {str(c): {str(k): int(v) for k, v in g.gate_used.value_counts().items()} for c, g in sc.groupby("capture")},
        "capture_values": sorted(map(str, sc.capture.unique())), "sensor_values": sorted(map(str, sc.sensor.unique())), "rung_values": sorted(map(str, sc.rung.unique())), "masks_values": sorted(map(str, sc.masks.unique())),
    }
    if name == "tst_sam":      # counts only: the unscored rows of the chain's masks (columns scored, n_gt, scene)
        it = pd.read_csv(collect / f"{name}_items.csv", usecols=["scene", "scored", "n_gt"])
        un = it[~it.scored.astype(bool)]
        r["sam_unscored_rows"] = {"rows": int(len(un)), "n_gt_values": sorted(int(v) for v in un.n_gt.unique()), "scenes": int(un.scene.nunique()), "scored_rows_with_n_gt_not_1": int(((it.scored.astype(bool)) & (it.n_gt != 1)).sum())}
    r["checks"] = {
        "n_error_cells == 0": r["n_error_cells"] == 0, "missing_cells == 0": r["missing_cells"] == 0, "error_groups == 0": r["error_groups"] == 0, "test_rows_dropped == 0": r["test_rows_dropped"] == 0,
        "unjoined_scenes == 0": r["unjoined_scenes"] == 0, "split_mismatch_rows == 0": r["split_mismatch_rows"] == 0, "forbidden == 0": r["forbidden"] == 0,
        f"celltags == {ex['tags']} and group_cells == {ex['tags']}": r["celltags"] == ex["tags"] and r["group_cells"] == ex["tags"],
        "every celltag 28 ok 0 error": r["celltags_all_ok_28_error_0"],
        f"cells == {ex['cells']} (scenes.csv rows and inputs_check.json)": r["scenes_csv_rows"] == ex["cells"] == r["cells_in_inputs_check"],
        "28 scenes in 11 categories (inputs_check.json)": r["scenes"] == 28 == r["scenes_in_inputs_check"] and r["categories_in_inputs_check"] == 11,
        f"{ex['per_scene']} cells in every scene": r["cells_per_scene_min"] == r["cells_per_scene_max"] == ex["per_scene"],
        "frozen_sha256 of every cell is the frozen file's": r["frozen_sha256_values"] == [frozen_sha], "commit 387daffa in every cell": r["commit_values"] == ["387daffa"],
        "harness voldial-1 in every cell": r["harness_values"] == ["voldial-1"], "knob stock in every cell": r["knob_values"] == ["stock"], "fingerprint_ok True in every cell": r["fingerprint_ok_values"] == ["True"],
        "DONE marker holds the same counts": marker == f"DONE cells={ex['cells']} ok={ex['cells']} error=0 missing=0",
    }
    r["pass"] = all(r["checks"].values())
    return r


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--collect-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True, help="the directory holding out/tst_gt and out/tst_sam (DONE markers)")
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    repo = a.repo
    fz = repo / "results/voldial/frozen.json"
    blob = git(repo, "show", f"{FREEZE}:results/voldial/frozen.json")
    frozen_sha = sha256(fz)
    mod = repo / "pipeline/eval/voldial_test.py"
    rec = json.loads((repo / "results/voldial/test/mutants.json").read_text())
    ic = json.loads((repo / "results/voldial/test/inputs/inputs_check.json").read_text())
    meta = json.loads((repo / "results/voldial/test/meta.json").read_text())
    res = {
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " CST",
        "note": "The first run of these checks was made by the scoring worker on 2026-12-05 at 08:52 CST, before the scorer ran. This file repeats them on the unchanged collected files after the scoring (the items files have the sha256 of results/voldial/test/meta.json); counts, hashes and cell metadata only.",
        "freeze_commit": FREEZE,
        "frozen": {"file": "results/voldial/frozen.json", "sha256": frozen_sha, "sha256_of_blob_in_freeze_commit": hashlib.sha256(blob).hexdigest(),
                   "git_diff_bytes_against_freeze_commit": len(git(repo, "diff", FREEZE, "--", "results/voldial/frozen.json")), "byte_identical": fz.read_bytes() == blob},
        "scorer": {"module": "pipeline/eval/voldial_test.py", "sha256": sha256(mod), "sha256_recorded_in_mutants_json": rec["module_sha256"],
                   "equal": sha256(mod) == rec["module_sha256"], "git_diff_bytes_against_HEAD": len(git(repo, "diff", "HEAD", "--", "pipeline/eval/voldial_test.py", "pipeline/tools/voldial_test_run.py"))},
        "inputs_check": {k: ic[k] for k in ("test_scenes", "test_categories", "tst_cells_total", "no_dev_scene_in_a_test_file", "no_test_scene_in_a_dev_file", "ok")},
        "batches": {n: batch(n, a.collect_dir, a.out_dir, ic, frozen_sha) for n in EXPECT},
        "items_files_have_the_sha256_of_meta_json": {"tst_gt": sha256(a.collect_dir / "tst_gt_items.csv") == meta["items_sha256"], "tst_sam": sha256(a.collect_dir / "tst_sam_items.csv") == meta["sam_items_sha256"]},
    }
    res["all_pass"] = bool(res["frozen"]["byte_identical"] and res["frozen"]["sha256"].startswith("216ba49195b1") and res["scorer"]["equal"] and res["scorer"]["git_diff_bytes_against_HEAD"] == 0
                           and res["inputs_check"]["ok"] and all(b["pass"] for b in res["batches"].values()) and all(res["items_files_have_the_sha256_of_meta_json"].values()))
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({"all_pass": res["all_pass"], "frozen_identical": res["frozen"]["byte_identical"], "scorer_equal": res["scorer"]["equal"], "batches": {n: b["pass"] for n, b in res["batches"].items()},
                      "items_files_unchanged": res["items_files_have_the_sha256_of_meta_json"]}))
    raise SystemExit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
