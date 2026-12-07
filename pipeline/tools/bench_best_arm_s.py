"""bench_best_arm_s: population 4 of amendment A1 (the single-food development scenes through the full pipeline, section 2.4) and the quoted sections 7 (calories) and 8 (single foods, weighed real scans) of
docs/BENCH_BEST_ARM.md.  Reads only committed files; the arms are the committed module's (pipeline/eval/fullplates_thin.py, unchanged).

    PYTHONPATH=pipeline:. python3 pipeline/tools/bench_best_arm_s.py [--part all|quotes|pop4] [--B 10000] [--out results/bench_best_arm] [--doc docs/BENCH_BEST_ARM.md] [--no-doc]

Population 4: the committed development replay rows of the chain's own kept items on the 51 single-food development scenes (results/mf3d/tv/tv_rows_single_{frozen1,base}.csv; frozen configuration 1 at the low-ring
capture and the shipped chain at the standard capture, iPhone model only) joined to the benchmark's published scorer rows (results/mf3d/arms/rows_items.csv: truth, found flags, published volumes) by the
committed `FC.join_root` (amendment A1 of stage 2 is applied there), then `FC.prepare_frame`, `TH.attach_names`, `TH.make_cell(..., "K", ...)` and `TH.plate_frame_k`; statistics are those of
pipeline/tools/bench_best_arm.py with scenes and, next to them, food categories as clusters.  Identity first: R0 per item equals the published rows, the roles equal the identity tool's, the declared counts hold.
The 46 scenes of the volume-dial rows (results/voldial/round2b/r2b_sam_items.csv) are the part the blend's weights were chosen on.  True masks (the ceiling for the masks): the volume-dial study's own
true-mask rows (results/voldial/round2b/r2b_items.csv: ground-truth masks, rung B, stock knob set; 46 scenes, both sensor models, both captures) go through the G route of the same module
(`TH.make_cell(..., "G", ...)`); the other 5 scenes have no true-mask rows in the files this sheet may read.  Nothing of results/voldial/test* is opened.
Quoted sections: lines are copied from the committed documents by this script, with the source lines and the commit of the source printed; nothing is recomputed and no file of the held-out single-food scoring is opened.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from tools import bench_best_arm as BB
from tools import bench_best_arm_g as BG
from eval import voldial_r2b as VR
from eval import voldial_score as VS

REPO, OUT, DOC = BB.REPO, BB.OUT, BB.DOC
TH, FC = BB.TH, BB.FC
ARMS = ("R0", "C2", "C1", "T2_C1")
PAIRS = (("T2_C1", "R0"), ("C1", "R0"), ("T2_C1", "C1"))
NAME = BB.ARM_NAME
ROOTS4 = (("frozen1", "FROZEN1", "low-ring capture (T2), frozen configuration 1"), ("base", "BASE", "standard capture (T0), the shipped chain"))
PARTS = (("all", "all development scenes"), ("in46", "the scenes of the volume-dial rows (in-sample for the blend's weights)"), ("out5", "the scenes that are not in the volume-dial rows (not used for the weights)"))
SOURCES_S = ("results/mf3d/tv/tv_rows_single_frozen1.csv", "results/mf3d/tv/tv_rows_single_base.csv", "results/mf3d/tv/identity_items_single_frozen1.csv", "results/mf3d/tv/identity_items_single_base.csv",
             "results/mf3d/arms/rows_items.csv", "results/voldial/round2b/r2b_sam_items.csv", "docs/MF3D_SINGLE.md", "results/voldial/round2b/r2b_items.csv", "results/voldial/round1/r1_items.csv",
             "results/voldial/round2a/tables/ranked_all.csv", "results/mf3d/arms/cat/rows_items.csv")
QUOTED_DOCS = ("docs/FULL_PLATES_KCAL.md", "docs/VOL_DIAL.md", "docs/FULL_PLATES.md")
TRUE_SRC, TRUE_SRC_R1, SCORES_SRC, CAT_SRC = ("results/voldial/round2b/r2b_items.csv", "results/voldial/round1/r1_items.csv", "results/voldial/round2a/tables/ranked_all.csv", "results/mf3d/arms/cat/rows_items.csv")
TRUE_CELLS = (("T0", "ip"), ("T0", "v3b"), ("T2", "ip"), ("T2", "v3b"))
CAP_TAG = {"T0": "base", "T2": "frozen1"}
CAP_NAME = {"T0": "standard capture (T0)", "T2": "low-ring capture (T2)"}
SENSOR_NAME = {"ip": "iPhone LiDAR model", "v3b": "second sensor model"}
SCORE_ROWS = {"R0": "stock|stock", "C2": "plane|stock", "C1": "blend|w0.75"}     # the arms' configurations in ranked_all.csv (ground-truth masks, context T0, population all)
SAID_SCORES = {"R0": 16.1, "C2": 7.7, "C1": 7.0}                                  # amendment A1, expectation (g)
FOOT_COLS = ("b_footprint_surv_cm2", "b_footprint_true_cm2", "b_footprint_cand_cm2")
READINGS = (("like-for-like (the iPhone model's true-mask median on the same 46 scenes)", "d46"),
            ("the study's own score (the larger of the two sensor models' true-mask medians), pipeline masks on the same 46 scenes", "dmax"),
            ("the pipeline's median on all 51 scenes against the iPhone true-mask median on 46", "d51"))      # the three readings of "its true-mask value" in expectation (h); the key names the difference in h1
NUMWORD = {0: "none", 1: "one", 2: "two", 3: "three"}
INTRO4 = ("Population 4 of amendment A1 (section 0.A1): the single-food development scenes (one food alone on a plate) through the full pipeline, with the chain's own masks and names, at the standard capture "
          "(the shipped chain, BASE) and at the low-ring capture (frozen configuration 1, FROZEN1), under the iPhone LiDAR model. The rows are the committed development replay in `results/mf3d/tv/` (its README "
          "says how they were made and checked) joined to the benchmark's published scorer rows `results/mf3d/arms/rows_items.csv`; the arms are computed by the committed module `eval.fullplates_thin` as on the "
          "plates, and amendment A1 of stage 2 (a plane volume that is empty where the envelope is not above zero) is applied by the committed join `eval.fullplates_chain.join_root`. **In-sample for the blend's "
          "weights:** the owner chose the blend's weights on the development scenes of the volume-dial study, and the scenes of its rows are the part marked in-sample; the other scenes were not used for the "
          "weights and are shown separately. Every scene has been looked at before: DEVELOPMENT, descriptive. Error as in section 2 (strict per item); intervals are 95 % percentile bootstrap intervals with scenes as "
          "clusters (the first scorer's routine) and, next to them, with food categories as clusters (as the single-food studies used). A scene holds one food, so the scene total differs from the item only where the "
          "chain kept an extra item. **Second sensor model: no rows** (no chain run exists under it). **True masks (the ceiling for the masks):** the volume-dial study's own true-mask rows (`results/voldial/round2b/r2b_items.csv`) hold the three volumes for 46 of the 51 scenes, under both sensor models and both captures, and are computed below by the same module's true-mask route; **the other 5 scenes have no true-mask rows in these files** (the study scored them after its freeze in the held-out scoring's folder, which this sheet does not open; nothing was run to make them). The held-out single-food objects "
          "are not touched; their one scoring is quoted in section 8.")
INTRO7 = ("Stage 5 (`docs/FULL_PLATES_KCAL.md`) prices the volumes of every arm into calories per plate with two price paths: K, the chain's own prices (the item's name decides the price), and E, exact calories per "
          "mL of the true food. This section quotes stage 5's headline next to R0 and C1 for T2(C1): nothing is recomputed here, and the source's own labels stand (for instance 'sixth use of these rows' where the "
          "held-out families enter). The unit is the median per-plate calorie error in percent with a 95 % interval (scenes as clusters); the second table of each pair is the difference to R0 in points (arm "
          "minus R0, paired). Label: DEVELOPMENT, descriptive; simulated scans only; no calorie number of this sheet is a confirmatory number. "
          "After the stage 5 tables the sheet quotes the calorie tables of the rehearsal of the parallel session's calorie lines on the volumes of R0 and T2(C1) (`docs/S18_REHEARSAL.md`, section 4); they have a block of their own below, with their own sources.")
INTRO8 = ("The held-out single-food objects were scored once, with the blend frozen beforehand; that scoring is quoted from `docs/VOL_DIAL.md` with its label, and no file of it is opened by this sheet. The two weighed "
          "real scans (kiwi and sweet potato in two scans; truth = weighed mass over handbook density) are quoted from `docs/FULL_PLATES.md`. The arms there are R0 (the shipped gate), C2 (plane closing) and C1 "
          "(the blend). **T2(C1) has no rows on the held-out single foods and none on the real scans:** the thin-sheet cap was computed on simulated plates and on the single-food development scenes only "
          "(population 4, section 2.4).")


def fmt(x, nd: int = 1) -> str:
    return BG.fmt(x, nd)


def iv(m, lo, hi) -> str:
    return BG.iv(m, lo, hi)


# ------------------------------------------------------------------------------------------------------------------------------ population 4
def build_root(tag: str, arm: str, prior, items_all: pd.DataFrame) -> tuple:
    root = f"single_{tag}"
    tv = pd.read_csv(REPO / f"results/mf3d/tv/tv_rows_single_{tag}.csv", low_memory=False, dtype={"scene": str})
    items = items_all[items_all["arm"] == arm].sort_values(["scene", "gid"]).reset_index(drop=True)
    fam = {(s, int(g)): f for s, g, f in zip(items["scene"], items["gid"], items["family"])}

    def derive(missing):
        return pd.DataFrame({"family": [fam[(s, int(g))] for s, g in zip(missing["scene"], missing["gid"])], "hold": [0] * len(missing)})

    empty = pd.DataFrame({"scene": pd.Series([], dtype=object), "item_id": pd.Series([], dtype="int64"), "family": pd.Series([], dtype=object), "hold": pd.Series([], dtype="int64"),
                          "true_vol_ml": pd.Series([], dtype=float), "geom_vol_ml": pd.Series([], dtype=float), "dual_v_carve": pd.Series([], dtype=float), "dual_v_plane": pd.Series([], dtype=float)})
    rr, nonrow, facts = FC.join_root(root, tv, items, empty, derive=derive)
    lut = {(root, str(s), int(c)): n for s, c, n in zip(tv["scene"], tv["chain_item_id"], tv["item_name"])}
    frame = TH.attach_names(FC.prepare_frame(rr, "SINGLE"), lut)
    cell = TH.make_cell(f"S/{tag}", "K", "val", "ip", frame, prior)
    pf, _, extra_scenes = TH.plate_frame_k(cell, nonrow, prior)
    f = cell.frame
    p = {"key": tag, "cell": cell, "frame": f, "vt": f["vt"].to_numpy(float), "found": f["found"].to_numpy(bool), "scene": f["scene"].astype(str).to_numpy(object), "category": f["family"].astype(str).to_numpy(object),
         "arms": {a: np.asarray(cell.outs[a], float) for a in ARMS}, "affected": np.asarray(cell.aff["T2_C1"], bool), "pf": pf, "nonrow": nonrow, "extra_scenes_changed": sorted(extra_scenes.get("T2_C1", set()))}
    facts = {k: v for k, v in facts.items() if k in ("scored_items", "found", "missed", "hold_items", "plates", "chain_rows", "chain_rows_that_are_rows", "nonrow_chain_rows")}
    return p, facts, items


def identity_checks_s(roots: dict, items_all: pd.DataFrame, dial: set) -> list:
    checks: list = []
    for tag, arm, _ in ROOTS4:
        p, facts, items = roots[tag]
        f = p["frame"]
        mine = pd.DataFrame({"scene": p["scene"].astype(str), "ape": BB.SP.ape(p["arms"]["R0"], p["vt"]), "v": p["arms"]["R0"], "found": p["found"], "gid": p["cell"].src["gid"].astype(int).to_numpy()})
        j = mine.merge(items[["scene", "gid", "ape", "V_hat", "found"]].rename(columns={"ape": "ape_pub", "found": "found_pub"}), on=["scene", "gid"], how="outer", indicator=True)
        keys_ok = bool((j["_merge"] == "both").all()) and not mine.duplicated(["scene", "gid"]).any()
        d_ape = BB._max_abs(j["ape"], j["ape_pub"]) if keys_ok else float("inf")
        found_ok = bool(keys_ok and (j["found"].astype(int).to_numpy() == j["found_pub"].astype(int).to_numpy()).all())
        fnd = j[j["found"].fillna(False).astype(bool)] if keys_ok else j.iloc[:0]
        rel_v = float(np.max(np.abs(fnd["v"].to_numpy(float) - fnd["V_hat"].to_numpy(float)) / np.maximum(np.abs(fnd["v"].to_numpy(float)), 1e-12))) if keys_ok and len(fnd) else float("inf")
        BB._add(checks, f"s.items_{tag}", f"R0 per item of {arm} equals the benchmark's published scorer rows (results/mf3d/arms/rows_items.csv): same {len(items)} items, same found flags, strict error equal to "
                f"{BB.TOL_ABS}, volumes of found items equal (relative 1e-9)", keys_ok and found_ok and d_ape <= BB.TOL_ABS and rel_v <= 1e-9, items=int(len(mine)), published_items=int(len(items)),
                max_abs_diff_ape=d_ape, max_rel_diff_volume=rel_v)
        ident = pd.read_csv(REPO / f"results/mf3d/tv/identity_items_single_{tag}.csv", low_memory=False)
        roles = ident["role"].astype(str).value_counts().to_dict() if "role" in ident.columns else {}
        ok = (roles.get("scored", -1) == len(items) == facts["scored_items"] and roles.get("extra", -1) == len(p["nonrow"]) == facts["nonrow_chain_rows"]
              and facts["chain_rows"] == facts["chain_rows_that_are_rows"] + facts["nonrow_chain_rows"] and facts["hold_items"] == 0)
        BB._add(checks, f"s.roles_{tag}", f"the join of {arm}'s chain rows to the published rows has as many scored and extra items as the identity tool's role column (results/mf3d/tv/identity_items_single_{tag}.csv), "
                "every chain row is a scored or an extra item, and no item is of a held-out family", ok, roles=roles, **facts)
    a, b = (set(zip(roots[t][0]["scene"], roots[t][0]["cell"].src["gid"].astype(int))) for t in ("frozen1", "base"))
    scenes = set(roots["frozen1"][0]["scene"])
    cats = items_all[items_all["arm"] == "FROZEN1"].drop_duplicates("scene").set_index("scene")["family"]
    BB._add(checks, "s.declared_counts", "the two captures hold the same scored items; the scenes are the 51 development scenes in 22 categories, and the scenes of the volume-dial rows among them are 46 in 21 categories (amendment A1)",
            a == b and len(a) == 51 and len(scenes) == 51 and cats.nunique() == 22 and len(scenes & dial) == 46 and cats[sorted(scenes & dial)].nunique() == 21, scored=len(a), scenes=len(scenes),
            categories=int(cats.nunique()), dial_scenes=len(scenes & dial), dial_categories=int(cats[sorted(scenes & dial)].nunique()))
    return checks


def stats_root(p: dict, dial: set, cat_of_scene: dict, B: int) -> dict:
    scene, cat, pf = p["scene"], p["category"], p["pf"]
    pf_scene = pf["scene"].astype(str).to_numpy(object)
    pf_cat = np.array([cat_of_scene[s] for s in pf_scene], dtype=object)
    inn = np.isin(scene.astype(str), list(dial))
    masks = {"all": np.ones(len(scene), bool), "in46": inn, "out5": ~inn}
    out = {}
    for part, m in masks.items():
        if not m.any():
            out[part] = None
            continue
        pm = np.isin(pf_scene, list(set(scene[m])))
        r = {"scenes": int(len(set(scene[m]))), "categories": int(len(set(cat[m]))), "items": int(m.sum()), "found": int(p["found"][m].sum()), "cap_changes_items": int(p["affected"][m].sum()),
             "arms": {}, "plate": {}, "paired": {}}
        for lab, labels, plabels in (("scene", scene, pf_scene), ("category", cat, pf_cat)):
            r["arms"][lab] = {a: BB.item_stats(p["arms"][a][m], p["vt"][m], p["found"][m], labels[m], B) for a in ARMS}
            pfx = pf[pm].reset_index(drop=True).assign(scene=plabels[pm])
            r["plate"][lab] = {a: BB.plate_stats(pfx, a, B) for a in ARMS}
            r["paired"][lab] = {f"{a}_vs_{ref}": BB.paired_stats(p["arms"][a][m], p["arms"][ref][m], p["vt"][m], labels[m], B) for a, ref in PAIRS}
        out[part] = r
    return out


def expectations_s(res: dict, tr: dict, committed: dict) -> list:
    """Expectations (g), (h), (i) of amendment A1, judged mechanically; every verdict says which half or reading it speaks of."""
    out = []
    mine = {a: max(tr[("T0", s)]["arms"]["scene"][a]["median"] for s in ("ip", "v3b")) for a in SCORE_ROWS}
    diff = max(abs(mine[a] - committed[a]["score"]) for a in SCORE_ROWS)
    g_ok = bool(diff <= BB.TOL_ABS and all(round(mine[a], 1) == SAID_SCORES[a] for a in SCORE_ROWS))
    out.append({"id": "g", "text": "identity: with the true masks at the standard capture the sheet reproduces the committed scores of the volume-dial study on the 46 scenes (the score is the larger of the two sensor models' medians: shipped gate 16.1, plane closing 7.7, blend 7.0)",
                "held": g_ok, "values": {"shipped gate (R0), larger of the two models' medians": mine["R0"], "plane closing (C2)": mine["C2"], "blend (C1)": mine["C1"]},
                "verdict": ("held" if g_ok else "FAILED") + f": with the true masks at the standard capture on the 46 scenes the larger of the two sensor models' medians is {mine['R0']:.2f} % for the shipped gate, {mine['C2']:.2f} % for plane closing and {mine['C1']:.2f} % for the blend; "
                           f"the committed scores (`{SCORES_SRC}`, ground-truth masks, T0, 46 items in 21 categories) are {committed['R0']['score']:.2f}, {committed['C2']['score']:.2f} and {committed['C1']['score']:.2f}; largest difference {diff:.1e} points; rounded to one decimal "
                           f"{round(mine['R0'], 1)}, {round(mine['C2'], 1)}, {round(mine['C1'], 1)} (the amendment says 16.1, 7.7, 7.0)"})
    lo = res["frozen1"]["all"]
    c1_low, r0_low = lo["arms"]["scene"]["C1"]["median"], lo["arms"]["scene"]["R0"]["median"]
    half2 = bool(7.0 <= c1_low <= 10.0 and c1_low < r0_low)
    h1 = {}
    for cap in ("T0", "T2"):
        p46, p51 = (res[CAP_TAG[cap]][k]["arms"]["scene"]["C1"]["median"] for k in ("in46", "all"))
        t_ip = tr[(cap, "ip")]["arms"]["scene"]["C1"]["median"]
        t_max = max(tr[(cap, s)]["arms"]["scene"]["C1"]["median"] for s in ("ip", "v3b"))
        h1[cap] = {"p46": p46, "p51": p51, "t_ip": t_ip, "t_max": t_max, "d46": p46 - t_ip, "d51": p51 - t_ip, "dmax": p46 - t_max}
    rd_cap = {name: {c: bool(abs(h1[c][key]) <= 2.0) for c in h1} for name, key in READINGS}
    rd = {name: all(v.values()) for name, v in rd_cap.items()}
    half1 = True if all(rd.values()) else (False if not any(rd.values()) else None)
    where = "ABOVE the declared range of 7 to 10 %" if c1_low > 10.0 else ("BELOW the declared range of 7 to 10 %" if c1_low < 7.0 else "inside the declared range of 7 to 10 %")
    nums = (f"standard capture / low-ring capture: pipeline masks on the 46 scenes {h1['T0']['p46']:.2f} / {h1['T2']['p46']:.2f} % (on all 51: {h1['T0']['p51']:.2f} / {h1['T2']['p51']:.2f} %); true masks, iPhone model {h1['T0']['t_ip']:.2f} / {h1['T2']['t_ip']:.2f} %, "
            f"larger of the two models {h1['T0']['t_max']:.2f} / {h1['T2']['t_max']:.2f} %")
    capw = {"T0": "the standard capture", "T2": "the low-ring capture"}
    readings = "; ".join(f"({k + 1}) {name}: {h1['T0'][key]:+.2f} / {h1['T2'][key]:+.2f} points, " + ("within 2 points at both captures" if rd[name] else "more than 2 points off at " + " and ".join(capw[c] for c in h1 if not rd_cap[name][c]))
                         for k, (name, key) in enumerate(READINGS))
    n_hold, fails_low, fails_std = sum(rd.values()), sum(not v["T2"] for v in rd_cap.values()), sum(not v["T0"] for v in rd_cap.values())
    fail_txt = (f"fails at the low-ring capture under {NUMWORD[fails_low]}" if fails_std == 0 else
                f"fails under {NUMWORD[3 - n_hold]} (at the standard capture under {NUMWORD[fails_std]}, at the low-ring capture under {NUMWORD[fails_low]})")
    first = ("held on every reading" if half1 is True else "FAILED on every reading" if half1 is False else
             "not decidable as declared: the amendment does not say which true-mask value is meant; of the three readings the sheet shows, it holds under " + NUMWORD[n_hold] + " and " + fail_txt)
    whole = "held" if half1 is True and half2 else ("FAILED" if (half1 is False or not half2) else "not decidable as declared")
    out.append({"id": "h", "text": "with the pipeline's masks the blend is within 2 points of its true-mask value at each capture, and at the low-ring capture it lies between 7 and 10 %, below the 12.6 % of frozen configuration 1 on the 51 scenes",
                "held": bool(half1 is True and half2), "values": {"C1 median at the low-ring capture, all 51 scenes, pipeline masks": c1_low, "R0 median at the low-ring capture, all 51 scenes": r0_low},
                "verdict": whole + ". " + f"Second half (at the low-ring capture the blend lies between 7 and 10 % and below R0's {r0_low:.2f} %): {'held' if half2 else 'FAILED'}: the blend's median is {c1_low:.2f} %, {where}; "
                           f"it is {'below' if c1_low < r0_low else 'NOT below'} R0's {r0_low:.2f} %, so the condition 'below R0' {'holds' if c1_low < r0_low else 'fails'} and the condition 'between 7 and 10 %' {'holds' if 7.0 <= c1_low <= 10.0 else 'fails'}. "
                           f"First half (within 2 points of its true-mask value at each capture): {first}. The three readings the sheet shows, as the blend's median with the pipeline's masks minus its true-mask value "
                           f"(standard capture / low-ring capture): {readings}. Medians, {nums}."})
    n = {t: res[t]["all"]["cap_changes_items"] for t in ("frozen1", "base")}
    nt = {f"{cap}_{sen}": tr[(cap, sen)]["cap_changes_items"] for cap, sen in TRUE_CELLS}
    out.append({"id": "i", "text": "the cap changes no item, or at most 2", "held": bool(all(v <= 2 for v in n.values())),
                "values": {"items changed, low-ring capture, pipeline masks": n["frozen1"], "items changed, standard capture, pipeline masks": n["base"], "items changed, true masks, largest of the four cells": max(nt.values())},
                "verdict": ("held" if all(v <= 2 for v in n.values()) else "FAILED") + f" for the pipeline's masks (the cap changes {n['frozen1']} of 51 scored items at the low-ring capture and {n['base']} of 51 at the standard capture); "
                           f"with the true masks it changes {', '.join(f'{v} ({k.replace(chr(95), chr(32))})' for k, v in nt.items())} of 46 items"})
    return out


def table_root(r: dict, tag: str, title: str) -> str:
    out = [f"**{title}** (iPhone LiDAR model; chain's masks and names; DEVELOPMENT; in-sample for the blend's weights on the in-sample part)", "",
           "| Part | Scenes (categories) | Items | Arm | Median error per item, % [95 %, scenes as clusters] | [95 %, categories as clusters] | Mean, % | Within 10 % | Median error of the scene total, % [scenes] | [categories] |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for part, label in PARTS:
        q = r[part]
        if q is None:
            out.append(f"| {label} | no rows | | | | | | | | |")
            continue
        for i, a in enumerate(ARMS):
            s, c = q["arms"]["scene"][a], q["arms"]["category"][a]
            ps, pc = q["plate"]["scene"][a], q["plate"]["category"][a]
            out.append(f"| {label if i == 0 else ''} | {str(q['scenes']) + ' (' + str(q['categories']) + ')' if i == 0 else ''} | {q['items'] if i == 0 else ''} | {NAME[a]} | {iv(s['median'], s['lo'], s['hi'])} | "
                       f"[{fmt(c['lo'])}, {fmt(c['hi'])}] | {fmt(s['mean'])} | {fmt(100 * s['le10'])} % | {iv(ps['plate_median'], ps['plate_lo'], ps['plate_hi'])} | [{fmt(pc['plate_lo'])}, {fmt(pc['plate_hi'])}] |")
    return "\n".join(out)


def table_paired4(res: dict) -> str:
    out = ["| Capture | Part | T2(C1) minus R0, points [scenes] ([categories]) | C1 minus R0 | T2(C1) minus C1 | Items the cap changes |", "|---|---|---|---|---|---|"]
    for tag, _, title in ROOTS4:
        for part, label in PARTS:
            q = res[tag][part]
            if q is None:
                continue
            cells = []
            for c in ("T2_C1_vs_R0", "C1_vs_R0", "T2_C1_vs_C1"):
                s, k = q["paired"]["scene"][c], q["paired"]["category"][c]
                cells.append(f"{iv(s['diff'], s['lo'], s['hi'])} ([{fmt(k['lo'])}, {fmt(k['hi'])}])")
            out.append(f"| {title} | {label} | " + " | ".join(cells) + f" | {q['cap_changes_items']} of {q['items']} |")
    return "\n".join(out)


def fact_sentence(res: dict) -> str:
    """One sentence of plain fact under the population-4 tables (amendment A7 item 2 of docs/VOL_DIAL.md: the owner chose the blend and the standard capture; the weight 0.75 is the pick of the rule of section 0.7, in-sample, on the DEV scenes)."""
    b, lo = res["base"], res["frozen1"]
    return (f"At the standard capture the blend's median error is {fmt(b['all']['arms']['scene']['C1']['median'])} % and at the low-ring capture {fmt(lo['all']['arms']['scene']['C1']['median'])} % on the same {b['all']['scenes']} scenes with the pipeline's masks, "
            f"and the blend's weight (0.75 on plane closing, the rule of section 0.7 applied in-sample at the standard capture, after the owner had chosen the blend and that capture) was picked on {b['in46']['scenes']} of them "
            f"(`docs/VOL_DIAL.md`, amendment A7 item 2; `results/voldial/round2a/tables/ranked_all.csv` holds 46 items in 21 categories).")


def interval_note(res: dict, cmp12: dict) -> str:
    s, c = (res["frozen1"]["all"]["arms"][k]["R0"] for k in ("scene", "category"))
    return (f"R0 at the low-ring capture on the 51 development scenes is printed with two intervals in section 2.4: {iv(s['median'], s['lo'], s['hi'])} with scenes as clusters (51 clusters) and {iv(c['median'], c['lo'], c['hi'])} with food categories as clusters (22 clusters). "
            f"`docs/MF3D_SINGLE.md` (line {cmp12['line']}) prints {cmp12['doc_median']} [{cmp12['doc_lo']}, {cmp12['doc_hi']}] for FROZEN1, categories as clusters. **The two category-clustered intervals are the same, so there is no difference to explain** "
            "(identity check `s.r0_interval_as_documented`: the same draws, B = 10 000 and seed 0 of the first scorer's `boot1`, which the single-food study ran on rows relabelled by category with `eval.mfa_cat relabel`; the same 51 scenes; the same 22 category labels "
            "(those of `results/mf3d/arms/cat/rows_items.csv` equal the sheet's for every row); the same error values (identity check `s.items_frozen1`)). "
            f"The pair [{fmt(c['lo'])}, {fmt(s['hi'])}] (the lower end of the category-clustered interval with the upper end of the scene-clustered one) is not an interval of either document: it comes from reading the two columns of one row together. "
            f"The two columns differ because the clusters differ ([{fmt(s['lo'])}, {fmt(s['hi'])}] with 51 scene clusters, [{fmt(c['lo'])}, {fmt(c['hi'])}] with 22 category clusters). Neither number was changed.")


def table_true(tr: dict) -> str:
    out = ["**True masks, the ceiling for the masks** (the 46 scenes of the volume-dial rows, which are in-sample for the blend's weights; ground-truth masks and names, rung B, stock knob set; DEVELOPMENT; "
           "the other 5 development scenes have no true-mask rows in the files this sheet reads, see section 10). A scene holds one item, so the scene total is the item.", "",
           "| Capture | Sensor model | Arm | Median error per item, % [95 %, scenes as clusters] | [95 %, categories as clusters] | Mean, % | Within 10 % | Items the cap changes |", "|---|---|---|---|---|---|---|---|"]
    for (cap, sen), q in tr.items():
        for i, a in enumerate(ARMS):
            s, c = q["arms"]["scene"][a], q["arms"]["category"][a]
            out.append(f"| {CAP_NAME[cap] if i == 0 else ''} | {SENSOR_NAME[sen] if i == 0 else ''} | {NAME[a]} | {iv(s['median'], s['lo'], s['hi'])} | [{fmt(c['lo'])}, {fmt(c['hi'])}] | {fmt(s['mean'])} | "
                       f"{fmt(100 * s['le10'])} % | {q['cap_changes_items'] if a == 'T2_C1' else ''} |")
    return "\n".join(out)


def write_prose_numbers(out: Path) -> None:
    """The three means of the opening paragraph at the precision printed there, with their arm labels, from headline.csv (full precision): the sentence names `T2(C1)`, `C1` and `R0`, and the number check anchors
    a printed number by a line of a file below results/bench_best_arm that holds it together with such a label."""
    h = pd.read_csv(BB.OUT / "headline.csv", float_precision="round_trip")
    lines = ["label,population,what,printed_mean_1dp,printed_median_1dp,full_mean,full_median,source"]
    for arm, label, what in (("C1", "C1", "the blend C1 volume"), ("T2_C1", "T2(C1)", "the blend with the thin-sheet cap T2(C1) volume"), ("R0", "R0", "the shipped volume R0")):
        r = h[(h["population"] == "P1_ip_all") & (h["arm"] == arm)]
        if len(r) != 1:
            raise BB.BenchError(f"headline.csv has {len(r)} rows for P1_ip_all and {arm}")
        m, md = float(r["mean"].iloc[0]), float(r["median"].iloc[0])
        lines.append(f"{label},P1_ip_all,{what}: mean and median strict error per item in percent,{m:.1f},{md:.1f},{m!r},{md!r},results/bench_best_arm/headline.csv")
    (out / "prose_numbers.csv").write_text("\n".join(lines) + "\n")


# ------------------------------------------------------------------------------------------------------------------------------ population 4, true masks
def _prep(d: pd.DataFrame, cap: str, sensor: str) -> pd.DataFrame:
    """The study's own selection (`eval.voldial_score.prepare`) of the true-mask rows (ground-truth masks, rung B, stock knob set) of one capture and sensor model, sorted by scene."""
    g = d[(d["masks"] == "gt") & (d["rung"] == "B") & (d["knob"] == "stock") & (d["capture"] == cap) & (d["sensor"] == sensor)]
    g, _ = VS.prepare(g, "DEV")
    return g.sort_values("scene", kind="stable").reset_index(drop=True)


