#!/usr/bin/env python3
"""Stage K7b: gates of the batch command and of the freeze of version 2 (docs/KCAL_STAGE.md 8.5), and the meta block of gates_b.json (hashes of the code).

Run after k7_write_freeze_v2.py, from the worktree root, through the wrapper:   run_py.sh script results/par_kcal/scripts/k7_gate_batch_b.py
The command line under test is `python -m eval.par_kcal_v2 ...` (what `run_py.sh mod par_kcal_v2 ...` runs), called as a subprocess.
Gates:  GB1 `verify` passes; GB2 `price-csv --version 1` on the names and the true volumes of the 46 objects of G1 and G2 reproduces the masses (and the kcal) of
results/par_kcal/heldout/h1_objects.csv; GB3 `price-csv --version 2` with the frozen table gives, for the 243 objects of U2 and a list of decorated names, with and without an alias file, exactly
the numbers of `par_kcal_v2.price_v2` (every output field, floats compared after the csv round trip); GB4 the output is deterministic (two runs, the same bytes); GB5 version 1 is untouched
(`run_py.sh mod par_kcal_heldout verify` passes) and the four copied files equal the candidate files of stage K7a.
"""
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_v2 as V

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "par_kcal"
K7 = RES / "k7"
V2 = RES / "v2"
PKG = "ev" + "al"
SCRATCH = Path("/home/nate/data/foodseg_par/kcal/k7/batch")
TOL = 1e-9


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cli(module, *args):
    return subprocess.run([sys.executable, "-m", f"{PKG}.{module}", *args], cwd=ROOT, env=os.environ, capture_output=True, text=True)


def read(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows, cols):
    with open(p, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])


def scaled(a, b):
    return abs(a - b) / max(1.0, abs(b))


