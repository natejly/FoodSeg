#!/usr/bin/env python3
"""Stage K7b: shared set-up of the development lines with version 2 (amendment A4 item 7), version 2, after the look.

Truth: only the 243 allowed objects, through `par_kcal_v2.load_union` (the 46 weighed DEV objects, 27 development meshes and 19 held-out meshes of G2, are all in U2).  Tables for
each of the 46 objects, each built WITHOUT the scored object:
  t_v1f  the table of version 1 as stage K6 used it: a development object gets `par_kcal_price.build_table(version-1 population, exclude_ids=[id])`, a G2 object the frozen table
         of version 1 (read from results/par_kcal/frozen/table.json); gate: reproduces the cells of results/par_kcal/k6/c_cells.csv exactly;
  t_v1l  version 1 with its table rebuilt without the scored object for ALL 46 objects (`par_kcal_price.build_table(..., exclude_ids)` on the version-1 population = the 166
         development objects without mass_suspect, version-1 families); for a G2 object this is the frozen table again, so V1L equals V1F (gate);
  t_v2   `par_kcal_v2.build_table_v2(U2 objects, exclude_ids=[id])` (mass-ok population, 55 rows less the categories that the object alone made).
The families used as clusters of the bootstrap are those of section 6 (development objects: the merge map applied to the 184 development categories; G2 objects: the map applied to
the 59 held-out categories), so that V1F reproduces section 6; they differ from the family labels of U2 for five objects (Sweet Potato and Tomato slice objects), counted in the gates.
"""
import csv
import json
import math
from collections import Counter
from pathlib import Path

import k6_common as K
from eval import par_kcal_e100 as E100  # noqa: F401
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_rows as R
from eval import par_kcal_truth as T
from eval import par_kcal_v2 as V