def true_frame(d: pd.DataFrame, cap: str, sensor: str, foot: str = FOOT_COLS[0]) -> pd.DataFrame:
    """The true-mask rows in the columns that `TH.g_frame` reads. The three volumes are the study's own estimators (`VS.est_volume`: stock; carve and plane, the stock volume where one is missing). The rows hold no column called
    f_footprint_cm2: the footprint is read from the budget column `foot` and enters only the thin-sheet cap, which no name of these items can trigger (identity check `s.true_cap_footprint`)."""
    g = _prep(d, cap, sensor)
    return pd.DataFrame({"scene": g["scene"].astype(str).to_numpy(), "family": g["category"].astype(str).to_numpy(), "name": g["name"].astype(str).to_numpy(), "f_footprint_cm2": g[foot].astype(float).to_numpy(),
                         "height_med_mm": g["x_height_med_mm"].astype(float).to_numpy(), "true_vol_ml": g["true_vol_ml"].astype(float).to_numpy(), "geom_vol_ml": VS.est_volume(g, "stock"),
                         "dual_v_carve": VS.est_volume(g, "carve"), "dual_v_plane": VS.est_volume(g, "plane")})


def build_true(d: pd.DataFrame, prior, foot: str = FOOT_COLS[0]) -> dict:
    return {(cap, sen): TH.make_cell(f"S/true_{cap}_{sen}", "G", "val", sen, true_frame(d, cap, sen, foot), prior) for cap, sen in TRUE_CELLS}