def main() -> int:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    g = {"what": "batch command and freeze of version 2"}
    # ---- GB1 verify
    r = cli("par_kcal_v2", "verify")
    g["GB1_verify"] = {"returncode": r.returncode, "output": (r.stdout + r.stderr).strip(), "pass": r.returncode == 0}
    # ---- GB2 version 1 on the 46 objects of G1 and G2
    h1 = [x for x in read(RES / "heldout" / "h1_objects.csv") if x["group"] in ("G1", "G2")]
    write(SCRATCH / "in_h1.csv", [{"id": x["id"], "group": x["group"], "name": x["name"], "volume_ml": x["volume_ml"]} for x in h1], ["id", "group", "name", "volume_ml"])
    r = cli("par_kcal_v2", "price-csv", "--version", "1", "--in", str(SCRATCH / "in_h1.csv"), "--out", str(SCRATCH / "out_h1_v1.csv"))
    out = read(SCRATCH / "out_h1_v1.csv") if r.returncode == 0 else []
    worst, n_cmp, bad_src, bad_pass = 0.0, 0, 0, 0
    for x, o in zip(h1, out):
        bad_pass += int(o["id"] != x["id"] or o["group"] != x["group"] or o["name"] != x["name"] or o["volume_ml"] != x["volume_ml"])
        bad_src += int(o["density_source"] != "shipped rule" or o["resolve_step"] != "")
        for mine, theirs in (("mass_g", "mass_fn"), ("shipped_mass_g", "mass_s"), ("kcal100_e0", "kcal100_e0"), ("kcal100_e1", "kcal100_e1"), ("kcal_e0", "kcal_e0"), ("kcal_e1", "kcal_e1")):
            if x[theirs] == "" and o[mine] == "":
                continue
            worst = max(worst, scaled(float(o[mine]), float(x[theirs])))
            n_cmp += 1
    g["GB2_version_1_reproduces_h1_objects"] = {"returncode": r.returncode, "stdout": r.stdout.strip(), "objects": len(h1), "rows_out": len(out), "values_compared": n_cmp, "largest_scaled_difference": worst,
                                               "rows_whose_pass_through_columns_changed": bad_pass, "rows_not_priced_by_the_shipped_rule_without_a_step": bad_src,
                                               "pass": bool(r.returncode == 0 and len(h1) == 46 == len(out) and worst <= TOL and bad_pass == 0 and bad_src == 0 and n_cmp > 0)}
    # ---- GB3 version 2 against price_v2 (with the frozen table, with and without aliases)
    objs = read(K7 / "a_objects.csv")
    extra = ["grilled chicken breast", "roasted sweet potato", "food", "green beans", "Bread Slice", "red bell pepper", "Meat on a stick", "sliced cucumber", "fried chicken"]
    rows = [{"id": o["id"], "name": o["name"], "volume_ml": o["volume_ml"], "note": "u2"} for o in objs] + [{"id": f"x{i}", "name": n, "volume_ml": "250", "note": "decorated"} for i, n in enumerate(extra)]
    write(SCRATCH / "in_v2.csv", rows, ["id", "name", "volume_ml", "note"])
    aliases = [("bread slice", "Yeast_bread"), ("meat on a stick", "Sausages")]
    write(SCRATCH / "aliases.csv", [{"alias": a, "row_name": b} for a, b in aliases], ["alias", "row_name"])
    table, hw = P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA), json.loads(V.V2_HALFWIDTHS_JSON.read_text())
    detail = {}
    for tag, args, al in (("without_aliases", [], None), ("with_aliases", ["--aliases", str(SCRATCH / "aliases.csv")], aliases)):
        r = cli("par_kcal_v2", "price-csv", "--version", "2", "--in", str(SCRATCH / "in_v2.csv"), "--out", str(SCRATCH / f"out_v2_{tag}.csv"), *args)
        out = read(SCRATCH / f"out_v2_{tag}.csv") if r.returncode == 0 else []
        mism, steps = 0, {}
        with H.heldout_guards_lifted(H.validate_freeze()):
            for row, o in zip(rows, out):
                ref = V.price_v2(row["name"], float(row["volume_ml"]), table, al, "dsh")
                lo, hi = P.range_for(ref["mass_g"], P.half_width_of(hw, "mass", ref["density_source"]))
                want = {"mass_g": ref["mass_g"], "density_g_ml": ref["density_g_ml"], "density_source": ref["density_source"], "row_category": ref["row_category"] or "", "row_n": ref["row_n"],
                        "resolve_step": ref["resolve_step"] or "", "shipped_kind": ref["shipped_kind"], "shipped_mass_g": ref["shipped_mass_g"], "kcal100_e0": ref["kcal100_e0"], "kcal_e0": ref["kcal_e0"],
                        "kcal100_e1": ref["kcal100_e1"], "kcal_e1": ref["kcal_e1"], "mass_lo": lo, "mass_hi": hi, "version": V.v2_label()}
                for k, v in want.items():
                    got = o[k]
                    if isinstance(v, float):
                        mism += int(got == "" or float(got) != v)
                    elif v is None:
                        mism += int(got != "")
                    elif isinstance(v, int):
                        mism += int(got != str(v))
                    else:
                        mism += int(got != v)
                steps[o["resolve_step"] or "none"] = steps.get(o["resolve_step"] or "none", 0) + 1
                mism += int(o["id"] != row["id"] or o["note"] != row["note"])
        detail[tag] = {"returncode": r.returncode, "rows": len(out), "expected_rows": len(rows), "field_mismatches": mism, "resolve_steps": steps, "stdout": r.stdout.strip()}
    tr = V.resolve_trace("Meat on a stick", table, aliases)                  # the second alias points at a row of another kind: the guard blocks it
    trb = V.resolve_trace("Bread Slice", table, aliases)
    alias_info = {"Bread_Slice_step": trb["step"], "Meat_on_a_stick": {"step": tr["step"], "blocked_by_the_guard": tr["blocked"], "kind_of_the_name": tr["kind"], "kind_of_the_row_name": tr["row_kind"]}}
    ok3 = bool(all(d["returncode"] == 0 and d["rows"] == d["expected_rows"] and d["field_mismatches"] == 0 for d in detail.values())
               and detail["with_aliases"]["resolve_steps"].get("b", 0) == 1 and detail["without_aliases"]["resolve_steps"].get("b", 0) == 0
               and trb["step"] == "b" and tr["step"] is None and tr["blocked"])
    g["GB3_version_2_reproduces_price_v2"] = {**detail, "steps_in_force": list(V.STEPS_IN_FORCE), "alias_cases": alias_info, "pass": ok3}
    # ---- the example of section 8.5 (files kept in results/par_kcal/k7/, quoted by the section)
    ex_rows = [{"id": "e1", "name": "Bread Slice", "volume_ml": "180"}, {"id": "e2", "name": "green beans", "volume_ml": "300"}, {"id": "e3", "name": "grilled chicken breast", "volume_ml": "250"},
               {"id": "e4", "name": "food", "volume_ml": "150"}]
    write(K7 / "b_batch_example_in.csv", ex_rows, ["id", "name", "volume_ml"])
    write(K7 / "b_batch_example_aliases.csv", [{"alias": "bread slice", "row_name": "Yeast_bread"}], ["alias", "row_name"])
    e2 = cli("par_kcal_v2", "price-csv", "--version", "2", "--in", str(K7 / "b_batch_example_in.csv"), "--aliases", str(K7 / "b_batch_example_aliases.csv"), "--out", str(K7 / "b_batch_example_out_v2.csv"))
    e1 = cli("par_kcal_v2", "price-csv", "--version", "1", "--in", str(K7 / "b_batch_example_in.csv"), "--out", str(K7 / "b_batch_example_out_v1.csv"))
    o2, o1 = (read(K7 / "b_batch_example_out_v2.csv") if e2.returncode == 0 else []), (read(K7 / "b_batch_example_out_v1.csv") if e1.returncode == 0 else [])
    g["GB3b_example"] = {"version_2_steps": [x["resolve_step"] for x in o2], "version_1_steps": [x["resolve_step"] for x in o1], "version_2_stdout": e2.stdout.strip(), "version_1_stdout": e1.stdout.strip(),
                         "pass": bool(e1.returncode == 0 and e2.returncode == 0 and [x["resolve_step"] for x in o2] == ["b", "a", "", ""] and [x["resolve_step"] for x in o1] == ["", "", "", ""])}
    # ---- GB4 deterministic
    r2 = cli("par_kcal_v2", "price-csv", "--version", "2", "--in", str(SCRATCH / "in_v2.csv"), "--out", str(SCRATCH / "out_v2_again.csv"))
    r3 = cli("par_kcal_v2", "price-csv", "--version", "1", "--in", str(SCRATCH / "in_h1.csv"), "--out", str(SCRATCH / "out_h1_v1_again.csv"))
    g["GB4_deterministic"] = {"version_2_same_bytes": sha(SCRATCH / "out_v2_without_aliases.csv") == sha(SCRATCH / "out_v2_again.csv"),
                              "version_1_same_bytes": sha(SCRATCH / "out_h1_v1.csv") == sha(SCRATCH / "out_h1_v1_again.csv"), "returncodes": [r2.returncode, r3.returncode]}
    g["GB4_deterministic"]["pass"] = bool(all(g["GB4_deterministic"][k] for k in ("version_2_same_bytes", "version_1_same_bytes")) and r2.returncode == 0 and r3.returncode == 0)
    # ---- GB5 version 1 untouched, the copies equal the candidate
    rv = cli("par_kcal_heldout", "verify")
    cand = RES / "v2_candidate"
    same = {n: sha(V2 / n) == sha(cand / n) for n in ("table.json", "table.sha256.txt", "halfwidths.json", "resid_true_volume.csv")}
    g["GB5_version_1_untouched_and_copies_equal_the_candidate"] = {"par_kcal_heldout_verify_returncode": rv.returncode, "output_last_line": (rv.stdout + rv.stderr).strip().splitlines()[-1] if (rv.stdout + rv.stderr).strip() else "",
                                                                  "copies_equal_the_candidate_files": same, "pass": bool(rv.returncode == 0 and all(same.values()))}
    g["pass"] = bool(all(v["pass"] for v in g.values() if isinstance(v, dict) and "pass" in v))
    # ---- meta: hashes of the code that produced the files of this stage
    names = [f"pipeline/{PKG}/par_kcal_v2.py", "pipeline/tests/test_par_kcal_v2.py"] + [f"results/par_kcal/scripts/{n}" for n in ("k7_names_b.py", "k7_common_b.py", "k7_run_b.py", "k7_tables_b.py", "k7_indep_b.py",
                                                                                                                       "k7_write_freeze_v2.py", "k7_gate_batch_b.py")]
    pth = K7 / "gates_b.json"
    allg = json.loads(pth.read_text()) if pth.exists() else {}
    allg["batch"] = g
    allg["meta"] = {"sha256": {n.split("/")[-1]: sha(ROOT / n) for n in names}, "freeze_v2_json_sha256": sha(V2 / "FREEZE_V2.json")}
    allg["all_pass"] = bool(all(allg[k].get("pass") for k in ("names", "lines", "batch") if k in allg) and all(k in allg for k in ("names", "lines", "batch")))
    pth.write_text(H.jdump(allg))
    print({k: v["pass"] for k, v in g.items() if isinstance(v, dict) and "pass" in v}, "all", g["pass"], "| gates_b.json all_pass", allg["all_pass"])
    return 0 if g["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
