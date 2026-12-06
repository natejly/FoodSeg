"""PAR/kcal stage K8b: independent check of the session read-out tool's version-2 lines (F2) and of its A9 lines (--arm-file).  Standard library only; run with
`run_py.sh scripti results/par_kcal/scripts/k8_indep_b.py [--dir DIR]`.

It does not import the tool or any module of the pipeline.  It loads the standard-library check of stage K8 (results/par_kcal/scripts/k8_indep.py, by path) for everything that
check already recomputes (every mass, error, kcal, cell, paired line, item error, read-out D, range item, share and printed table number of the lines S, F1, F2 and the chain's own
value), and adds:
  * version 2 as frozen: every sha256 listed in results/par_kcal/v2/FREEZE_V2.json against the disk; the sha256 of FREEZE_V2.json and of the F2 table recorded in run.json;
    the name resolution of every F2 line written again (the frozen normaliser, step (a) equality of the normalised names, step (b) the alias map built again from the sheet that run.json
    names, no other step), the row, its category and n, the source (row or shipped rule); the guard of A4 item 6 is checked where the file holds both kinds (the kind of the name is
    `shipped_kind` of the line, the kind of the row's own name is `shipped_kind` of a line priced with that name; the kinds themselves come from the frozen pipeline and are not recomputed);
  * the alias map recorded in run.json (`info.alias_map_from_sheet`) against the one built again;
  * the version-2 ranges: the half-width of every D range item from halfwidths.json by the item's source, and the convolved half-width at E3 (the ceil((N + 1) x 0.8)-th smallest of |l + r|,
    l = the blend's development volume errors of the frozen vol_logerr_dev.csv, r = the mass-ok residuals of results/par_kcal/v2/resid_true_volume.csv), and the half-width of every E3 range item;
  * the arm file (A9): when run.json names one, the join is done again from three_volumes.csv, the sheet and the arm file: the rows of the arms e1s to e4s (keys, volumes, names) and the
    counts that run.json records about the join.
Prints the number of checks and of mismatches; exit status 0 only when there is no mismatch.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def _load_k8():
    spec = importlib.util.spec_from_file_location("k8_indep", HERE / "k8_indep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


K = _load_k8()
A9_COLS = {"e1s": "e1s_ml", "e2s": "e2s_ml", "e3s": "e3s_ml", "e4s": "e4s_ml"}


# ============================================================ the frozen normaliser, written again ==================================================
def sing(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith(("oes", "ches", "shes", "sses")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us")):
        return w[:-1]
    return w


def norm(s):
    s = s.lower().replace("_", " ").replace("-", " ")
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(sing(w) for w in s.split())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def truthy(x):
    return str(x).strip().lower() in ("true", "1", "yes", "y", "t")


def read_sheet_foods(path):
    """[(item_id, food_name, [aliases])] of the FOOD items of an items sheet (a `#` line is a comment)."""
    out = []
    for r in K.read_csv(path):
        r = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if r.get("kind", "food") == "food":
            out.append((r["item_id"], r.get("food_name", ""), [a.strip() for a in r.get("name_aliases", "").split(";") if a.strip()]))
    return out


def alias_map_again(foods):
    """normalised alias -> normalised food name; an alias with an empty normalised form, one that normalises to its own food name, and one that two foods claim differently are left out."""
    owners = {}
    for _, fname, aliases in foods:
        nf = norm(fname) if fname else ""
        for a in aliases:
            na = norm(a)
            if na and nf and na != nf:
                owners.setdefault(na, set()).add(nf)
    return {na: next(iter(v)) for na, v in owners.items() if len(v) == 1}


# ============================================================ version 2 =============================================================================
def check_freeze_v2(run, v2dir):
    rec = json.loads((v2dir / "FREEZE_V2.json").read_text())
    for rel, want in sorted(rec["files"].items()):
        K.check(f"FREEZE_V2.json {rel}", sha(ROOT / rel), want)
    K.check("steps in force", rec["steps_in_force"], ["a", "b"])
    vr = run["version2"]
    K.check("run.json freeze_file_sha256", vr["freeze_file_sha256"], sha(v2dir / "FREEZE_V2.json"))
    K.check("run.json steps_in_force", vr["steps_in_force"], rec["steps_in_force"])
    f2 = [f for f in run["functions"] if f["label"] == "F2"][0]
    K.check("run.json F2 table sha256", f2["table_sha256"], sha(v2dir / "table.json"))
    K.check("run.json F2 half-widths sha256", f2["halfwidths_sha256"], sha(v2dir / "halfwidths.json"))
    K.check("run.json F2 residuals sha256", f2["residuals_sha256"], sha(v2dir / "resid_true_volume.csv"))
    return len(rec["files"])


def check_resolution(rows_raw, table2, amap, info_map):
    """Steps (a) and (b) of every F2 line written again.  Returns counts."""
    trows = table2["rows"]
    kind_of_name = {}
    for r in rows_raw:
        kind_of_name[r["name"]] = r["shipped_kind"]
    cnt = {"a": 0, "b": 0, "none": 0, "guard_blocked_checked": 0, "guard_unverifiable": 0}
    for k, r in enumerate(rows_raw):
        key = norm(r["name"])
        want_step, want_row = "", None
        if key in trows:
            want_step, want_row = "a", trows[key]
        else:
            target = amap.get(key)
            if target is not None and target in trows:
                cand = trows[target]
                krow = kind_of_name.get(cand["name"])
                if krow is None:
                    cnt["guard_unverifiable"] += 1
                    want_step, want_row = (r["resolve_step_F2"], cand if r["resolve_step_F2"] == "b" else None)       # kinds of the row's own name are not in the file: the decision is not checked
                elif krow == r["shipped_kind"]:
                    want_step, want_row = "b", cand
                else:
                    cnt["guard_blocked_checked"] += 1
        cnt[want_step or "none"] += 1
        K.check(f"row {k} F2 resolve_step", r["resolve_step_F2"], want_step)
        K.check(f"row {k} F2 row_name", r["row_name_F2"], want_row["name"] if want_row else "")
        K.check(f"row {k} F2 source", r["source_F2"], "row" if want_row else "shipped rule")
        if want_row:
            K.check(f"row {k} F2 row_category", r["row_category_F2"], want_row["category"])
            K.check(f"row {k} F2 row_n", K.fl(r["row_n_F2"]), float(want_row["n"]))
        else:
            K.check(f"row {k} F2 row_category empty", (r["row_category_F2"], r["row_n_F2"]), ("", ""))
    K.check("alias map of run.json = the alias map built again", {norm(a): norm(f) for a, f in info_map.items()}, amap)
    return cnt


def check_f2_ranges(d, run, rows_raw, v2dir, volerr_path, circular):
    hw = json.loads((v2dir / "halfwidths.json").read_text())["half_widths"]
    conv = run["range_convolution"]
    resid_rows = K.read_csv(v2dir / "resid_true_volume.csv")
    volerr = [K.fl(r["ln_ratio"]) for r in K.read_csv(volerr_path) if r["arm"] == "C1" and r["sensor"] == conv["sensor"] and r["masks"] == conv["masks"]]
    h_e3 = {}
    for source in ("row", "shipped rule"):
        col = hw[f"mass|{source}"]["residual_column"]
        R = [K.fl(r[col]) for r in resid_rows if r.get(col) not in ("", None) and int(float(r["mass_ok"])) == 1]            # the population rule of the residual file: mass columns = mass-ok objects
        h_e3[source] = K.conv_halfwidth(volerr, R)
        K.check(f"F2 convolved half-width {source}", conv["half_widths"].get(f"F2|{source}"), h_e3[source])
    ritems = [r for r in K.read_csv(d / "range_items.csv") if r["function"] == "F2"]
    if not circular:
        dsrc = {r["item"]: r.get("source_F2", "") for r in K.read_csv(d / "density_items.csv")}
        for r in ritems:
            if r["range"] == "D":
                K.check(f"F2 D half-width {r['item']}", K.fl(r["h"]), hw[f"mass|{dsrc[r['item']]}"]["h"])
    want = defaultdict(list)
    for r in rows_raw:
        if r["arm"] == "e3" and r["name_kind"] == "true" and r["valid_mass"] == "1":
            want[(r["order"], r["mode"], r["item"])].append(h_e3[r["source_F2"]])
    got = defaultdict(list)
    for r in ritems:
        if r["range"] == "E3":
            mode, rest = r["cell"].split(" scans, stage order ")
            got[(rest.split(" [")[0], mode, r["item"])].append(K.fl(r["h"]))
    K.check("F2 E3 range items: same cells and items", sorted(got), sorted(want))
    for key in want:
        a, b = sorted(got.get(key, [])), sorted(want[key])
        K.check(f"F2 E3 range items {key}: number", len(a), len(b))
        for x, y in zip(a, b):
            K.check(f"F2 E3 range item {key}: half-width", x, y)
    return len(ritems)


# ============================================================ the arm file (A9) =====================================================================
def check_arm_file(d, run, rows_raw):
    af = run.get("arm_file")
    inp = run["inputs"].get("arm file")
    if not af or not inp:
        return None
    p = Path(inp["path"])
    K.check("arm file exists", p.is_file(), True)
    K.check("arm file sha256 recorded", sha(p), inp["sha256"])
    arows = [{k.strip(): (v or "").strip() for k, v in r.items() if k is not None} for r in K.read_csv(p)]
    ahead = list(arows[0].keys()) if arows else []
    tvp = Path(run["inputs"]["three_volumes"]["path"])
    shp = Path(run["inputs"]["items sheet"]["path"])
    K.check("three_volumes.csv exists", tvp.is_file(), True)
    K.check("three_volumes.csv sha256 recorded", sha(tvp), run["inputs"]["three_volumes"]["sha256"])
    K.check("items sheet exists", shp.is_file(), True)
    tv = [{k.strip(): (v or "").strip() for k, v in r.items() if k is not None} for r in K.read_csv(tvp)]
    food_name_of = {i: f for i, f, _ in read_sheet_foods(shp)}
    foods = set(food_name_of)
    tvhead = set(tv[0].keys()) if tv else set()
    extra_cols = sorted(c for c in ahead if c not in tvhead and c not in ("scan_folder", "item_id", "order"))
    index = {}
    for r in arows:
        index[((r.get("order") or None) if "order" in ahead else None, r["scan_folder"], r["item_id"])] = r
    used = [r for r in tv if truthy(r["scan_valid"]) and r["status"] == "ok" and truthy(r["identity_ok"]) and truthy(r["valid_volume"]) and r["item_id"] in foods]
    joined, matched, expect, with_vol = 0, set(), {}, 0
    for r in used:
        er = None
        for key in ((r["order"], r["scan_folder"], r["item_id"]), (None, r["scan_folder"], r["item_id"])):
            if key in index:
                er, matched = index[key], matched | {key}
                break
        joined += int(er is not None)
        got_one = False
        for label, col in A9_COLS.items():
            if col not in extra_cols or er is None:
                continue
            try:
                v = float(er[col])
            except (ValueError, KeyError):
                continue
            if math.isfinite(v) and v > 0:
                got_one = True
                names = []
                if food_name_of.get(r["item_id"]):
                    names.append("true")
                if r.get("pred_name", "").strip():
                    names.append("chain")
                for nk in names:
                    expect[(r["order"], r["mode"], r["scan_folder"], r["item_id"], label, nk)] = v
        with_vol += int(got_one)
    got ={(r["order"], r["mode"], r["scan"], r["item"], r["arm"], r["name_kind"]): K.fl(r["volume_ml"]) for r in rows_raw if r["arm"] in A9_COLS}
    K.check("A9 arm rows: the same keys as the join done again", sorted(got), sorted(expect))
    for key, v in expect.items():
        K.check(f"A9 arm row {key} volume = the arm file's value", got.get(key), v)
    K.check("run.json arm_file: used rows", af["three_volume_rows_used"], len(used))
    K.check("run.json arm_file: used rows that found their key", af["three_volume_rows_used_that_found_their_key"], joined)
    K.check("run.json arm_file: file rows", af["file_rows"], len(index))
    K.check("run.json arm_file: file rows matched", af["file_rows_matched_by_a_used_row"], len(matched))
    priced = sorted(c for c in A9_COLS.values() if c in extra_cols)                                      # this check knows the A9 columns; a run with --arm LABEL=COLUMN lists more
    K.check("run.json arm_file: the A9 volume columns are among the priced columns", set(priced) <= set(af["arm_columns_priced_from_the_file"]), True)
    K.check("run.json arm_file: used rows with a volume", af["three_volume_rows_used_with_a_volume"], with_vol)
    zero = bool(priced) and with_vol == 0                                                                  # no used row gets a volume from the file
    K.check("run.json arm_file: joins_on_zero_rows", af["joins_on_zero_rows"], zero)
    md = (d / "tables.md").read_text()
    na_part = md.split("## Not available")[1] if "## Not available" in md else ""
    K.check("a file that gives no line is in the Not available part of tables.md and of run.json", ("joins on 0" in na_part, any("joins on 0" in x for x in run["not_available"])), (zero, zero))
    return {"file_rows": len(index), "used_rows": len(used), "joined": joined, "with_volume": with_vol, "arm_rows": len(expect), "zero": zero}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=str(ROOT / "results" / "par_kcal" / "k8" / "rehearsal_v2"))
    ap.add_argument("--v2-dir", default=str(ROOT / "results" / "par_kcal" / "v2"))
    ap.add_argument("--frozen-dir", default=str(ROOT / "results" / "par_kcal" / "frozen"))
    a = ap.parse_args()
    d, v2dir, fdir = Path(a.dir), Path(a.v2_dir), Path(a.frozen_dir)
    run = json.loads((d / "run.json").read_text())
    rows_raw = K.read_csv(d / "arm_items.csv")
    labels = [c[len("mass_g_"):] for c in rows_raw[0].keys() if c.startswith("mass_g_")] if rows_raw else ["S", "F1"]
    tables, hw_paths = {"F1": K.load_table(fdir / "table.json")}, {"F1": fdir / "halfwidths.json"}
    has_f2 = "F2" in labels
    if has_f2:
        if not run.get("version2"):
            raise SystemExit("the run has F2 but no `version2` record: this check is for --version2 runs (k8_indep.py --table2 .. checks another table)")
        tables["F2"], hw_paths["F2"] = K.load_table(v2dir / "table.json"), v2dir / "halfwidths.json"
    circular = bool(run.get("rehearsal"))
    po = run["primary_cell"].split("stage order ")[-1]
    primary_cell = (po, "guided")
    print(f"independent check B of {d}: {len(rows_raw)} arm rows, functions {labels}")
    rows = K.recompute_rows(rows_raw, labels, tables)
    cells, paired, item_errs = K.read_csv(d / "cells.csv"), K.read_csv(d / "paired.csv"), K.read_csv(d / "item_errors.csv")
    cidx, pidx = K.recompute_cells(rows, labels, cells, paired, item_errs, primary_cell)
    K.check_D(d / "density_items.csv", labels, tables, cidx, pidx, item_errs, circular)
    K.check_ranges(d, labels, run, hw_paths, fdir / "resid_true_volume.csv", fdir / "vol_logerr_dev.csv", circular)
    n_md, n_item = K.check_md(d, cells, paired, labels, primary_cell, rows)
    md = (d / "tables.md").read_text()
    if circular:
        K.check("tables.md carries the line 'not a result: circular'", "not a result: circular" in md, True)
        K.check("tables.md carries the rehearsal title", "rehearsal, development data" in md, True)
        K.check("tables.md has the per-scan, per-item table", n_item > 0, True)
    print(f"md table rows compared: {n_md} (M and K), {n_item} (per scan and item)")
    if has_f2:
        n_files = check_freeze_v2(run, v2dir)
        shp = Path(run["inputs"]["items sheet"]["path"]) if "items sheet" in run["inputs"] else None
        if shp is not None and shp.is_file():
            K.check("items sheet sha256 recorded", sha(shp), run["inputs"]["items sheet"]["sha256"])
            amap = alias_map_again(read_sheet_foods(shp))
        else:                                                                                             # the generic input form: the truth table holds the aliases
            tr = [{k.strip(): (v or "").strip() for k, v in r.items() if k is not None} for r in K.read_csv(d / "truth_generic.csv")]
            amap = alias_map_again([(r["item"], r["food_name"], [x.strip() for x in r.get("name_aliases", "").split(";") if x.strip()]) for r in tr])
        cnt = check_resolution(rows_raw, tables_raw(v2dir), amap, run["info"].get("alias_map_from_sheet", {}))
        n_r = check_f2_ranges(d, run, rows_raw, v2dir, fdir / "vol_logerr_dev.csv", circular)
        K.check("tables.md names F2 as exploratory unless registered", ("F2 (exploratory)" in md) == (run["f2_status"] != "registered"), True)
        print(f"version 2: {n_files} files of FREEZE_V2.json hashed; resolution of {len(rows_raw)} lines: step a {cnt['a']}, step b {cnt['b']}, no row {cnt['none']}, "
              f"guard blocks checked {cnt['guard_blocked_checked']}, guard decisions not verifiable {cnt['guard_unverifiable']}; alias map {len(amap)} aliases; {n_r} F2 range items")
    info = check_arm_file(d, run, rows_raw)
    if info:
        print(f"arm file: {info['file_rows']} file rows; {info['joined']} of {info['used_rows']} used rows of three_volumes.csv find their key, {info['with_volume']} get a volume; "
              f"{info['arm_rows']} arm rows (e1s to e4s) recomputed; joins on zero rows: {info['zero']}")
    else:
        print("arm file: none in this run")
    for b in K.BAD[:40]:
        print("MISMATCH", b)
    print(f"RESULT: {K.N_CHECKS} checks, {len(K.BAD)} mismatches")
    return 1 if K.BAD else 0


def tables_raw(v2dir):
    return json.loads((v2dir / "table.json").read_text())


if __name__ == "__main__":
    sys.exit(main())