def stats_true(cell, B: int) -> dict:
    f = cell.frame
    scene, cat, vt, found = f["scene"].to_numpy(object), f["family"].to_numpy(object), f["vt"].to_numpy(float), f["found"].to_numpy(bool)
    arms = {a: np.asarray(cell.outs[a], float) for a in ARMS}
    r = {"scenes": int(len(set(scene))), "categories": int(len(set(cat))), "items": int(len(scene)), "cap_changes_items": int(np.asarray(cell.aff["T2_C1"], bool).sum()), "arms": {}, "paired": {}}
    for lab, labels in (("scene", scene), ("category", cat)):
        r["arms"][lab] = {a: BB.item_stats(arms[a], vt, found, labels, B) for a in ARMS}
        r["paired"][lab] = {f"{a}_vs_{ref}": BB.paired_stats(arms[a], arms[ref], vt, labels, B) for a, ref in PAIRS}
    return r


def committed_scores() -> dict:
    """The committed scores of the volume-dial study (round 2a table `ranked_all.csv`: ground-truth masks, T0, all 46 DEV items): the larger of the two sensor models' medians per estimator."""
    r = pd.read_csv(REPO / SCORES_SRC)
    r = r[(r["masks"] == "gt") & (r["context"] == "T0") & (r["pop"] == "all")]
    out = {}
    for arm, cfg in SCORE_ROWS.items():
        x = r[r["config"] == cfg]
        v = x["insample_score"].to_numpy(float)
        if not len(v) or np.ptp(v) != 0.0 or set(x["n_items"]) != {46} or set(x["n_cats"]) != {21}:
            raise BB.BenchError(f"{SCORES_SRC}: no unique committed score for the configuration {cfg}")
        out[arm] = {"config": cfg, "score": float(v[0]), "n_items": 46, "n_cats": 21}
    return out


