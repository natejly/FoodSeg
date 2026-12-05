"""MF3D arms: the MASS tables on TWO populations (track MAIN/mf3d-arms; DEVELOPMENT assets, nothing is tuned or selected).  CPU, local, after the fetch.

Why.  The chain's mass population drops every object flagged `mass_suspect`: the open-licence objects (no sheet weight) and the MetaFood3D objects that carry the pool-audit flag `cat_density` and / or `atwater`
(results/poolwide/audit.csv, results/mf3d/plan/assets_easy.jsonl; definitions in eval/poolwide_audit.py):
    cat_density   |log(density / category median)| > log 2 and robust z > 3.5: the object's WEIGHT is doubtful
    atwater       |kcal - (4 P + 4 C + 9 F)| / kcal > 0.15: the KCAL of the sheet is doubtful, the weight is not
Planner's addition of 2026-12-05, made AFTER the cluster run had finished and BEFORE any mass number on the second population was computed.  Every MASS table is therefore given on both populations:
    (i)  the chain's own: open-licence objects and every mass_suspect object out;
    (ii) the objects that carry ONLY the flag `atwater` kept in; open-licence objects and every object with the flag `cat_density` (with or without `atwater`) out.
The KCAL tables stay on population (i) (they are not touched here).  (ii) contains (i).  A third reference population, "no flag excluded" (every scene with a complete truth), is what valdev_table calls `mass_incl_suspect`.

    python -m eval.mfa_pop2 flags  --src D --split SPLIT --plan PLAN.jsonl --audit AUDIT.csv --out D/pop2   per-object flags of the 51 DEV objects (+ counts); refuses when the audit files disagree or the chain's flag is not
                                                                                                         open-licence or cat_density or atwater
    python -m eval.mfa_pop2 tables --src D --split SPLIT --objects OBJ --flags FLAGS.csv --out D/pop2        the mass tables of both populations (category- and scene-clustered), by category, by stratum: json + md
    python -m eval.mfa_pop2 check  --src D --flags FLAGS.csv --pop2 D/pop2                                   independent numpy recomputation of every point value + reproduction of the chain's own tables for (i)

The statistics are valdev_table's own (mass_stats, plate_mass_stats), IMPORTED; population (i) run through this code must reproduce D/cat/tables.json and D/tables_scene/tables.json exactly (the check does that).
Only the DEV objects' lines of the audit files are parsed (a line is parsed only if it contains one of the 51 object ids); no object of a TEST category is read.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from eval import frozen_score as FS
from eval import mfa_cat as MC
from eval import mfa_prep as MP
from eval import valdev_table as VT

ARM_ORDER = MC.ARM_ORDER
POPS = ("i", "ii")
POP_LABEL = {"i": "(i) chain: every mass_suspect object out", "ii": "(ii) atwater-only objects kept in; cat_density-flagged and open-licence objects out",
             "all": "(iii) reference: no flag excluded (every scene with a complete truth)"}
SOFT_FLAGS = {"cat_density", "atwater"}                                                    # the two audit flags that make a MetaFood3D object mass_suspect (eval/poolwide_pool.py SOFT_MASS)
FLAG_COLS = ["scene", "category", "object", "source", "open_licence", "cat_density", "atwater", "other_flags", "mass_suspect_chain", "mass_suspect_ii", "kcal_ok"]


# ------------------------------------------------------------------------------------------------------------------------------ the flags of the DEV objects
def dev_scenes(kc: list[dict], cmap: dict[str, str]) -> dict[str, dict]:
    """{scene: object id, the chain's mass_suspect, kcal_ok} from the scored rows of kcal_inputs.csv; every arm must agree; the scenes must be exactly the DEV scenes of the split."""
    per: dict[str, tuple] = {}
    for r in kc:
        if r["role"] != "scored" or r["label"] != "auto":
            continue
        v = (r["true_asset"], int(float(r["mass_suspect"])), int(float(r["kcal_ok"])))
        if per.setdefault(r["scene"], v) != v:
            raise SystemExit(f"REFUSED: scene {r['scene']}: the arms disagree on the object / mass_suspect / kcal_ok")
    if set(per) != set(cmap):
        raise SystemExit(f"REFUSED: the scored scenes of kcal_inputs.csv ({len(per)}) are not the DEV scenes of the split ({len(cmap)})")
    return {s: {"object": v[0], "mass_suspect": v[1], "kcal_ok": v[2]} for s, v in per.items()}


def read_plan(path, ids: set[str]) -> dict[str, dict]:
    """The records of assets_easy.jsonl for the given object ids only: a line is parsed only when it contains one of the ids."""
    out: dict[str, dict] = {}
    with open(path) as f:
        for line in f:
            if any(i in line for i in ids):
                j = json.loads(line)
                if j.get("id") in ids:
                    out[j["id"]] = j
    return out


def read_audit(path, keys: set[str]) -> dict[str, dict]:
    """The rows of audit.csv (key = <raw category>__<object>) for the given keys only (a line is parsed only when it contains one of them)."""
    out: dict[str, dict] = {}
    with open(path, newline="") as f:
        hdr = next(csv.reader([f.readline()]))
        for line in f:
            if any(k in line for k in keys):
                row = dict(zip(hdr, next(csv.reader([line]))))
                if row["key"] in keys:
                    out[row["key"]] = row
    return out


def build_flags(kc: list[dict], cmap: dict[str, str], plan, audit) -> list[dict]:
    """One row per DEV scene: the two audit flags of its object, open-licence, the chain's mass_suspect, the second population's flag.  Refuses when the two audit files disagree on a MetaFood3D object or when the chain's
    mass_suspect is not (open-licence or cat_density or atwater)."""
    dev = dev_scenes(kc, cmap)
    ids = {d["object"] for d in dev.values()}
    P = read_plan(plan, ids)
    if ids - set(P):
        raise SystemExit(f"REFUSED: objects not in the plan file: {sorted(ids - set(P))}")
    keys = {oid: f"{j.get('category')}__{j.get('object')}" for oid, j in P.items() if j.get("source") == "metafood3d"}
    A = read_audit(audit, set(keys.values()))
    rows = []
    for s in sorted(dev):
        d = dev[s]
        j = P[d["object"]]
        open_lic = j.get("source") != "metafood3d"
        fl = {str(x) for x in (j.get("audit_flags") or [])}
        if not open_lic:
            a = A.get(keys[d["object"]])
            if a is None:
                raise SystemExit(f"REFUSED: {d['object']} (scene {s}) is not in the audit file")
            af = {x for x in a["flags"].split("|") if x}
            if af != fl:
                raise SystemExit(f"REFUSED: {d['object']}: the plan file says {sorted(fl)}, audit.csv says {sorted(af)}")
        cd, at = "cat_density" in fl, "atwater" in fl
        if d["mass_suspect"] != int(open_lic or cd or at):
            raise SystemExit(f"REFUSED: scene {s} ({d['object']}): the chain's mass_suspect is {d['mass_suspect']} but open_licence={open_lic}, cat_density={cd}, atwater={at}")
        rows.append({"scene": s, "category": cmap[s], "object": d["object"], "source": j.get("source"), "open_licence": int(open_lic), "cat_density": int(cd), "atwater": int(at),
                     "other_flags": "|".join(sorted(fl - SOFT_FLAGS)), "mass_suspect_chain": d["mass_suspect"], "mass_suspect_ii": int(open_lic or cd), "kcal_ok": d["kcal_ok"]})
    return rows


def in_pop(r: dict, which: str) -> bool:
    """A flag row (ints) belongs to the mass population: kcal_ok and not flagged under the population's rule."""
    if not r["kcal_ok"]:
        return False
    return {"i": r["mass_suspect_chain"] == 0, "ii": r["mass_suspect_ii"] == 0, "all": True}[which]


def flag_counts(rows: list[dict]) -> dict:
    n = lambda f: sum(1 for r in rows if f(r))  # noqa: E731
    cats = lambda f: sorted({r["category"] for r in rows if f(r)})  # noqa: E731
    out = {"n_dev_objects": len(rows), "n_categories": len({r["category"] for r in rows}), "metafood3d": n(lambda r: not r["open_licence"]), "open_licence": n(lambda r: r["open_licence"]),
           "cat_density": n(lambda r: r["cat_density"]), "atwater": n(lambda r: r["atwater"]), "both_flags": n(lambda r: r["cat_density"] and r["atwater"]),
           "atwater_only": n(lambda r: r["atwater"] and not r["cat_density"]), "cat_density_only": n(lambda r: r["cat_density"] and not r["atwater"]),
           "other_flag_only_not_suspect": n(lambda r: r["other_flags"] and not r["mass_suspect_chain"]),
           "removed_by_the_chain_rule": n(lambda r: r["mass_suspect_chain"]), "removed_in_population_ii": n(lambda r: r["mass_suspect_ii"]),
           "kept_in_i": n(lambda r: not r["mass_suspect_chain"]), "kept_in_ii": n(lambda r: not r["mass_suspect_ii"]), "kcal_ok": n(lambda r: r["kcal_ok"]),
           "not_kcal_ok": n(lambda r: not r["kcal_ok"]), "not_kcal_ok_open_licence": n(lambda r: not r["kcal_ok"] and r["open_licence"])}
    for w in ("i", "ii", "all"):
        out[f"mass_population_{w}"] = {"n_items": n(lambda r, w=w: in_pop(r, w)), "n_categories": len(cats(lambda r, w=w: in_pop(r, w)))}
    out["categories_with_cat_density"] = cats(lambda r: r["cat_density"])
    out["categories_with_atwater"] = cats(lambda r: r["atwater"])
    out["categories_open_licence"] = cats(lambda r: r["open_licence"])
    out["objects"] = {"cat_density": sorted(r["object"] for r in rows if r["cat_density"]), "atwater": sorted(r["object"] for r in rows if r["atwater"]),
                      "both": sorted(r["object"] for r in rows if r["cat_density"] and r["atwater"]), "atwater_only": sorted(r["object"] for r in rows if r["atwater"] and not r["cat_density"]),
                      "open_licence": sorted(r["object"] for r in rows if r["open_licence"])}
    return out


def read_flags(path) -> list[dict]:
    rows = []
    for r in FS.read_csv(Path(path)):
        rows.append({**r, **{k: int(float(r[k])) for k in ("open_licence", "cat_density", "atwater", "mass_suspect_chain", "mass_suspect_ii", "kcal_ok")}})
    return rows


# ------------------------------------------------------------------------------------------------------------------------------ the rows under a population rule
def with_flag(rows: list[dict], ms: dict[str, int]) -> list[dict]:
    """Copies of kcal_inputs / kcal_scenes rows whose mass_suspect (scored items), any_mass_suspect and kcal_pop follow the per-scene flag `ms` (kcal_pop = kcal_ok and not flagged, the scorer's own rule);
    a blank mass_suspect stays blank."""
    out = []
    for r in rows:
        r = dict(r)
        m = ms[r["scene"]]
        if r.get("mass_suspect") not in ("", None):
            r["mass_suspect"] = str(m)
        if "any_mass_suspect" in r:
            r["any_mass_suspect"] = str(m)
        if "kcal_pop" in r:
            r["kcal_pop"] = str(int(int(float(r["kcal_ok"])) == 1 and m == 0))
        out.append(r)
    return out


def mass_tables(kc: list[dict], sc: list[dict], cmap: dict[str, str] | None, B: int) -> dict:
    """valdev_table's mass blocks on the given rows: item level (mass_stats, flagged scenes out), item level with nothing excluded, and per plate (plate_mass_stats on kcal_pop).  cmap: scene -> category makes the category
    the cluster (the scorer's own statistics on copies whose `scene` is the category); None keeps the scene."""
    if cmap is not None:
        kc, sc = MC.relabelled(kc, cmap), MC.relabelled(sc, cmap)
    mb = VT.mass_rows(kc)
    return {"mass": VT.mass_stats(mb, B, True), "mass_incl_suspect": VT.mass_stats(mb, B, False), "plate_mass": VT.plate_mass_stats(sc, B)}


def by_category_mass(kc: list[dict], cmap: dict[str, str]) -> list[dict]:
    """Per category x arm: the items of the mass population (kcal_ok, not flagged, mass APE present) and their median mass APE (point value)."""
    kc = [r for r in kc if r["role"] == "scored" and r["label"] == "auto"]
    out = []
    for cat in sorted(set(cmap.values())):
        for arm in sorted({r["arm"] for r in kc}, key=lambda a: ARM_ORDER.index(a) if a in ARM_ORDER else 99):
            mk = [r for r in kc if r["arm"] == arm and cmap.get(r["scene"]) == cat and r["kcal_ok"] == "1" and r["mass_suspect"] == "0" and r.get("mass_ape") not in ("", None)]
            out.append({"category": cat, "arm": arm, "n_mass_pop": len(mk), "median_mass_ape": MC._med(r["mass_ape"] for r in mk)})
    return out


def strata_mass(kc: list[dict], cmap: dict[str, str], strata: dict[str, dict[str, str]], B: int) -> dict:
    """mass_stats of every stratum value (category-clustered, the stratum's scenes only, the same scenes for every arm)."""
    ks = [r for r in kc if r["role"] == "scored" and r["label"] == "auto"]
    res: dict = {}
    for name, m in strata.items():
        for val in sorted(set(m.values())):
            sel = {s for s, v in m.items() if v == val}
            rows = MC.relabelled([r for r in ks if r["scene"] in sel], cmap)
            res[f"{name}: {val}"] = {"n_scenes": len(sel), "n_categories": len({cmap[s] for s in sel}), "mass": VT.mass_stats(VT.by_arm(rows), B, True) if rows else None}
    return res


# ------------------------------------------------------------------------------------------------------------------------------ markdown
def _pd(d, nd: int = 1) -> str:
    return VT._d(d, nd) if d else "n/a"


def pop_info(flag_rows: list[dict], which: str) -> dict:
    rs = [r for r in flag_rows if in_pop(r, which)]
    return {"n": len(rs), "scenes": len(rs), "categories": len({r["category"] for r in rs})}


def overall_md(T: dict, flag_rows: list[dict], title: str, unit: str) -> str:
    """T = {"i": mass_tables(...), "ii": mass_tables(...)}; one row per arm, both populations side by side, plus the reference (iii) (T["i"]["mass_incl_suspect"], the same for both)."""
    I = {w: pop_info(flag_rows, w) for w in (*POPS, "all")}
    L = [f"### {title}", "",
         f"Clusters: {unit}.  Population (i): n = {I['i']['n']} items (= plates), {I['i']['categories']} categories.  Population (ii): n = {I['ii']['n']} items (= plates), {I['ii']['categories']} categories.  "
         f"Reference (iii), no flag excluded: n = {I['all']['n']}, {I['all']['categories']} categories.  A missed item counts APE 100.", "",
         "| arm | (i) item mass APE % | (i) item mass signed % (found) | (i) plate mass APE % | (i) plate mass signed % | (ii) item mass APE % | (ii) item mass signed % (found) | (ii) plate mass APE % | (ii) plate mass signed % | (iii) item mass APE % |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    arms = [a for a in ARM_ORDER if a in T["i"]["mass"]["arms"]]
    for a in arms:
        cells = []
        for w in POPS:
            m, p = T[w]["mass"]["arms"][a], T[w]["plate_mass"]["arms"][a]
            cells += [VT._f(m["median_mass_ape"]), VT._f(m["median_mass_signed_found"]), VT._f(p["median_plate_mass_ape"]), VT._f(p["median_plate_mass_signed"])]
        cells.append(VT._f(T["i"]["mass_incl_suspect"]["arms"][a]["median_mass_ape"]))
        L.append(f"| {a} | " + " | ".join(cells) + " |")
    L += ["", f"Paired differences against BASE (points of median APE, {unit}-clustered 95 % CI, same items for every arm).", "",
          "| arm | (i) item mass APE | (i) plate mass APE | (ii) item mass APE | (ii) plate mass APE |", "|---|---|---|---|---|"]
    for a in arms:
        if a == "BASE":
            continue
        cells = []
        for w in POPS:
            cells += [_pd(T[w]["mass"]["arms"][a].get("paired_vs_BASE_median_mass_ape")), _pd(T[w]["plate_mass"]["arms"][a].get("paired_vs_BASE_median_plate_mass_ape"))]
        L.append(f"| {a} | " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n"


def by_category_md(rows_i: list[dict], rows_ii: list[dict], arms: tuple[str, ...]) -> str:
    """One row per category: median mass APE and n of the mass population for the given arms, population (i) next to (ii)."""
    f = lambda x: "" if x is None else f"{x:.1f}"  # noqa: E731
    d_i = {(r["category"], r["arm"]): r for r in rows_i}
    d_ii = {(r["category"], r["arm"]): r for r in rows_ii}
    cats = sorted({c for c, _ in d_i})
    hdr = "| category | " + " | ".join(f"{a}: (i) APE (n) | (ii) APE (n)" for a in arms) + " |"
    L = [hdr, "|---|" + "---|---|" * len(arms)]
    for c in cats:
        cells = []
        for a in arms:
            x, y = d_i[(c, a)], d_ii[(c, a)]
            cells += [f"{f(x['median_mass_ape'])} ({x['n_mass_pop']})", f"{f(y['median_mass_ape'])} ({y['n_mass_pop']})"]
        L.append(f"| {c} | " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n"


def strata_md(S: dict) -> str:
    L = ["| stratum | arm | (i) median mass APE % (n items, categories) | (ii) median mass APE % (n items, categories) |", "|---|---|---|---|"]
    for name in S["i"]:
        for a in ARM_ORDER:
            cells = []
            for w in POPS:
                m = ((S[w][name].get("mass") or {}).get("arms") or {}).get(a)
                cells.append(f"{MC._ci(m['median_mass_ape'])} ({m['n_items']}, {m['n_scenes']})" if m else "n/a (0)")
            if cells[0] == "n/a (0)" and cells[1] == "n/a (0)":
                continue
            L.append(f"| {name} | {a} | {cells[0]} | {cells[1]} |")
    return "\n".join(L) + "\n"


def counts_md(C: dict) -> str:
    L = ["| what | DEV objects | note |", "|---|---|---|",
         f"| DEV objects (scenes) | {C['n_dev_objects']} | {C['n_categories']} categories; {C['metafood3d']} MetaFood3D, {C['open_licence']} open-licence |",
         f"| flag `cat_density` | {C['cat_density']} | the WEIGHT is doubtful; categories {', '.join(C['categories_with_cat_density'])}; {C['cat_density_only']} with this flag only |",
         f"| flag `atwater` | {C['atwater']} | the sheet's KCAL is doubtful; categories {', '.join(C['categories_with_atwater'])}; {C['atwater_only']} with this flag only |",
         f"| both flags | {C['both_flags']} | {', '.join(C['objects']['both']) or 'none'} |",
         f"| open-licence | {C['open_licence']} | no sheet weight, no kcal (`kcal_ok` 0: {C['not_kcal_ok_open_licence']} of them); categories {', '.join(C['categories_open_licence'])} |",
         f"| removed by the chain's rule (i) | {C['removed_by_the_chain_rule']} | open-licence + cat_density + atwater (union); {C['kept_in_i']} kept |",
         f"| removed in population (ii) | {C['removed_in_population_ii']} | open-licence + cat_density (with or without atwater); {C['kept_in_ii']} kept |",
         f"| scenes without a complete truth (`kcal_ok` 0) | {C['not_kcal_ok']} | out of every mass population |",
         f"| mass population (i) | {C['mass_population_i']['n_items']} items | {C['mass_population_i']['n_categories']} categories |",
         f"| mass population (ii) | {C['mass_population_ii']['n_items']} items | {C['mass_population_ii']['n_categories']} categories |",
         f"| reference (iii): no flag excluded | {C['mass_population_all']['n_items']} items | {C['mass_population_all']['n_categories']} categories |"]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------ commands
def cmd_flags(a) -> None:
    cmap = MC.category_map(MP.read_split(a.split))
    kc = FS.read_csv(a.src / "kcal_inputs.csv")
    rows = build_flags(kc, cmap, a.plan, a.audit)
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "dev_audit_flags.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FLAG_COLS)
        w.writeheader()
        w.writerows(rows)
    C = flag_counts(rows)
    (a.out / "flag_counts.json").write_text(json.dumps(C, indent=1))
    print(json.dumps({k: v for k, v in C.items() if k not in ("objects",)}))


def compute(a) -> tuple[dict, list[dict]]:
    """Everything the tables need, from the fetched files and the flags: both populations, both clusterings."""
    cmap = MC.category_map(MP.read_split(a.split))
    kc_all, sc_all = FS.read_csv(a.src / "kcal_inputs.csv"), FS.read_csv(a.src / "kcal_scenes.csv")
    fl = read_flags(a.flags)
    if {r["scene"] for r in fl} != set(cmap):
        raise SystemExit("REFUSED: the flag table does not cover exactly the DEV scenes of the split")
    ms = {"i": {r["scene"]: r["mass_suspect_chain"] for r in fl}, "ii": {r["scene"]: r["mass_suspect_ii"] for r in fl}}
    for k in ("kcal_inputs", "kcal_scenes"):                                              # population (i) must be the rows as the chain wrote them
        orig = kc_all if k == "kcal_inputs" else sc_all
        again = with_flag(orig, ms["i"])
        bad = [1 for x, y in zip(orig, again) for c in ("mass_suspect", "any_mass_suspect", "kcal_pop") if x.get(c) != y.get(c)]
        if bad:
            raise SystemExit(f"REFUSED: the chain's flags in {k}.csv are not reproduced by the flag table ({len(bad)} cells)")
    res: dict = {"B": a.boot, "populations": POP_LABEL, "category": {}, "scene": {}}
    for clus, cm in (("category", cmap), ("scene", None)):
        for w in POPS:
            res[clus][w] = mass_tables(with_flag(kc_all, ms[w]), with_flag(sc_all, ms[w]), cm, a.boot)
    res["by_category"] = {w: by_category_mass(with_flag(kc_all, ms[w]), cmap) for w in POPS}
    items = FS.read_csv(a.src / "rows_items.csv")
    strata = MC.strata_of_scene(MP.read_split(a.split), MP.read_objects(a.objects), items)
    res["strata"] = {w: strata_mass(with_flag(kc_all, ms[w]), cmap, strata, a.boot) for w in POPS}
    res["flag_counts"] = flag_counts(fl)
    return res, fl


def cmd_tables(a) -> None:
    res, fl = compute(a)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "mass_two_populations.json").write_text(json.dumps(res, indent=1, default=float))
    md = ["# MASS error on two populations (MetaFood3D arms, 51 DEV scenes of EASY-single; development assets, nothing tuned or selected)", "",
          "Population (i) is the chain's own mass population; population (ii) keeps the objects that carry only the audit flag `atwater` (planner's addition of 2026-12-05, made after the run and before any number on (ii)).  "
          "The KCAL tables are not in this file: they stay on population (i) (`cat/tables.md`).", "",
          "## Which objects each flag removes", "", counts_md(res["flag_counts"])]
    for clus, unit in (("category", "food category"), ("scene", "scene")):
        T = {w: res[clus][w] for w in POPS}
        md += [overall_md(T, fl, f"Overall, {unit}-clustered percentile bootstrap (B = {res['B']}, seed 0 per statistic)" + ("" if clus == "category" else ": comparison with the declared clustering"), unit)]
    md += ["## By category: median mass APE % (n of the mass population), five automatic arms", "",
           by_category_md(res["by_category"]["i"], res["by_category"]["ii"], ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")),
           "## By category: median mass APE % (n of the mass population), diagnostic rows", "",
           by_category_md(res["by_category"]["i"], res["by_category"]["ii"], ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")),
           "## By stratum (category-clustered percentile bootstrap)", "", strata_md(res["strata"])]
    (a.out / "mass_two_populations.md").write_text("\n".join(md))
    with open(a.out / "by_category_two_pop.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "arm", "n_mass_pop_i", "median_mass_ape_i", "n_mass_pop_ii", "median_mass_ape_ii"])
        for x, y in zip(res["by_category"]["i"], res["by_category"]["ii"]):
            w.writerow([x["category"], x["arm"], x["n_mass_pop"], x["median_mass_ape"], y["n_mass_pop"], y["median_mass_ape"]])
    print(f"tables -> {a.out} (B = {a.boot}); populations i / ii: {res['flag_counts']['mass_population_i']} / {res['flag_counts']['mass_population_ii']}")


def _close(x, y, tol: float = 1e-9) -> bool:
    return (x is None and y is None) or (x is not None and y is not None and (abs(float(x) - float(y)) <= tol * max(1.0, abs(float(y))) or (x != x and y != y)))


def cmd_check(a) -> None:
    """Independent numpy recomputation of every point value of mass_two_populations.json from the fetched rows and the flag table, and the reproduction of the chain's own tables for population (i)."""
    J = json.loads((a.pop2 / "mass_two_populations.json").read_text())
    fl = {r["scene"]: r for r in read_flags(a.flags)}
    kc = [r for r in FS.read_csv(a.src / "kcal_inputs.csv") if r["role"] == "scored" and r["label"] == "auto"]
    sc = [r for r in FS.read_csv(a.src / "kcal_scenes.csv") if r["label"] == "auto"]
    cmap = {s: r["category"] for s, r in fl.items()}
    bad: list[str] = []
    n_cmp = 0
    keyof = {"i": "mass_suspect_chain", "ii": "mass_suspect_ii"}
    arms = sorted({r["arm"] for r in kc})
    first = arms[0]
    for w in POPS:
        key = keyof[w]
        # mass_stats: the population is chosen once from the first arm's rows (kcal_ok, not flagged, mass_ape present)
        keep = {r["scene"] for r in kc if r["arm"] == first and r["kcal_ok"] == "1" and int(fl[r["scene"]][key]) == 0 and r["mass_ape"] != ""}
        plate_keep = {r["scene"] for r in sc if r["arm"] == first and int(float(r["kcal_ok"])) == 1 and int(fl[r["scene"]][key]) == 0 and r["true_mass_g"] != ""}
        for arm in arms:
            rows = [r for r in kc if r["arm"] == arm and r["scene"] in keep]
            ape = np.array([float(r["mass_ape"]) for r in rows])
            sg = np.array([float(r["mass_signed"]) for r in rows if float(r["found"]) > 0])
            prow = [r for r in sc if r["arm"] == arm and r["scene"] in plate_keep]
            pm, tm = np.array([float(r["pred_mass_g_all"]) for r in prow]), np.array([float(r["true_mass_g"]) for r in prow])
            exp = {"n": len(rows), "ape": float(np.median(ape)), "signed": float(np.median(sg)), "plate_n": len(prow), "plate_ape": float(np.median(100 * np.abs(pm / tm - 1))), "plate_signed": float(np.median(100 * (pm / tm - 1)))}
            for clus in ("category", "scene"):
                m, p = J[clus][w]["mass"]["arms"][arm], J[clus][w]["plate_mass"]["arms"][arm]
                got = {"n": m["n_items"], "ape": m["median_mass_ape"][0], "signed": m["median_mass_signed_found"][0], "plate_n": p["n_scenes"], "plate_ape": p["median_plate_mass_ape"][0], "plate_signed": p["median_plate_mass_signed"][0]}
                for k in exp:
                    n_cmp += 1
                    if not _close(exp[k], got[k]):
                        bad.append(f"{clus} {w} {arm} {k}: independent {exp[k]} vs table {got[k]}")
            # by category
            for cat in sorted(set(cmap.values())):
                cr = [r for r in rows if cmap[r["scene"]] == cat]
                row = next(x for x in J["by_category"][w] if x["category"] == cat and x["arm"] == arm)
                n_cmp += 2
                if row["n_mass_pop"] != len(cr) or not _close(float(np.median([float(r["mass_ape"]) for r in cr])) if cr else None, row["median_mass_ape"]):
                    bad.append(f"by_category {w} {cat} {arm}")
    # population (i) must reproduce the chain's own tables (valdev_table on the same rows, category- and scene-clustered)
    repro = {}
    for clus, d in (("category", a.src / "cat"), ("scene", a.src / "tables_scene")):
        p = d / "tables.json"
        if not p.exists():
            repro[clus] = "not checked (file missing)"
            continue
        T = json.loads(p.read_text())
        ok = True
        for blk in ("mass", "mass_incl_suspect", "plate_mass"):
            mine = J[clus]["i"][blk] if blk != "mass_incl_suspect" else J[clus]["i"]["mass_incl_suspect"]
            if json.dumps(mine, sort_keys=True, default=float) != json.dumps(T[blk], sort_keys=True, default=float):
                ok = False
                bad.append(f"population (i) does not reproduce {d.name}/tables.json block {blk}")
        repro[clus] = ok
    out = {"point_values_compared": n_cmp, "mismatches": bad, "population_i_reproduces_the_chains_tables": repro, "ok": not bad}
    (a.pop2 / "check.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out)[:1500])
    if bad:
        raise SystemExit(1)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["flags", "tables", "check"])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--split", type=Path)
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--audit", type=Path)
    ap.add_argument("--objects", type=Path)
    ap.add_argument("--flags", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--pop2", type=Path)
    ap.add_argument("--boot", type=int, default=FS.B_DEFAULT)
    a = ap.parse_args(argv)
    if a.cmd == "flags":
        cmd_flags(a)
    elif a.cmd == "tables":
        cmd_tables(a)
    else:
        cmd_check(a)


if __name__ == "__main__":
    main()
