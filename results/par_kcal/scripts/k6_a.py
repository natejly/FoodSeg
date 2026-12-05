#!/usr/bin/env python3
"""Stage K6, part (a), AFTER THE LOOK: the held-out mass lines with the density flag alone as the restriction.

Inputs: results/par_kcal/heldout/{h1_objects.csv, h3_items.csv, h1_cells.csv, h3_cells.csv, h3_paired.csv, h4_coverage.csv} (the one scoring of section 5), the frozen half-widths,
and the `audit_flags` of the pool records of the 46 objects of G1 and G2 (no other pool record is kept; the id list of the frozen heldout_ids.json is the allow-list).
Three populations side by side: `primary` (the declared one: no mass_suspect object), `all_weighed` (every weighed object), `no_cat_density` (only the objects with the cat_density
flag are left out; atwater-only objects are kept).  The statistics are the scorer's own functions (par_kcal_heldout.h1_cells / h3_cells / h4_true_volume), given the object flag in
the place of mass_suspect for the third population.  Gate: the first two populations reproduce the cells of the scoring (points and interval ends).

Run (from the worktree, through the wrapper):  run_py.sh script results/par_kcal/scripts/k6_a.py
Writes results/par_kcal/k6/{a_cells.csv, a_flags.csv, a_tables.md} and the part `a` of gates.json.
"""
import json
import re
import statistics
import time
from collections import Counter

import k6_common as K
from eval import par_kcal_heldout as H

SETS = [("G1", ("G1",)), ("G2", ("G2",)), ("G1+G2", ("G1", "G2"))]
POPS = ("all_weighed", "primary", "no_cat_density")
POP_TEXT = {"all_weighed": "all weighed objects", "primary": "declared primary (no mass_suspect)", "no_cat_density": "no cat_density flag (atwater-only kept)"}
H1_TEXT = {"group", "id", "category", "name", "family", "pool_split", "kind", "fn_mode", "density_source"}
A3_COUNTS = {"only_atwater": 12, "both": 2, "only_cat_density": 1}          # the statement of amendment A3, checked below
A_COLS = ["part", "population", "group", "kind", "masks", "sensor", "arm", "measure"] + K.CELL_COLS + ["n_covered", "share", "ci_lo", "ci_hi", "h", "source"]


def read_audit_flags(pool_path, ids):
    """The ONLY pool reader of this script: parses the index record by record, keeps `audit_flags` and `mass_suspect` of the allowed ids and nothing else."""
    want = set(ids)
    got = {}
    with open(pool_path) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            rid = r.get("id")
            if rid in want:
                if rid in got:
                    raise ValueError(f"duplicate pool record for {rid}")
                got[rid] = {"audit_flags": r.get("audit_flags"), "mass_suspect_pool": r.get("mass_suspect")}
    missing = sorted(want - set(got))
    if missing:
        raise KeyError(f"{len(missing)} id(s) not in the pool index (first {missing[0]})")
    return got


def parse_flags(v):
    if v is None:
        return set()
    if isinstance(v, (list, tuple)):
        return {str(x) for x in v}
    if isinstance(v, str):
        return {x for x in re.split(r"[;,|\s]+", v) if x}
    if isinstance(v, dict):
        return {str(k) for k, x in v.items() if x}
    raise TypeError(f"audit_flags of unexpected type {type(v)}")


def conv_h1(r):
    d = {}
    for c in H.H1_OBJECT_COLS:
        v = r[c]
        d[c] = v if c in H1_TEXT else (int(float(v)) if c == "mass_suspect" else K.num(v))
    return d


def pop_rows(rows, pop, fl):
    if pop == "all_weighed":
        return rows
    if pop == "primary":
        return [r for r in rows if not r["mass_suspect"]]
    return [r for r in rows if not fl[r["id"]]["cat_density"]]