def identity_checks_true(true: dict, d: pd.DataFrame, d1: pd.DataFrame, dial: set, cat_of_scene: dict, pipe_scenes: set, prior) -> list:
    checks: list = []
    det, ok = {}, True
    for (cap, sen), cell in true.items():
        f = cell.frame
        sc = set(f["scene"])
        agree = all(cat_of_scene[s] == c for s, c in zip(f["scene"], f["family"]))
        det[f"{cap}_{sen}"] = {"items": int(len(f)), "scenes": len(sc), "categories": int(f["family"].nunique()), "scenes_are_the_dial_scenes": sc == dial, "categories_agree_with_the_pipeline_rows": bool(agree)}
        ok = ok and len(f) == 46 and len(sc) == 46 and f["family"].nunique() == 21 and sc == dial and agree and not f.duplicated("scene").any()
    BB._add(checks, "s.true_rows", "each of the four true-mask cells (T0 and T2, both sensor models) holds the 46 scenes of the volume-dial rows in 21 categories, one scored item per scene, with the food categories of the pipeline-mask rows; "
            "the other 5 development scenes have no true-mask rows in these files (rounds 1 to 2b)", bool(ok and len(pipe_scenes - dial) == 5), cells=det, scenes_without_true_rows=sorted(pipe_scenes - dial))
    cols = ["geom_vol_ml", "dual_v_carve", "dual_v_plane", "true_vol_ml", "height_med_mm", "f_footprint_cm2"]
    worst1 = 0.0
    for cap, sen in true:
        a, b = true_frame(d, cap, sen), true_frame(d1, cap, sen)
        worst1 = max(worst1, float(np.max(np.abs(a[cols].to_numpy(float) - b[cols].to_numpy(float)))) if a["scene"].tolist() == b["scene"].tolist() else float("inf"))
    BB._add(checks, "s.true_round1", f"round 1 of the volume-dial study ({TRUE_SRC_R1}) holds the same true-mask cells with the same three volumes, truth, height and footprint as round 2b (stock knob set): a second derivation of the inputs", worst1 <= BB.TOL_ABS, max_abs_diff=worst1)
    worst2 = 0.0
    for (cap, sen), cell in true.items():
        g = _prep(d, cap, sen)
        vs = g["v_stock"].astype(float).to_numpy()
        vc = np.where(np.isfinite(g["v_carve"].astype(float).to_numpy()), g["v_carve"].astype(float).to_numpy(), vs)
        vp = np.where(np.isfinite(g["v_plane"].astype(float).to_numpy()), g["v_plane"].astype(float).to_numpy(), vs)
        want = {"R0": vs, "C2": vp, "C1": VR.log_blend(vp, vc, 0.75)}
        worst2 = max([worst2] + [float(np.max(np.abs(np.asarray(cell.outs[a], float) - want[a]))) for a in want])
    BB._add(checks, "s.true_arms", "R0, C2 and C1 of the four cells equal the study's own estimators computed from the raw columns (stock volume; plane closing, the stock volume where it is missing; `eval.voldial_r2b.log_blend` of plane closing "
            "and the carve with weight 0.75 and floor 1 mL)", worst2 <= BB.TOL_ABS, max_abs_diff_ml=worst2)
    alt = {}
    for foot in FOOT_COLS[1:]:
        for (cap, sen), cell in true.items():
            c2 = TH.make_cell("alt", "G", "val", sen, true_frame(d, cap, sen, foot), prior)
            alt[f"{foot}/{cap}_{sen}"] = {"max_abs_diff_ml": float(np.max(np.abs(np.asarray(c2.outs["T2_C1"], float) - np.asarray(cell.outs["T2_C1"], float)))),
                                          "items_changed": int(np.asarray(c2.aff["T2_C1"], bool).sum()), "items_changed_main": int(np.asarray(cell.aff["T2_C1"], bool).sum())}
    BB._add(checks, "s.true_cap_footprint", "the rows hold no footprint column of the first scorer's kind, so the footprint enters the cap through a budget column (the surviving footprint); with each of the other two budget columns (true, candidate) T2(C1) and the items "
            "the cap changes are identical in all four cells", all(v["max_abs_diff_ml"] == 0.0 and v["items_changed"] == v["items_changed_main"] for v in alt.values()), alternatives=alt)
    return checks