ROOT = T.ROOT
RES = ROOT / "results" / "par_kcal"
OUT = RES / "k7"
SCR = Path("/home/nate/data/foodseg_par/kcal")
ITEMS_CSV = SCR / "k6" / "dev_items_for_par.csv"
ARM_CSVS = (SCR / "k6" / "dev_arm_volumes.csv", SCR / "k6" / "dev_added_arm_volumes.csv")
ITEMS_SHA = "c890a6ddf4c220a65368280d2b366a7d5e33754e5deb0881632ba9639492aeb7"
ARM_SHA = {"dev_arm_volumes.csv": "6d62e4b7757f5a93f6689f3549415dd5a79b430bf476a8baba305dfadf32e0a2", "dev_added_arm_volumes.csv": "3d75816bb716ed3c20c7f283dd28a66e1d685fca9b77a54956b7386f0e724d77"}
TITLE = "version 2, after the look"
ARMS = ("BASE", "FROZEN1", "CAP", "SEG", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")          # tables: BASE and FROZEN1 first
T0_ARMS = ("BASE", "SEG", "GTM_T0", "ORN_T0")
GROUPS = (("W46", ("DEV27", "G2")), ("DEV27", ("DEV27",)), ("G2", ("G2",)))
LINES = ("primary", "all_weighed")
GROUP_TEXT = {"W46": "all 46 weighed development objects", "DEV27": "the 27 development objects (pool meshes of split train or val)", "G2": "the 19 held-out meshes of G2"}
LINE_TEXT = {"primary": "declared primary (no mass_suspect)", "all_weighed": "all weighed objects"}


def update_gates(part: str, d: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "gates_b.json"
    g = json.loads(p.read_text()) if p.exists() else {}
    g[part] = d
    p.write_text(H.jdump(g))


def rule_steps() -> tuple:
    """The steps in force by the rule of the freeze text, as written by k7_names_b.py."""
    return tuple(json.loads((OUT / "b_names_rule.json").read_text())["steps_in_force"])


def setup(want_tables: bool = True) -> dict:
    """FREEZE.json validated, U2 loaded, the 46 weighed objects joined to the item file by object id, the three tables of each object."""
    R.hermetic(None)
    freeze = H.validate_freeze()
    with V.guards_lifted(freeze):
        U = V.load_union(freeze)
    objs = U["objects"]
    byid = {o["id"]: o for o in objs}
    dev = [o for o in objs if o["origin"] == "development"]
    ho = [o for o in objs if o["origin"] != "development"]
    fam_dev, fam_ho = V.families_of_universe(dev), V.families_of_universe(ho)

    def k6_family(o):
        return fam_dev[o["category"]] if o["origin"] == "development" else fam_ho[o["category"]]

    dev1 = [dict(o, family=fam_dev[o["category"]]) for o in dev]
    prim166 = [o for o in dev1 if o["primary_v1"]]
    with open(ITEMS_CSV, newline="") as f:
        all_rows = list(csv.DictReader(f))
    srows = [r for r in all_rows if r["role"] == "scored"]
    obj_ids = sorted({r["object"] for r in srows})
    ids46 = [i for i in obj_ids if i in byid]
    ctx = {"freeze": freeze, "U": U, "objs": objs, "byid": byid, "dev": dev, "ho": ho, "dev1": dev1, "prim166": prim166, "all_rows": all_rows, "srows": srows, "obj_ids": obj_ids,
           "ids46": ids46, "k6_family": k6_family, "fam_dev": fam_dev, "fam_ho": fam_ho}
    ctx["group_of"] = {i: ("DEV27" if byid[i]["origin"] == "development" else "G2") for i in ids46}
    ctx["byid6"] = {i: dict(byid[i], family=k6_family(byid[i]), group=ctx["group_of"][i]) for i in ids46}       # the objects with the cluster labels of section 6
    ctx["frozen_table"] = json.loads(H.TABLE_JSON.read_text())
    ctx["hw1"] = json.loads(H.HALFWIDTHS_JSON.read_text())
    ctx["resid1"] = H.load_resid()
    ctx["volerr"] = H.load_volerr()
    ctx["hw2"] = json.loads((RES / "v2_candidate" / "halfwidths.json").read_text())
    ctx["resid2"] = V.load_resid_v2(RES / "v2_candidate" / "resid_true_volume.csv")
    if want_tables:
        ctx["t_v1f"] = {i: (P.build_table(prim166, exclude_ids=[i]) if ctx["group_of"][i] == "DEV27" else ctx["frozen_table"]) for i in ids46}
        ctx["t_v1l"] = {i: P.build_table(prim166, exclude_ids=[i]) for i in ids46}
        ctx["t_v2"] = {i: V.build_table_v2(objs, exclude_ids=[i]) for i in ids46}
    return ctx


def label_gate(ctx) -> dict:
    """The section-6 cluster labels against c_items.csv of stage K6 (per object), and against the family labels of U2."""
    c_items = K.read_csv(ROOT / "results" / "par_kcal" / "k6" / "c_items.csv")
    k6 = {r["object"]: (r["family"], r["group"]) for r in c_items}
    diff6 = [i for i in ctx["ids46"] if k6[i] != (ctx["byid6"][i]["family"], ctx["group_of"][i])]
    diff_u2 = [i for i in ctx["ids46"] if ctx["byid"][i]["family"] != ctx["byid6"][i]["family"]]
    return {"objects": len(ctx["ids46"]), "labels_differ_from_k6_c_items": len(diff6), "labels_differ_from_the_u2_labels": len(diff_u2), "u2_label_differs_objects": diff_u2,
            "pass": bool(not diff6 and len(ctx["ids46"]) == 46)}


def truth_gate(ctx) -> dict:
    """The truth of the 46 objects (mass, kcal, volume) against the item file's true volume and the K6 item file's truth columns."""
    c_items = K.read_csv(ROOT / "results" / "par_kcal" / "k6" / "c_items.csv")
    k6 = {r["object"]: r for r in c_items}
    worst, worst_kcal = 0.0, 0.0
    nm_bad = 0
    for i in ctx["ids46"]:
        o, r = ctx["byid"][i], k6[i]
        worst = max(worst, abs(o["mass_g"] - float(r["mass_true"])) / o["mass_g"], abs(o["volume_ml"] - float(r["true_vol"])) / o["volume_ml"])
        kc = float(r["kcal_true"]) if r["kcal_true"] != "" else None
        okc = o["kcal"] if math.isfinite(o["kcal"]) else None
        if (kc is None) != (okc is None):
            worst_kcal = max(worst_kcal, 1.0)
        elif kc is not None:
            worst_kcal = max(worst_kcal, abs(kc - okc) / okc)
        nm_bad += int(P.norm_name(o["name"]) != P.norm_name(r["true_name"]))
        if int(o["mass_suspect"]) != int(float(r["mass_suspect"])):
            worst = max(worst, 1.0)
    return {"objects": len(ctx["ids46"]), "max_relative_difference_mass_and_volume_vs_k6_items": worst, "max_relative_difference_kcal_vs_k6_items": worst_kcal,
            "true_name_differs_after_normalisation": nm_bad, "pass": bool(worst < 1e-9 and worst_kcal < 1e-9 and nm_bad == 0)}
