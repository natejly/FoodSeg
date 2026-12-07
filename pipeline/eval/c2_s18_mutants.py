"""Deliberate defects of pipeline/eval/c2_s18.py: each one is a single textual change of the module, run against pipeline/tests/test_c2_s18.py (the tests load the module from the path
in C2S18_MODULE).  A defect is CAUGHT when the tests fail on it; one that does not import is `invalid`; one that the tests do not fail on is `missed`.
    PYTHONPATH=pipeline:. python3 -m eval.c2_s18_mutants --out results/s18/mutants.json
The record has the layout of results/fullplates/kcal/mutants_kcal.json."""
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
MODULE = REPO / "pipeline/eval/c2_s18.py"
TESTS = REPO / "pipeline/tests/test_c2_s18.py"

MUTANTS = [
    ("mass_volume_fed", "the stored mass volume is fed to the line instead of the reported volume", '    col = VOL_COL[volume]\n', '    col = "mass_volume_ml"\n'),
    ("ml_for_l", "the volume is fed in litres (divided by 1000) instead of millilitres", '    return repr(v) if math.isfinite(v) else ""', '    return repr(v / 1000.0) if math.isfinite(v) else ""'),
    ("name_of_the_wrong_item", "the names are shifted by one row against the volumes", 'zip(found["row_id"], found["name"], found[col], found["object_id"])', 'zip(found["row_id"], list(found["name"][1:]) + list(found["name"][:1]), found[col], found["object_id"])'),
    ("unpriced_dropped", "rows the command does not price are dropped from the item read-outs instead of counting as mass 0 and calories 0", "m = pop & smask\n", 'm = pop & smask & pr["priced"].to_numpy(bool)\n'),
    ("unpriced_nan", "rows the command does not price carry NaN instead of mass 0 and calories 0", '"mass": np.where(priced, mass, 0.0), "kcal": np.where(priced & np.isfinite(kcal), kcal, 0.0),', '"mass": np.where(priced, mass, np.nan), "kcal": np.where(priced & np.isfinite(kcal), kcal, np.nan),'),
    ("items_as_clusters", "items instead of scenes are the bootstrap clusters of the item read-outs", "                lab = scene[m]\n", "                lab = np.flatnonzero(m).astype(str)\n"),
    ("stratum_on_the_name", "the stratum is taken from the first object of the same category instead of the item's own object", '    if len(out) != len(found) or out["stratum"].isna().any():', '    out["stratum"] = out["category"].map(idt.drop_duplicates("category").set_index("category")["stratum"])\n    if len(out) != len(found) or out["stratum"].isna().any():'),
    ("wrong_pack_constant", "the pack hash of the item is changed in its last digit", 'PACK_SHA256 = "99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878eb"', 'PACK_SHA256 = "99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878ec"'),
    ("wrong_pack_in_the_command", "the loo command is given the dry pack instead of the frozen pack", '            cmd += ["--pack", str(par_root / PACK_REL)]', '            cmd += ["--pack", str(par_root / "results/par_kcal/lines/pack_dry_243.json")]'),
    ("suspect_left_in", "items flagged mass_suspect stay in the item read-outs", '    return carry & ~(found["mass_suspect"].to_numpy(float) > 0.5)', '    return carry'),
    ("volume_arms_swapped", "the volume of R0 and the volume of T2(C1) are swapped", 'VOL_COL = {"R0": "vol_R0", "T2C1": "vol_T2C1"}', 'VOL_COL = {"R0": "vol_T2C1", "T2C1": "vol_R0"}'),
    ('identity_includes_plane', 'the wiring identity covers the plane path too', '& (found["gate_path"].to_numpy() == "carve") & (stored != "topping")\n    if name_kinds is not None:', '& (stored != "topping")\n    if name_kinds is not None:'),
    ("identity_tolerance_loose", "the wiring identity tolerance is 1e-3 instead of 1e-6", "WIRING_RTOL = 1e-6", "WIRING_RTOL = 1e-3"),
    ("identity_vacuous_pass", "an empty population of the wiring identity passes", '"ok": bool(pop.any() and not bad.any())', '"ok": bool(not bad.any())'),
    ("loo_suffix_substring", "the loo suffix gate accepts any rule that names a table without an object", 'str(r).endswith("|table:without:" + str(o))', '("table:without:" in str(r))'),
    ("plate_drops_kept_non_rows", "kept items that are no row are dropped from the plate's sum", "        P = np.bincount(kidx, weights=vals, minlength=n)\n", '        P = np.bincount(kidx, weights=vals * (items["is_row"].to_numpy(float) == 1), minlength=n)\n'),
    ("plate_line_not_applied", "the plate keeps path K for the found items instead of the line's calories", "                v[pos[apply]] = pk[apply]\n", "                v[pos[apply]] = kfull[vol][pos[apply]]\n"),
    ("plate_ignores_kcal_pop", "the plate read-out ignores the calorie population flag", '    popm = (plates["kcal_pop"].to_numpy(float) == 1) & np.isfinite(T) & (T > 0)\n', "    popm = np.isfinite(T) & (T > 0)\n"),
    ("pairing_reversed", "the paired difference is comparator minus line", "        d = FS.boot2(line_arr, arr, lab, np.median, B)\n", "        d = FS.boot2(arr, line_arr, lab, np.median, B)\n"),
    ("cells_swapped", "the table-row cell and the shipped-rule cell are swapped", 'out.append(f"{gp}|row" if st == "row" else f"{gp}|shipped rule" if st == "shipped rule" else "not priced")', 'out.append(f"{gp}|shipped rule" if st == "row" else f"{gp}|row" if st == "shipped rule" else "not priced")'),
    ("mean_for_median", "the point estimate of the line is a mean", "    p, lo, hi = FS.boot1(line_arr, lab, np.median, B)\n", "    p, lo, hi = FS.boot1(line_arr, lab, np.mean, B)\n"),
    ("cpg_tolerance_loose", "the calories-per-gram tolerance is 1e-2 instead of 1e-9", "CPG_RTOL = 1e-9", "CPG_RTOL = 1e-2"),
    ("cpg_tolerance_earlier", "the calories-per-gram tolerance is the earlier 1e-6 instead of the decided 1e-9", "CPG_RTOL = 1e-9", "CPG_RTOL = 1e-6"),
    ("rule_row_keyed_by_table_key", "the row of a rule is looked up by the table's key instead of the name the rule prints", 'out[name] = row["category"]', 'out[key] = row["category"]'),
    ("kind_count_ii_swapped", "count (ii) of the kind diagnostics tests the wrong direction", "    ratio_bad = carve & ((is128 & ~single) | (is1 & single))\n", "    ratio_bad = carve & ((is128 & single) | (is1 & ~single))\n"),
    ("readouts_without_gates", "the read-outs do not require that the gates passed", '    if not rec.get("passed"):\n        raise GateError("gates.json says the gates did not pass")\n', '    if False:\n        raise GateError("gates.json says the gates did not pass")\n'),
    ("tally_stratum_wrong", "the tally by stratum counts every item in the first stratum", '                counts[stratum][b] += 1\n', '                counts[strata_list[1]][b] += 1\n'),
    ("cpg_cells_not_split", "the calories-per-gram counts of every cell are those of all items", "                rows.append({\"line\": line, \"volume\": vol, \"subset\": sname, \"n_found\": int(smask.sum()),", "                smask = np.ones(len(found), bool)\n                rows.append({\"line\": line, \"volume\": vol, \"subset\": sname, \"n_found\": int(smask.sum()),"),
    ("category_not_compared", "the tally calls every row a row of the true category", "b = BUCKETS[0] if row_cat[line][rn] == cat else BUCKETS[1]", "b = BUCKETS[0]"),
    ('gate_without_kind_condition', 'the wiring gate that stops the run has no kind condition', '        gate = wiring_identity(found, pr0, name_kinds)\n', '        gate = wiring_identity(found, pr0)\n'),
    ('kind_condition_inverted', 'the kind condition keeps the items whose two kinds DIFFER', '        pop = pop & (stored == np.asarray(name_kinds, object))\n', '        pop = pop & (stored != np.asarray(name_kinds, object))\n'),
    ('identity_includes_topping', 'the wiring identity covers the topping kind too', '& (found["gate_path"].to_numpy() == "carve") & (stored != "topping")\n    if name_kinds is not None:', '& (found["gate_path"].to_numpy() == "carve")\n    if name_kinds is not None:'),
    ('left_out_items_not_listed', 'the items left out because the two kinds differ are not listed', '"left_out_by_kind": left, ', '"left_out_by_kind": [], '),
    ('existing_gates_directory_accepted', 'the gates command accepts an existing output directory', '    _refuse_existing(out, "the output directory")\n    out.mkdir(parents=True)\n', '    out.mkdir(parents=True, exist_ok=True)\n'),
    ('existing_readout_directory_accepted', 'the read-outs are written into an existing directory', '    _refuse_existing(out, "the read-out directory")\n', ''),
    ('readout_directory_made_before_the_checks', 'the read-out directory is made before the refusals are checked', '    gp = g / "gates.json"\n', '    out.mkdir(parents=True)\n    gp = g / "gates.json"\n'),
    ('readouts_skip_priced_files_hash', "the read-outs do not check the priced files against the gates' record", '        if sha256_file(g / name) != sha:\n', '        if False:\n'),
    ('readouts_skip_module_hash', 'the read-outs do not check that the gates ran with this script', '    if rec["module_sha256"] != module_sha256():\n', '    if False:\n'),
    ('readouts_skip_input_hash', "the read-outs do not check the input files against the gates' record", '        if rec[key] != sha256_file(p):\n', '        if False:\n'),
    ('cpg_tolerance_absolute', "the calories-per-gram tolerance is absolute (1e-9) instead of relative to the chain's value", 'CPG_RTOL * np.abs(cc)', 'CPG_RTOL * 1.0'),
    ('cpg_denominator_chain_kcal', "the calories-per-gram tolerance is relative to the chain's calories instead of its calories per gram", 'CPG_RTOL * np.abs(cc)', 'CPG_RTOL * np.abs(kc)'),
    ('wiring_failure_exit_code_is_the_ordinary_stop', 'a failed wiring gate exits with the code of any other stop', '        return EXIT_WIRING\n', '        return EXIT_STOPPED\n'),
    ('wiring_failure_record_does_not_say_so', 'the record of a failed wiring gate does not say that nothing of S18 was computed', 'rec["verdict"] = WIRING_FAILED_TEXT if isinstance(e, WiringGateError) else f"STOPPED: {e}; the script computed nothing of S18"', 'rec["verdict"] = f"STOPPED: {e}"'),
    ('wiring_gate_failure_does_not_stop', 'a failed wiring gate does not stop the run', '    if not wiring_ok:\n        raise WiringGateError(', '    if False:\n        raise WiringGateError('),
]


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_pytest(module: Path | None, timeout: int = 900) -> tuple[int, str, float]:
    env = {**os.environ, "PYTHONPATH": f"{REPO / 'pipeline'}:{REPO}"}
    if module is not None:
        env["C2S18_MODULE"] = str(module)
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
                results.append({"id": mid, "desc": desc, "old": old, "new": new, "rc": None, "caught": False, "invalid": True, "first_failure": f"the text to change occurs {src.count(old)} times", "seconds": 0.0})
                continue
            f = Path(td) / f"{mid}.py"
            f.write_text(src.replace(old, new))
            rc, out, sec = run_pytest(f)
            ff = [l.split(" - ")[0].replace("FAILED ", "").strip() for l in out.splitlines() if l.startswith("FAILED")]
            results.append({"id": mid, "desc": desc, "old": old, "new": new, "rc": rc, "caught": rc == 1, "invalid": rc not in (0, 1), "first_failure": (ff[0] if ff else ("does not import or collect" if rc not in (0, 1) else "")), "seconds": round(sec, 1)})
            print(f"{mid}: rc={rc} {'CAUGHT' if rc == 1 else 'INVALID' if rc not in (0, 1) else 'MISSED'} ({sec:.1f} s)", flush=True)
    rec = {"module": str(MODULE.relative_to(REPO)), "module_sha256": sha(MODULE), "tests": [str(TESTS.relative_to(REPO))], "tests_sha256": sha(TESTS), "baseline": base,
           "n_mutants": len(results), "n_caught": sum(r["caught"] for r in results), "missed": [r["id"] for r in results if not r["caught"] and not r["invalid"]],
           "undecided": [r["id"] for r in results if r["invalid"]], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"{rec['n_caught']} of {rec['n_mutants']} caught; missed {rec['missed']}; invalid {rec['undecided']}")
    return 0 if not rec["missed"] and not rec["undecided"] else 2


if __name__ == "__main__":
    sys.exit(main())