def block_pop4(res: dict, exps: list, checks: list, roots: dict, cmp12: dict, tr: dict) -> str:
    parts = [table_root(res[t], t, title) for t, _, title in ROOTS4]
    parts.append(fact_sentence(res))
    parts.append("Paired differences of the medians (arm minus reference, points; scene-clustered 95 % interval, then the category-clustered one):\n\n" + table_paired4(res))
    ex = [f"scenes holding a kept extra item that the cap changes: {', '.join(roots[t][0]['extra_scenes_changed']) or 'none'} ({title})" for t, _, title in ROOTS4]
    parts.append("Items the cap changes are counted over the scored items; extras: " + "; ".join(ex) + ". " + f"R0 at the low-ring capture on all scenes: median {cmp12['mine']:.2f} %; the document `docs/MF3D_SINGLE.md` (line {cmp12['line']}) prints {cmp12['doc_median']} [{cmp12['doc_lo']}, {cmp12['doc_hi']}] for FROZEN1 (categories as clusters); this sheet's category-clustered interval is [{cmp12['mine_lo']:.1f}, {cmp12['mine_hi']:.1f}] (section 10).")
    parts.append(table_true(tr))
    out = ["| Expectation (amendment A1) | Statement | Values | Verdict |", "|---|---|---|---|"]
    for e in exps:
        vals = ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in e["values"].items())
        out.append(f"| ({e['id']}) | {e['text']} | {vals} | {e['verdict'] or ('held' if e['held'] else 'FAILED')} |")
    parts.append("\n".join(out))
    parts.append("Identity checks of population 4 (the generator stops if one fails):\n\n" + BB.block_identity(checks))
    return "\n\n".join(parts)