def main() -> int:
    t0 = time.time()
    K.OUT.mkdir(parents=True, exist_ok=True)
    ids = H.load_heldout_ids()
    grp = {e["id"]: g for g in ("G1", "G2") for e in ids[g]}
    raw = read_audit_flags(H.POOL_INDEX, sorted(grp))
    fl = {}
    for i, v in raw.items():
        s = parse_flags(v["audit_flags"])
        fl[i] = {"atwater": "atwater" in s, "cat_density": "cat_density" in s, "set": s, "raw": ";".join(sorted(s)), "pool_mass_suspect": int(bool(v["mass_suspect_pool"]))}
    other_flags = sorted({x for v in fl.values() for x in v["set"]} - {"atwater", "cat_density"})
    rows = [r for r in (conv_h1(x) for x in K.read_csv(K.HELD / "h1_objects.csv")) if r["group"] in ("G1", "G2")]
    assert len(rows) == 46 and {r["id"] for r in rows} == set(grp), "the 46 objects of G1 and G2 are not the allowed ids"
    gates = {"what": "part (a), after the look", "seconds": 0}
    # ---- the flag against the file's mass_suspect
    union_ok = sum(int(bool(r["mass_suspect"]) == (fl[r["id"]]["atwater"] or fl[r["id"]]["cat_density"])) for r in rows)
    susp = [r for r in rows if r["mass_suspect"]]
    cnt = {"only_atwater": sum(fl[r["id"]]["atwater"] and not fl[r["id"]]["cat_density"] for r in susp), "both": sum(fl[r["id"]]["atwater"] and fl[r["id"]]["cat_density"] for r in susp),
           "only_cat_density": sum(fl[r["id"]]["cat_density"] and not fl[r["id"]]["atwater"] for r in susp)}
    other_counts = dict(sorted(Counter(x for v in fl.values() for x in v["set"] if x not in ("atwater", "cat_density")).items()))
    gates["flags"] = {"objects": len(rows), "mass_suspect_equals_union_of_the_two_flags": union_ok, "other_flag_names_seen": other_flags, "other_flag_object_counts": other_counts,
                      "other_flags_enter_mass_suspect": "no: mass_suspect equals the union of atwater and cat_density for every object", "suspect_objects": len(susp), "counts_among_suspect": cnt,
                      "counts_stated_in_A3": A3_COUNTS, "pool_mass_suspect_equals_file": sum(int(fl[r["id"]]["pool_mass_suspect"] == r["mass_suspect"]) for r in rows),
                      "objects_with_cat_density": sum(v["cat_density"] for v in fl.values()), "objects_with_atwater": sum(v["atwater"] for v in fl.values()),
                      "pass": bool(union_ok == 46 and cnt == A3_COUNTS)}
    rows_cd = [dict(r, mass_suspect=int(fl[r["id"]]["cat_density"])) for r in rows]
    # ---- H1 (true volume)
    c_ms, c_cd = H.h1_cells(rows, SETS, K.B), H.h1_cells(rows_cd, SETS, K.B)
    a_rows = []
    for c in c_ms:
        if c["measure"] == "mass":
            a_rows.append({"part": "H1", "population": "primary" if c["line"] == "primary" else "all_weighed", "group": c["group"], "kind": c["kind"], "measure": "mass", **{k: c[k] for k in K.CELL_COLS}})
    for c in c_cd:
        if c["measure"] == "mass" and c["line"] == "primary":
            a_rows.append({"part": "H1", "population": "no_cat_density", "group": c["group"], "kind": c["kind"], "measure": "mass", **{k: c[k] for k in K.CELL_COLS}})
    fields = [s + x for s in K.STATS for x in ("", "_lo", "_hi")]
    gates["gate_h1_cells"] = K.compare_rows(c_ms, K.read_csv(K.HELD / "h1_cells.csv"), ("group", "line", "kind", "measure"), fields)
    # ---- H3 (pipeline volume, arm C1 and the others, rung B, T0)
    items = {}
    for r in K.read_csv(K.HELD / "h3_items.csv"):
        if r["group"] not in ("G1", "G2"):
            continue
        key = (r["group"], r["scene"], r["object"], r["item_id"], r["masks"], r["sensor"])
        it = items.get(key)
        if it is None:
            it = items[key] = {"group": r["group"], "scene": r["scene"], "object": r["object"], "item_id": r["item_id"], "masks": r["masks"], "sensor": r["sensor"], "category": r["category"],
                               "name": r["name"], "family": r["family"], "mass_suspect": int(float(r["mass_suspect"])), "true_vol_ml": K.num(r["true_vol_ml"]),
                               "mass_true": K.num(r["mass_true"]), "kcal_true": K.num(r["kcal_true"]), "arms": {a: None for a in H.ARMS}}
        it["arms"][r["arm"]] = {"vol": K.num(r["vol_ml"]), "mass": K.num(r["mass_g"]), "kcal_e0": K.num(r["kcal_e0"]), "kcal_e1": K.num(r["kcal_e1"]),
                                "density_source": r["density_source"], "kind": r["kind"]}
    items_l = sorted(items.values(), key=lambda it: (it["group"], it["masks"], it["sensor"], it["scene"], it["object"], str(it["item_id"])))
    assert all(it["object"] in grp for it in items_l)
    items_cd = [dict(it, mass_suspect=int(fl[it["object"]]["cat_density"])) for it in items_l]
    c3_ms, p3_ms = H.h3_cells(items_l, SETS, K.B, "dsh")
    c3_cd, _ = H.h3_cells(items_cd, SETS, K.B, "dsh")
    for pop, cells in (("primary", [c for c in c3_ms if c["line"] == "primary"]), ("all_weighed", [c for c in c3_ms if c["line"] == "with_suspect"]),
                       ("no_cat_density", [c for c in c3_cd if c["line"] == "primary"])):
        for c in cells:
            if c["arm"] == "C1" and c["masks"] == "gt" and c["quantity"] == "mass":
                a_rows.append({"part": "H3", "population": pop, "group": c["group"], "masks": c["masks"], "sensor": c["sensor"], "arm": c["arm"], "measure": "mass", **{k: c[k] for k in K.CELL_COLS}})
    gates["gate_h3_cells"] = K.compare_rows(c3_ms, K.read_csv(K.HELD / "h3_cells.csv"), ("group", "line", "masks", "sensor", "arm", "quantity"), fields)
    gates["gate_h3_paired"] = K.compare_rows(p3_ms, K.read_csv(K.HELD / "h3_paired.csv"), ("group", "line", "masks", "sensor", "quantity"),
                                             ["median_ape_A", "median_ape_B", "diff_of_medians", "diff_of_medians_lo", "diff_of_medians_hi", "median_of_diffs", "median_of_diffs_lo",
                                              "median_of_diffs_hi"], word_field="word")
    gates["h3_items_g1_g2"] = len(items_l)
    # ---- H4 at true volume
    hw = json.loads(H.HALFWIDTHS_JSON.read_text())
    v_ms, v_cd = H.h4_true_volume(rows, SETS, hw, K.B), H.h4_true_volume(rows_cd, SETS, hw, K.B)
    for pop, cells in (("primary", [c for c in v_ms if c["line"] == "primary"]), ("all_weighed", [c for c in v_ms if c["line"] == "with_suspect"]),
                       ("no_cat_density", [c for c in v_cd if c["line"] == "primary"])):
        for c in cells:
            if c["quantity"] == "mass":
                a_rows.append({"part": "H4", "population": pop, "group": c["group"], "kind": "", "measure": "mass", "source": c["source"], "h": c["h"],
                               **{k: c[k] for k in ("n", "n_fam", "assessed", "n_covered", "share", "ci_lo", "ci_hi")}})
    gates["gate_h4_true_volume"] = K.compare_rows(v_ms, [r for r in K.read_csv(K.HELD / "h4_coverage.csv") if r["basis"] == "true volume"], ("group", "line", "basis", "quantity"),
                                                  ["share", "ci_lo", "ci_hi", "h"], exact_fields=("n", "n_fam", "n_covered"))
    # ---- flags file, counts
    flag_rows = []
    for r in sorted(rows, key=lambda r: (r["group"], r["category"], r["id"])):
        f = fl[r["id"]]
        flag_rows.append({"id": r["id"], "group": r["group"], "category": r["category"], "family": r["family"], "mass_suspect": r["mass_suspect"], "cat_density": int(f["cat_density"]),
                          "atwater": int(f["atwater"]), "flags": f["raw"], "kind": r["kind"], "d_true": r["d_true"], "d_s": r["d_s"], "mass_g": r["mass_g"], "mass_fn": r["mass_fn"],
                          "mass_ape": r["mass_ape"], "mass_signed": r["mass_signed"]})
    K.write_csv(K.OUT / "a_flags.csv", flag_rows, ["id", "group", "category", "family", "mass_suspect", "cat_density", "atwater", "flags", "kind", "d_true", "d_s", "mass_g", "mass_fn",
                                                  "mass_ape", "mass_signed"])
    K.write_csv(K.OUT / "a_cells.csv", a_rows, A_COLS)
    counts = {}
    for gname, members in SETS:
        sub = [r for r in rows if r["group"] in members]
        for pop in POPS:
            pr = pop_rows(sub, pop, fl)
            counts[f"{gname}|{pop}"] = {"objects": len(pr), "families": len({r["family"] for r in pr}), "mass_suspect_inside": sum(r["mass_suspect"] for r in pr),
                                        "cat_density_inside": sum(fl[r["id"]]["cat_density"] for r in pr), "atwater_only_inside": sum(fl[r["id"]]["atwater"] and not fl[r["id"]]["cat_density"] for r in pr)}
    gates["counts"] = counts
    gates["pass"] = bool(all(gates[k]["pass"] for k in ("flags", "gate_h1_cells", "gate_h3_cells", "gate_h3_paired", "gate_h4_true_volume")))
    gates["seconds"] = round(time.time() - t0, 1)
    K.update_gates("a", gates)
    (K.OUT / "a_tables.md").write_text(render(a_rows, flag_rows, counts, gates))
    print("part a gates:", {k: gates[k]["pass"] for k in ("flags", "gate_h1_cells", "gate_h3_cells", "gate_h3_paired", "gate_h4_true_volume")}, "all", gates["pass"], f"({gates['seconds']} s)")
    print("flag counts among suspect:", cnt, "other flags:", other_flags, "objects with cat_density", gates["flags"]["objects_with_cat_density"])
    return 0 if gates["pass"] else 1


