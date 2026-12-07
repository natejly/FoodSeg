"""Deliberate defects of pipeline/eval/c2_s18_adapt.py (one textual change each) against pipeline/tests/test_c2_s18_adapt.py; same layout as eval.c2_s18_mutants.
    PYTHONPATH=pipeline:. python3 -m eval.c2_s18_adapt_mutants --out results/s18/mutants_adapt.json"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE = REPO / "pipeline/eval/c2_s18_adapt.py"
TESTS = REPO / "pipeline/tests/test_c2_s18_adapt.py"
MUTANTS = [
    ("volume_from_the_replay", "vol_R0 is the replay's own v_stock instead of the published V_R0", '"object_id": "asset_id", "vol_R0": "V_R0"', '"object_id": "asset_id", "vol_R0": "v_stock"'),
    ("t2_volume_is_the_r0_volume", "vol_T2C1 is taken from V_R0", '"vol_T2C1": "V_T2_C1",\n             "mass_volume_ml"', '"vol_T2C1": "V_R0",\n             "mass_volume_ml"'),
    ("path_k_is_the_chains_calories", "kcal_K_T2C1 is the chain's own calories", '"kcal_K_T2C1": "kcal_K_T2_C1", "true_mass_g"', '"kcal_K_T2C1": "chain_kcal", "true_mass_g"'),
    ("name_from_the_truth", "the item's name is the true name column instead of the chain's name", '"name": "item_name", "kind": "kind", "gate_path": "gate_path", "object_id"', '"name": "true_name", "kind": "kind", "gate_path": "gate_path", "object_id"'),
    ("non_rows_dropped", "the kept items that are no row are dropped", "items = pd.concat([a, b], ignore_index=True)", "items = pd.concat([a], ignore_index=True)"),
    ("plate_total_without_missed_items", "the plate total counts the found items only", "total = scored_k.groupby(it[\"scene\"])", "total = scored_k[is_found].groupby(it[\"scene\"][is_found])"),
    ("plate_total_is_the_volume_total", "the plate total is the arm scorer's true_total (a volume)", 'plates = pd.DataFrame({"root": root, "scene": pl["scene"], "T": total.reindex(pl["scene"]).to_numpy(float),', 'plates = pd.DataFrame({"root": root, "scene": pl["scene"], "T": _numeric(pl["true_total"], "t").to_numpy(float),'),
    ("calorie_flag_inverted", "kcal_pop is inverted", '"kcal_pop": _numeric(pl["kcal_pop"], "kcal_pop").astype(int).to_numpy()', '"kcal_pop": 1 - _numeric(pl["kcal_pop"], "kcal_pop").astype(int).to_numpy()'),
    ("empty_object_id_accepted", "a found item without an object id passes", 'ANY_EMPTY_STOPS = ("scene", "gid", "row_item", "asset_id", ', 'ANY_EMPTY_STOPS = ("scene", "gid", "row_item", '),
    ("all_empty_column_accepted", "a column that is empty on every found item passes", "        if len(fd) and e.all():", "        if False:"),
    ("missing_column_ignored", "a missing column is not reported", "    if miss:\n        problems.append(", "    if False:\n        problems.append("),
    ("existing_output_accepted", "an existing output directory is accepted", '    if out.exists():\n        raise AdapterError(f"REFUSED: the output directory {out} exists")\n', ""),
    ("found_flag_ignored", "every scored item is taken as found", "    is_found = _numeric(it[\"found\"], \"found\") == 1", "    is_found = _numeric(it[\"found\"], \"found\") >= 0"),
]


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run_pytest(module, timeout=600):
    env = {**os.environ, "PYTHONPATH": f"{REPO / 'pipeline'}:{REPO}"}
    if module is not None:
        env["C2S18_ADAPT_MODULE"] = str(module)
    t0 = time.time()
    p = subprocess.run([sys.executable, "-m", "pytest", str(TESTS), "-x", "-q", "--tb=no", "-rf", "-p", "no:cacheprovider"], env=env, capture_output=True, text=True, timeout=timeout, cwd=REPO)
    return p.returncode, p.stdout, time.time() - t0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    src = MODULE.read_text()
    rc, out, sec = run_pytest(None)
    last = [l for l in out.splitlines() if re.search(r"\d+ passed", l)]
    base = {"rc": rc, "summary": last[-1] if last else out.strip()[-200:]}
    if rc != 0:
        print("the tests fail on the unmutated module:", base)
        return 1
    results = []
    with tempfile.TemporaryDirectory() as td:
        for mid, desc, old, new in MUTANTS:
            if src.count(old) != 1:
                results.append({"id": mid, "desc": desc, "rc": None, "caught": False, "invalid": True, "first_failure": f"the text to change occurs {src.count(old)} times", "seconds": 0.0})
                continue
            f = Path(td) / f"{mid}.py"
            f.write_text(src.replace(old, new))
            rc, out, sec = run_pytest(f)
            ff = [l.split(" - ")[0].replace("FAILED ", "").strip() for l in out.splitlines() if l.startswith("FAILED")]
            results.append({"id": mid, "desc": desc, "old": old, "new": new, "rc": rc, "caught": rc == 1, "invalid": rc not in (0, 1), "first_failure": (ff[0] if ff else ""), "seconds": round(sec, 1)})
            print(f"{mid}: rc={rc} {'CAUGHT' if rc == 1 else 'INVALID' if rc not in (0, 1) else 'MISSED'}", flush=True)
    rec = {"module": str(MODULE.relative_to(REPO)), "module_sha256": sha(MODULE), "tests": [str(TESTS.relative_to(REPO))], "tests_sha256": sha(TESTS), "baseline": base, "n_mutants": len(results),
           "n_caught": sum(r["caught"] for r in results), "missed": [r["id"] for r in results if not r["caught"] and not r["invalid"]], "undecided": [r["id"] for r in results if r["invalid"]], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"{rec['n_caught']} of {rec['n_mutants']} caught; missed {rec['missed']}; invalid {rec['undecided']}")
    return 0 if not rec["missed"] and not rec["undecided"] else 2


if __name__ == "__main__":
    sys.exit(main())