# ------------------------------------------------------------------------------------------------------------------------------ quotes
def _lines(rel: str) -> list:
    return (REPO / rel).read_text(encoding="utf-8").split("\n")


def _find(lines: list, prefix: str, start: int = 0) -> int:
    for k in range(start, len(lines)):
        if lines[k].startswith(prefix):
            return k
    raise BB.BenchError(f"quote: no line starts with {prefix!r}")


def _heading(lines: list, i: int) -> str:
    while i >= 0 and not re.match(r"#{1,6} ", lines[i]):
        i -= 1
    return lines[i].lstrip("# ").strip() if i >= 0 else ""


def _q(ls: list) -> str:
    return "\n".join(("> " + x) if x.strip() else ">" for x in ls)


def quote_kcal() -> str:
    rel = "docs/FULL_PLATES_KCAL.md"
    L = _lines(rel)
    i1, i2 = _find(L, "**order step 1, path K"), _find(L, "**order step 2: all plates of the first sealed set")
    end = _find(L, "<!-- end: kcal5_headline -->", i2)
    keep1 = [x for x in L[i1:i2] if x.startswith(("**order step 1", "| cell |", "|---", "| validation plates"))]
    c = BB.git("log", "-1", "--format=%h", "--", rel)
    return "\n\n".join([f"Sources: `{rel}` (commit {c}).",
                        f"Quoted unchanged from `{rel}`, section 5 (heading \"{_heading(L, i1)}\"), lines {i1 + 1} to {i2} (only the heading lines, the table headers and the row of the validation plates of order step 1) with the source's own labels:",
                        _q(keep1),
                        f"Quoted unchanged from `{rel}`, lines {i2 + 1} to {end} (order step 2: all plates of the first sealed set; the held-out families enter; the source labels it 'sixth use of these rows'):",
                        _q([x for x in L[i2:end]]).rstrip(">\n ")])


def quote_single() -> str:
    rel_v, rel_f = "docs/VOL_DIAL.md", "docs/FULL_PLATES.md"
    V, F = _lines(rel_v), _lines(rel_f)
    a = _find(V, "**What was scored.** The 28 TEST scenes")
    b = _find(V, "1. *Size of the error.* At T0 with GT masks the score of C1 is")
    c = _find(V, "3. *Difference to the shipped gate*")
    cv, cf = BB.git("log", "-1", "--format=%h", "--", rel_v), BB.git("log", "-1", "--format=%h", "--", rel_f)
    t = _find(F, "**Transfer check on the four real item-scan cells")
    h = _find(F, "APE in percent of every arm on the four cells", t)
    tab = [x for x in F[h + 1:h + 12] if x.startswith("|")][:6]
    cut = ["| " + " | ".join(cells[:4]) + " |" if k != 1 else "|---|---|---|---|" for k, cells in enumerate([[y.strip() for y in x.strip().strip("|").split("|")] for x in tab])]
    lim = _find(F, "Limit of every report of C1:")
    return "\n\n".join([f"Sources: `{rel_v}` (commit {cv}), `{rel_f}` (commit {cf}).",
                        f"**The held-out single-food objects** (the TEST scoring of the frozen arms, one event; quoted unchanged from `{rel_v}`, lines {a + 1}, {b + 1} and {c + 1}, under the headings \"{_heading(V, a)}\" and \"{_heading(V, b)}\"; "
                        "the numbers concern the blend C1 and the shipped gate R0, not T2(C1); nothing of this scoring is recomputed or opened here):",
                        _q([V[a], "", V[b], "", V[c]]),
                        f"**The two weighed real scans** (quoted unchanged from `{rel_f}`, lines {t + 1} and {h + 1} to {h + len(tab) + 1}, only the columns cell, R0, C2 and C1 of the source's table):",
                        _q([F[t], "", F[h], ""] + cut),
                        f"The source's limit of every report of C1 (`{rel_f}`, line {lim + 1}):", _q([F[lim]])])


# ------------------------------------------------------------------------------------------------------------------------------ the S18 calorie tables (quoted)
S18_DOC = "docs/S18_REHEARSAL.md"
S18_TABLES = (("all", "main"), ("all", "v3b_nom"), ("fit", "main"), ("fit", "v3b_nom"), ("fit", "val"))      # sections 4.1 to 4.5 of the rehearsal, in its order
S18_CSV = "results/s18/{step}/{root}/readout_plates.csv"
S18_STEP5 = {"fit": "results/fullplates/kcal/readout5.json", "all": "results/fullplates/kcal/readout5_all.json"}
S18_SOURCES = (S18_DOC,) + tuple(S18_CSV.format(step=s, root=r) for s, r in S18_TABLES) + tuple(S18_STEP5.values())
S18_HEAD = "| calories per plate | median absolute error % [95 % interval] | plates |"
S18_ROWS = (("(a) the chain's own calories", "v2", "R0", "own"), ("(b) path K with T2(C1)", "v2", "T2C1", "K"), ("(c) `v2` line on R0's volume", "v2", "R0", "line"),
            ("(d) `v2` line on T2(C1)'s volume", "v2", "T2C1", "line"), ("(e) `loo` line on T2(C1)'s volume", "loo", "T2C1", "line"))
S18_ROW_E, S18_ROW_X = "(f) path E (exact calories per mL), quoted from stage 5", "(extra) `loo` line on R0's volume"
S18_PAIRED = (("v2", "R0", "diff_own"), ("v2", "T2C1", "diff_K"), ("loo", "R0", "diff_own"), ("loo", "T2C1", "diff_K"))
S18_PAIRED_LEAD = "Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), "


def _f1(x, sign: bool = False) -> str:
    return f"{float(x):+.1f}" if sign else f"{float(x):.1f}"


def s18_excludes_zero(r: dict) -> bool:
    return bool(float(r["lo"]) > 0 or float(r["hi"]) < 0)