def find(a_rows, **kw):
    for r in a_rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    return None


def render(a_rows, flag_rows, counts, gates) -> str:
    L = ["# Part (a), after the look: the held-out mass with the density flag alone as the restriction", "",
         "All tables of this file are AFTER THE LOOK: they are descriptive, were computed after the held-out weights of G1 and G2 had been read by the scoring of section 5, and replace nothing "
         "declared there (the primary endpoints of section 4.4 stay as computed).  Nothing frozen is changed: the statistics are the scorer's own functions run on its item files "
         "(`results/par_kcal/heldout/h1_objects.csv`, `h3_items.csv`); only the restriction of the objects differs.", "",
         "Populations: **all weighed objects** (46 objects of G1 and G2); **declared primary** = without the 15 `mass_suspect` objects (the restriction of section 0.3, the line of every primary "
         "endpoint of section 5); **no cat_density flag** = only the objects with the `cat_density` flag are left out (the `atwater` flag questions the sheet's kcal, not its weight), so objects "
         "with the `atwater` flag alone are kept.  APE = 100 |predicted / true - 1| in percent; signed = 100 (predicted / true - 1).  Intervals: 95 % percentile bootstrap over whole "
         "families (families by SPLIT_v2.json), 10000 resamples, numpy.random.default_rng(20261205), a fresh generator per cell; a cell with fewer than 5 families is marked as not assessed.", ""]
    L += ["## Table A0, after the look: objects and families in each population", ""]
    rows = []
    for gname, _ in SETS:
        for pop in POPS:
            c = counts[f"{gname}|{pop}"]
            rows.append([gname, POP_TEXT[pop], c["objects"], c["families"], c["mass_suspect_inside"], c["cat_density_inside"], c["atwater_only_inside"]])
    L += K.md_table(["group", "population", "n objects", "n families", "of them mass_suspect", "of them with cat_density", "of them atwater only"], rows)
    g = gates["flags"]
    L += ["", f"Flags of the 15 `mass_suspect` objects (read from the pool records of the 46 objects): only atwater {g['counts_among_suspect']['only_atwater']}, both "
          f"{g['counts_among_suspect']['both']}, only cat_density {g['counts_among_suspect']['only_cat_density']}; amendment A3 states 12, 2 and 1.  `mass_suspect` equals the union of the two "
          f"flags for {g['mass_suspect_equals_union_of_the_two_flags']} of {g['objects']} objects.  Objects with the `cat_density` flag: {g['objects_with_cat_density']}; with the `atwater` "
          f"flag: {g['objects_with_atwater']}.  Another audit flag of the pool records, {', '.join('`' + k + '` on ' + str(v) + (' object' if v == 1 else ' objects') for k, v in g['other_flag_object_counts'].items())}, "
          "does not enter `mass_suspect` and is not used here.", ""]
    L += ["## Table A1, after the look: H1, mass at true volume (the function = the shipped rule S), all objects of the group", ""]
    rows = []
    for gname, _ in SETS:
        for pop in POPS:
            c = find(a_rows, part="H1", population=pop, group=gname, kind="all")
            rows.append([gname, POP_TEXT[pop], K.stat_cells(c)])
    L += K.md_table(["group", "population"] + K.STAT_HDR, [r[:2] + r[2].split(" | ") for r in rows])
    L += ["", "## Table A2, after the look: H1, mass at true volume by shipped kind", ""]
    rows = []
    for gname, _ in SETS:
        kinds = sorted({r["kind"] for r in a_rows if r["part"] == "H1" and r["group"] == gname and r["kind"] != "all"})
        for kind in kinds:
            for pop in POPS:
                c = find(a_rows, part="H1", population=pop, group=gname, kind=kind)
                if c:
                    rows.append([gname, kind, POP_TEXT[pop]] + K.stat_cells(c).split(" | "))
    L += K.md_table(["group", "kind", "population"] + K.STAT_HDR, rows)
    L += ["", "## Table A3, after the look: H3, mass by the function fed with arm C1 (T0, rung B, ground-truth masks), each sensor", ""]
    rows = []
    for gname, _ in SETS:
        for sensor in ("ip", "v3b"):
            for pop in POPS:
                c = find(a_rows, part="H3", population=pop, group=gname, sensor=sensor)
                if c:
                    rows.append([gname, sensor, POP_TEXT[pop]] + K.stat_cells(c).split(" | "))
    L += K.md_table(["group", "sensor", "population"] + K.STAT_HDR, rows)
    L += ["", "## Table A4, after the look: H4, coverage of the 80 % mass range at true volume (half-width of the shipped rule)", ""]
    rows = []
    for gname, _ in SETS:
        for pop in POPS:
            c = find(a_rows, part="H4", population=pop, group=gname)
            if c:
                rows.append([gname, POP_TEXT[pop], c["n"], K.nf(c), f"{c['n_covered']} of {c['n']}", f"{K.f1(100 * c['share'])} [{K.f1(100 * c['ci_lo'])}, {K.f1(100 * c['ci_hi'])}]", H.fmt(c["h"], 3)])
    L += K.md_table(["group", "population", "n", "n fam", "covered", "share % [95% CI]", "h"], rows)
    L += ["", "## Table A5, after the look: the objects the declared restriction removes (mass at true volume, the function = S)", "",
          "Flags: A = atwater, C = cat_density.  d true and d S are densities in g/mL.", ""]
    rows = []
    for r in flag_rows:
        if r["mass_suspect"]:
            fl_txt = "A + C" if r["atwater"] and r["cat_density"] else ("A" if r["atwater"] else "C")
            rows.append([r["group"], r["category"], r["id"], fl_txt, r["kind"], H.fmt(r["d_true"], 3), H.fmt(r["d_s"], 3), K.f1(r["mass_ape"]), K.f1(r["mass_signed"])])
    L += K.md_table(["group", "category", "object", "flags", "kind", "d true", "d S", "mass APE", "mass signed"], rows)
    sus = [r for r in flag_rows if r["mass_suspect"]]
    apes, sgs = [r["mass_ape"] for r in sus], [r["mass_signed"] for r in sus]
    kinds = Counter(r["kind"] for r in sus)
    L += ["", f"The {len(sus)} objects together: median APE {K.f1(statistics.median(apes))}, median signed error {K.f1(statistics.median(sgs))}; {sum(1 for x in sgs if x < 0)} of {len(sus)} have a negative "
          f"signed error (the shipped rule's mass is too low); shipped kinds: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + ".  "
          f"In categories: atwater only: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r["category"] for r in sus if r["atwater"] and not r["cat_density"]).items())) +
          "; with the cat_density flag: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r["category"] for r in sus if r["cat_density"]).items())) + "."]
    L += ["", "## Gate of part (a)", ""]
    for k in ("gate_h1_cells", "gate_h3_cells", "gate_h3_paired", "gate_h4_true_volume"):
        v = gates[k]
        L.append(f"- {k}: {v['compared']} rows compared with the file of the scoring, {v['n_not_in_file']} not found, largest scaled difference {v['max_scaled_diff']:.1e}, "
                 f"exact mismatches {v['exact_mismatches']}, word mismatches {v['word_mismatches']}: {'PASS' if v['pass'] else 'FAIL'}")
    L.append(f"- flags: {'PASS' if g['pass'] else 'FAIL'} (the statement of amendment A3 on the flag counts and the union rule).")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