def s18_build(d: pd.DataFrame, s5_cell: dict, block: list) -> dict:
    """One table of section 4 of the rehearsal, written from its csv (`d`: readout_plates.csv) and from stage 5's read-out of the same root (`s5_cell`), and compared with the rehearsal's own
    lines (`block`: the lines between the markers of its block). Nothing is computed beyond the one-decimal rounding the rehearsal uses; any difference stops the generator."""
    idx = {(r["line"], r["volume"], r["subset"], r["quantity"], r["what"]): r for r in d.to_dict("records")}
    g = lambda line, vol, what: idx[(line, vol, "all", "plate_kcal", what)]
    cell = lambda r: f"{_f1(r['point'])} [{_f1(r['lo'])}, {_f1(r['hi'])}]"
    e = s5_cell["paths"]["E"]["plate"]["T2_C1"]
    rows = [(lab, cell(g(li, vo, wh)), int(g(li, vo, wh)["n_scenes"])) for lab, li, vo, wh in S18_ROWS]
    rows.append((S18_ROW_E, cell({"point": e["median_ape"], "lo": e["lo"], "hi": e["hi"]}), int(e["n_plates"])))
    rows.append((S18_ROW_X, cell(g("loo", "R0", "line")), int(g("loo", "R0", "line")["n_scenes"])))
    table = [S18_HEAD, "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in rows]
    pairs = [g(li, vo, wh) for li, vo, wh in S18_PAIRED]
    n_ex = sum(1 for r in pairs if s18_excludes_zero(r))
    pair_txt = "; ".join(f"{li} {vo}: {_f1(r['point'], True)} [{_f1(r['lo'], True)}, {_f1(r['hi'], True)}], p = {float(r['p']):.3f}" for (li, vo, _), r in zip(S18_PAIRED, pairs))
    paired = f"{S18_PAIRED_LEAD}{pair_txt}. Intervals that exclude 0: {n_ex} of {len(pairs)}."
    doc_table, doc_paired, doc_caution = ([x for x in block if x.startswith(p)] for p in ("|", "Paired differences on these plates", "Caution:"))
    if doc_table != table or doc_paired != [paired] or len(doc_caution) != 1:
        raise BB.BenchError("quote of the S18 tables: the rows written from the csv and the stage 5 read-out differ from the rehearsal's own lines")
    return {"table": table, "paired": paired, "caution": doc_caution[0], "n_excl": n_ex, "n_pairs": len(pairs), "path_e": rows[5][1], "plates": rows[5][2]}


def s18_sentence(tabs: list) -> str:
    """The one sentence of plain fact under the S18 tables: what the rehearsal's own counts say, nothing more."""
    k, m, n = sum(t["n_excl"] for t in tabs), sum(t["n_pairs"] for t in tabs), len(tabs)
    per = [f"{t['n_excl']} of {t['n_pairs']}" for t in tabs]
    cnt = (f"the rehearsal's own count under each table reads 'Intervals that exclude 0: {per[0]}'" if len(set(per)) == 1 else "the rehearsal's own counts, table by table, read " + ", ".join(f"'{p}'" for p in per))
    lead = f"none of the {m} paired plate-level differences" if k == 0 else f"{k} of the {m} paired plate-level differences"
    return (f"Plain fact: {lead} that the rehearsal computes in these {n} tables (a calorie line minus the chain's own calories on R0's volume, or minus path K on T2(C1)'s volume) {'has' if k == 0 else 'have'} an interval that excludes 0 ({cnt}), "
            "and the rehearsal computes no paired difference against path E, whose error with exact calories per mL (path E, which is no pipeline) on the same plates is the value in row (f) of each table.")


def quote_s18() -> str:
    L = _lines(S18_DOC)
    i4 = _find(L, "## 4. The table for the benchmark sheet")
    j5 = _find(L, "## 5. ", i4)
    intro = L[_find(L, "Per-plate calorie error on the calorie population", i4)]
    if any(not (x == intro or x.startswith("| (f) path E")) for x in L if "path E" in x):
        raise BB.BenchError("quote of the S18 tables: the rehearsal mentions path E outside the introduction of its section 4 and the rows (f); the sentence under the tables must be checked again")
    tabs = []
    for step, root in S18_TABLES:
        name = f"tab_{step}_{root}"
        a = _find(L, f"<!-- block: {name} -->", i4)
        b = _find(L, f"<!-- end: {name} -->", a)
        s5 = json.loads((REPO / S18_STEP5[step]).read_text())["cells"][root]
        t = s18_build(pd.read_csv(REPO / S18_CSV.format(step=step, root=root)), s5, L[a + 1:b])
        t["heading"] = _heading(L, a)
        tabs.append(t)
    cm = {}
    for t in tabs:
        cm.setdefault(t["caution"], []).append(t["heading"].split(" ")[0])
    if len(cm) != 2 or sorted("validation plates" in c for c in cm) != [False, True]:
        raise BB.BenchError("quote of the S18 tables: the rehearsal's tables do not carry exactly two cautions, one for the validation plates and one for the first sealed set")
    cm = sorted(cm.items(), key=lambda kv: "validation plates" not in kv[0])
    commit = lambda rel: BB.git("log", "-1", "--format=%h", "--", rel)
    num = lambda t: t["heading"].split(" ")[0]
    parts = ["Sources: " + ", ".join(f"`{p}` (commit {commit(p)})" for p in S18_SOURCES) + ".",
             f"Quoted from `{S18_DOC}`, section 4 (heading \"{_heading(L, i4)}\", lines {i4 + 1} to {j5}): the calorie lines of the parallel session (`v2` and `loo`), priced on the volume of R0 (the shipped gate) and of T2(C1) (this sheet's best arm), "
             "against the chain's own calories, path K (the chain's prices) and path E (exact calories per mL). Nothing is computed here: every number is written by the generator from the csv files and the stage 5 read-outs named above, rounded to one decimal as the rehearsal rounds it, "
             f"and the generator stops unless every row of every table and every line of paired differences equals the rehearsal's own line character for character (identity check, passed: {len(tabs)} tables of {len(tabs[0]['table']) - 2} rows; "
             f"the count of intervals that exclude 0 equals the one the csv gives). The rehearsal says that the first table, {num(tabs[0])}, is the one to copy; the sheet quotes all {len(tabs)} tables of the section so that nothing is selected here: the three roots "
             f"(validation plates; first sealed set under the iPhone model; first sealed set under the second sensor model), on all plates (step 2: tables {', '.join(num(t) for (s, _), t in zip(S18_TABLES, tabs) if s == 'all')}, in which the held-out families enter) "
             f"and on the plates outside the held-out families or the validation plates (step 1: tables {', '.join(num(t) for (s, _), t in zip(S18_TABLES, tabs) if s != 'all')}). The rehearsal's own description of its tables:",
             _q([intro])]
    for t in tabs:
        parts += [f"**{t['heading']}**", _q(t["table"] + [""] + [t["paired"]])]
    parts += ["The cautions that stand next to the tables in the rehearsal (quoted unchanged; " + "; ".join(f"the {'first' if k == 0 else 'second'} stands above table{'s' if len(v) > 1 else ''} {', '.join(v)}" for k, (_, v) in enumerate(cm)) + "):",
              _q([cm[0][0], "", cm[1][0]]), s18_sentence(tabs)]
    return "\n\n".join(parts)


# ------------------------------------------------------------------------------------------------------------------------------ driver
def ensure_before(doc: str, anchor: str, heading: str, name: str, intro: str) -> str:
    if f"<!-- block: {name} -->" in doc:
        return doc
    i = doc.index("\n" + anchor + "\n") + 1
    return doc[:i] + f"{heading}\n\n{intro}\n\n<!-- block: {name} -->\n<!-- end: {name} -->\n\n" + doc[i:]


def run(part: str, B: int, out: Path, doc_path: Path | None, log=print) -> dict:
    t0 = time.time()
    recs = [BB.source_record(r) for r in SOURCES_S + QUOTED_DOCS + S18_SOURCES]
    log("sources: " + ", ".join(f"{r['path'].split('/')[-1]}@{r['commit']}{'' if r['clean'] else ' (DIRTY)'}" for r in recs))
    out.mkdir(parents=True, exist_ok=True)
    if doc_path is not None and B != BB.B_DEFAULT:
        raise BB.BenchError(f"the document is written only from a run with B = {BB.B_DEFAULT}")
    blocks, bench = {}, {"B": B, "sources": recs, "label": "development, descriptive; simulated scans only; in-sample for the blend's weights on the in-sample part"}
    if part in ("all", "quotes"):
        blocks["bench_kcal"], blocks["bench_single_quote"], blocks["bench_s18_kcal"] = quote_kcal(), quote_single(), quote_s18()
    if part in ("all", "pop4"):
        prior = TH.load_prior(REPO / "results/fullplates/thin/prior_table.csv")
        items_all = pd.read_csv(REPO / "results/mf3d/arms/rows_items.csv", low_memory=False, dtype={"scene": str})
        dial = set(pd.read_csv(REPO / "results/voldial/round2b/r2b_sam_items.csv", usecols=["scene"], dtype={"scene": str})["scene"])
        roots = {}
        for tag, arm, _ in ROOTS4:
            roots[tag] = build_root(tag, arm, prior, items_all)
        log(f"population 4 built ({round(time.time() - t0, 1)} s)")
        checks = identity_checks_s(roots, items_all, dial)
        for c in checks:
            log(f"  [{'ok' if c['ok'] else 'FAILED'}] {c['id']}")
        (out / "identity_s.json").write_text(json.dumps({"B": B, "checks": checks}, indent=1, default=BB._jsonable))
        BB.require_identity(checks)
        cat_of_scene = items_all[items_all["arm"] == "FROZEN1"].drop_duplicates("scene").set_index("scene")["family"].astype(str).to_dict()
        res = {tag: stats_root(roots[tag][0], dial, cat_of_scene, B) for tag, _, _ in ROOTS4}
        doc12 = next((k, ln) for k, ln in enumerate(_lines("docs/MF3D_SINGLE.md")) if ln.startswith("| FROZEN1 | 22 | 51 |"))
        m = re.search(r"\| (\d+\.\d) \[(-?\d+\.\d), (-?\d+\.\d)\] \|", doc12[1])
        mine = res["frozen1"]["all"]["arms"]["category"]["R0"]
        cmp12 = {"line": doc12[0] + 1, "doc_median": m.group(1), "doc_lo": m.group(2), "doc_hi": m.group(3), "mine": mine["median"], "mine_lo": mine["lo"], "mine_hi": mine["hi"]}
        BB._add(checks, "s.r0_median_as_documented", "R0 at the low-ring capture on the 51 development scenes has the median error that docs/MF3D_SINGLE.md prints for FROZEN1 (rounded to one decimal)", f"{mine['median']:.1f}" == m.group(1), **cmp12)
        cat_rows = pd.read_csv(REPO / CAT_SRC, low_memory=False, dtype={"scene": str, "scene_id": str})
        cat_rows = cat_rows[cat_rows["arm"] == "FROZEN1"]
        labels_same = bool(len(cat_rows) == 51 and all(cat_of_scene[s] == lab for s, lab in zip(cat_rows["scene_id"], cat_rows["scene"])))
        BB._add(checks, "s.r0_interval_as_documented", "R0's category-clustered interval at the low-ring capture on the 51 development scenes is the one that docs/MF3D_SINGLE.md prints for FROZEN1 (both ends, one decimal): the same draws (B = 10 000, seed 0, "
                "the first scorer's boot1), the same 51 scenes and the same 22 category labels (those of results/mf3d/arms/cat/rows_items.csv)", bool(((f"{mine['lo']:.1f}" == m.group(2) and f"{mine['hi']:.1f}" == m.group(3)) if B == BB.B_DEFAULT else True) and labels_same), labels_identical=labels_same, compared_at_B_10000_only=B == BB.B_DEFAULT, **cmp12)
        d_true = pd.read_csv(REPO / TRUE_SRC, low_memory=False, dtype={"scene": str})
        d_r1 = pd.read_csv(REPO / TRUE_SRC_R1, low_memory=False, dtype={"scene": str})
        true = build_true(d_true, prior)
        checks += identity_checks_true(true, d_true, d_r1, dial, cat_of_scene, set(roots["frozen1"][0]["scene"]), prior)
        BB.require_identity(checks)
        (out / "identity_s.json").write_text(json.dumps({"B": B, "checks": checks}, indent=1, default=BB._jsonable))
        tr = {k: stats_true(c, B) for k, c in true.items()}
        committed = committed_scores()
        exps = expectations_s(res, tr, committed)
        flat = [{"capture": t, "part": pa, "cluster": lab, "arm": a, "scenes": q["scenes"], "items": q["items"], "cap_changes_items": q["cap_changes_items"] if a == "T2_C1" else 0, **s}
                for t, per in res.items() for pa, q in per.items() if q for lab in ("scene", "category") for a, s in q["arms"][lab].items()]
        pd.DataFrame(flat).to_csv(out / "s_headline.csv", index=False)
        pd.DataFrame([{"capture": t, "part": pa, "cluster": lab, "comparison": c, **s} for t, per in res.items() for pa, q in per.items() if q for lab in ("scene", "category") for c, s in q["paired"][lab].items()]).to_csv(out / "s_paired.csv", index=False)
        pd.DataFrame([{"capture": t, "part": pa, "cluster": lab, "arm": a, **s} for t, per in res.items() for pa, q in per.items() if q for lab in ("scene", "category") for a, s in q["plate"][lab].items()]).to_csv(out / "s_plates.csv", index=False)
        pd.DataFrame([{"capture": cap, "sensor": sen, "cluster": lab, "arm": a, "scenes": q["scenes"], "items": q["items"], "cap_changes_items": q["cap_changes_items"] if a == "T2_C1" else 0, **s}
                      for (cap, sen), q in tr.items() for lab in ("scene", "category") for a, s in q["arms"][lab].items()]).to_csv(out / "s_true_headline.csv", index=False)
        write_prose_numbers(out)
        blocks["bench_pop4"] = block_pop4(res, exps, checks, roots, cmp12, tr)
        blocks["bench_interval_note"] = interval_note(res, cmp12)
        bench.update(checks=checks, tables=res, true_masks={f"{c}_{s}": v for (c, s), v in tr.items()}, committed_scores=committed, expectations=exps, facts={t: roots[t][1] for t in roots})
    bench["code"] = {"generator_sha256": BB.sha256_file(Path(__file__)), "git_head": BB.git("rev-parse", "--short=12", "HEAD")}
    (out / f"bench_s_{part}.json").write_text(json.dumps(bench, indent=1, default=BB._jsonable))
    if doc_path is not None:
        text = Path(doc_path).read_text()
        if "bench_kcal" in blocks:
            text = BG.ensure_block(text, "## 7. Calories (quoted from stage 5 and from the S18 rehearsal)", "bench_kcal", INTRO7)
            text = BG.ensure_block(text, "## 8. Single foods and the two weighed real scans (quoted)", "bench_single_quote", INTRO8)
        if "bench_pop4" in blocks:
            text = ensure_before(text, "## 3. Per plate", "### 2.4 Population 4 (amendment A1): the single-food development scenes through the full pipeline", "bench_pop4", INTRO4)
        for name, content in blocks.items():
            text = BB.splice(text, name, content)
        Path(doc_path).write_text(text)
    log(f"done in {round(time.time() - t0, 1)} s")
    return blocks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--part", choices=("all", "quotes", "pop4"), default="all")
    ap.add_argument("--B", type=int, default=BB.B_DEFAULT)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--no-doc", action="store_true")
    a = ap.parse_args(argv)
    run(a.part, a.B, a.out, None if a.no_doc else a.doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
