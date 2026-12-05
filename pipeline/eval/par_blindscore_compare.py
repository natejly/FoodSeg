#!/usr/bin/env python3
"""par_blindscore_compare: the official summary.json against the blind records (docs/BLIND_SCORE.md, step 4).

Written AFTER the freeze of par_blindscore.py (commit aa714ed811a77b71ada266b038b0783cec955576), when the official
summary.json could be opened.  It maps every numeric / string leaf of the official summary onto a record of
blind.json and writes compare.md:  official | blind | absolute difference | verdict.

Verdicts
  EXACT      |official - blind| <= 1e-9 max(1, |official|) (a label or flag: equal)
  MC         a bootstrap-derived value (interval end, p-value, Holm p) that differs from the seed-0 value of the blind
             run by no more than the spread (max - min) of the same value over 21 seeds (0 and 1..20) of the blind run
  DIFFERENT  anything else

Two subcommands
  mc       python pipeline/eval/par_blindscore_compare.py mc --rows <dir> --out <dir> [--seeds 20] [--work <scratch>]
           runs the blind scorer for seeds 1..K and writes <out>/mc_spread.json
  compare  python pipeline/eval/par_blindscore_compare.py compare --official <summary.json> --blind <blind.json>
           [--mc <mc_spread.json>] [--rows <dir>] --out <compare.md>
           (--rows lets the tool add the contrast C9 = NAM8 - BASE, which the official summary reports but section 2.2
           does not register, with the frozen engine of par_blindscore)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import multiprocessing as mp
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load_pb():
    spec = importlib.util.spec_from_file_location("par_blindscore", os.path.join(HERE, "par_blindscore.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["par_blindscore"] = mod
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------------------------------------
# C9 = NAM8 - BASE (official extra contrast), computed with the frozen engine
# ----------------------------------------------------------------------------------------------
def c9_records(rows_dir, seed, boot, cfg_kw=None):
    """cfg_kw: switches of the scorer (Cfg keywords) for an alternative reading; None = the committed defaults."""
    pb = load_pb()
    cfg = pb.Cfg(seed=seed, boot=boot, **(cfg_kw or {}))
    T = pb.build_tables(pb.Root(rows_dir), cfg)
    if "NAM8" not in T.arms or "BASE" not in T.arms:
        return []
    eng = pb.Engine(boot, seed)
    M = pb.metric_table(cfg)
    views = {"all": pb.make_view(T, "all"), "kcal_pop": pb.make_view(T, "kcal_pop", scene_mask=T.kcal_pop)}
    out = []
    lab = "C9: NAM8 - BASE"
    for m in pb.CONTRAST_METRICS:
        spec = M[m]
        view = views[spec["view"]]
        r = pb.contrast(eng, T, view, m, "NAM8", "BASE", cfg, M)
        n_items = r.n_units if spec["level"] == "item" else int(view.items.size)
        n_scenes = r.n_clusters if spec["level"] == "item" else r.n_units
        out.append(dict(quantity_id=f"C9|{lab}|{view.name}|{m}_delta", section="2.2 / 3.5 C9 (not registered)",
                        arm_or_contrast=lab, subset=view.name, statistic=m + "_delta", value=r.point, ci_low=r.lo, ci_high=r.hi,
                        n_scenes=n_scenes, n_items=n_items, p_boot=r.p))
    # B2: the family-clustered intervals of the same contrast (the official summary reports them for C9 as for C1 to C7)
    if cfg.family and T.has_family:
        fam_all = pb.make_family_view(T, views["all"])
        if fam_all is not None:
            MI = pb.metric_table(pb.Cfg(rnri_basis="items"))
            for m in pb.FAMILY_METRICS:
                r = pb.contrast(eng, T, fam_all, m, "NAM8", "BASE", cfg, MI)
                out.append(dict(quantity_id=f"B2 C9|{lab}|{fam_all.name}|{m}_delta__family_clustered", section="B2 C9 (not registered)",
                                arm_or_contrast=lab, subset=fam_all.name, statistic=m + "_delta__family_clustered", value=r.point,
                                ci_low=r.lo, ci_high=r.hi, n_scenes=r.n_clusters, n_items=r.n_units, p_boot=r.p))
    d = T.I["NAM8"]["ape"][views["all"].items] - T.I["BASE"]["ape"][views["all"].items]
    for stat, v in (("vol_ape_paired_item_diff_median", float(np.median(d))),
                    ("share_items_improved", float(np.mean(d < -cfg.tie_tol))),
                    ("share_items_worse", float(np.mean(d > cfg.tie_tol)))):
        out.append(dict(quantity_id=f"C9|{lab}|all|{stat}", section="3.5 C9 (not registered)", arm_or_contrast=lab, subset="all",
                        statistic=stat, value=v, ci_low=None, ci_high=None, n_scenes=views["all"].n, n_items=int(d.size)))
    return out


# ----------------------------------------------------------------------------------------------
# mc: the spread of the blind interval ends and p-values over seeds
# ----------------------------------------------------------------------------------------------
def _one_seed(args):
    rows, work, seed, boot = args
    pb = load_pb()
    import contextlib
    import io
    d = os.path.join(work, f"seed_{seed:02d}")
    with contextlib.redirect_stdout(io.StringIO()):
        rc = pb.main(["--rows", rows, "--out", d, "--seed", str(seed), "--boot", str(boot)])
    with open(os.path.join(d, "blind.json")) as fh:
        recs = json.load(fh)["records"]
    recs = recs + c9_records(rows, seed, boot)
    return seed, rc, recs


def cmd_mc(a):
    os.makedirs(a.out, exist_ok=True)
    work = a.work or os.path.join(a.out, "_mc_work")
    os.makedirs(work, exist_ok=True)
    seeds = list(range(0, a.seeds + 1))                      # seed 0 is the seed of the blind run itself
    with mp.Pool(min(8, len(seeds))) as pool:
        res = pool.map(_one_seed, [(a.rows, work, s, a.boot) for s in seeds])
    assert all(rc == 0 for _, rc, _ in res), [(s, rc) for s, rc, _ in res]
    series = {}
    for seed, _, recs in res:
        for r in recs:
            e = series.setdefault(r["quantity_id"], {"lo": [], "hi": [], "p": []})
            if r.get("ci_low") is not None:
                e["lo"].append(r["ci_low"])
            if r.get("ci_high") is not None:
                e["hi"].append(r["ci_high"])
            if r.get("p_boot") is not None:
                e["p"].append(r["p_boot"])
            if r["statistic"] in ("p_boot", "p_holm") and isinstance(r.get("value"), (int, float)):
                e["p"].append(r["value"])
    spread = {}
    for q, e in series.items():
        sp = {}
        for k in ("lo", "hi", "p"):
            v = np.array(e[k], float)
            if v.size:
                sp[k] = [float(v.min()), float(v.max()), float(v.std(ddof=1)) if v.size > 1 else 0.0, int(v.size)]
        if sp:
            spread[q] = sp
    with open(os.path.join(a.out, "mc_spread.json"), "w") as fh:
        json.dump(dict(seeds=seeds, B=a.boot, spread=spread), fh, indent=0)
    print(f"mc: seeds {seeds[0]}..{seeds[-1]}, {len(spread)} quantities with an interval end or a p-value")
    return 0


# ----------------------------------------------------------------------------------------------
# compare
# ----------------------------------------------------------------------------------------------
ABS_MAP = {   # official key -> (blind statistic, subset, kind)   kind: ci = [point, lo, hi]; v = a value
    "median_ape": ("vol_ape_median", "all", "ci"),
    "median_signed_found": ("signed_found_median", "all", "ci"),
    "median_signed_all": ("signed_all_median", "all", "ci"),
    "missed_share_items": ("missed_share_items", "all", "v"),
    "share_ape_le_10": ("ape_le10_share", "all", "v"),
    "mean_ape_cap100": ("ape_capped_mean", "all", "v"),
    "p90_ape": ("ape_p90", "all", "v"),
    "rnri_exact": ("rnri_exact", "all", "ci"),
    "rnri_price": ("rnri_price", "all", "ci"),
    "name_acc_found_exact": ("name_acc_found_exact", "all", "ci"),
    "name_acc_found_price": ("name_acc_found_price", "all", "ci"),
    "per_scan_volume_ape": ("scan_vol_ape_median", "all", "ci"),
    "per_plate_kcal_ape": ("kcal_scan_ape_median", "kcal_pop", "ci"),
    "per_plate_kcal_signed": ("kcal_scan_sgn_median", "kcal_pop", "ci"),
    "extras_per_scene": ("extras_per_scene", "all", "v"),
    "missed_share_scene_mean": ("missed_share_scenes", "all", "v"),
    "crashed_scenes": ("crashed_scenes", "all", "v"),
    "runtime_s_median": ("runtime_median_s", "all", "v"),
    # keys of the validation summary that the DEV summary did not have (B2 and B9.2)
    "median_ape_family_clustered": ("vol_ape_median__family_clustered", "all/family-clustered", "ci"),
    "extra_volume_share_mean": ("extra_volume_share_mean", "all", "v"),
}
CON_MAP = {   # official contrast key -> (blind statistic, subset)
    "median_ape": ("vol_ape_median_delta", "all"),
    "rnri_exact": ("rnri_exact_delta", "all"),
    "rnri_price": ("rnri_price_delta", "all"),
    "median_signed_all": ("signed_all_median_delta", "all"),
    "per_scan_volume_ape": ("scan_vol_ape_median_delta", "all"),
    "per_plate_kcal_ape": ("kcal_scan_ape_median_delta", "kcal_pop"),
    "missed_share_scene_mean": ("missed_share_scenes_delta", "all"),
    "extras_per_scene": ("extras_per_scene_delta", "all"),
    "crash_share": ("crash_share_delta", "all"),
}
FAM_CON_MAP = {   # official family-clustered contrast key -> (blind statistic, subset); blind section "B2 C<k>"
    "median_ape_family_clustered": ("vol_ape_median_delta__family_clustered", "all/family-clustered"),
    "rnri_exact_family_clustered": ("rnri_exact_delta__family_clustered", "all/family-clustered"),
    "rnri_price_family_clustered": ("rnri_price_delta__family_clustered", "all/family-clustered"),
}
# official hypothesis -> (contrast, official contrast key) whose family-clustered interval it repeats (B2: H1, H2, H3a, H4, H3b upper)
FAM_H_MAP = {"H1": ("C1", "median_ape_family_clustered"), "H2": ("C6", "median_ape_family_clustered"),
             "H3a": ("C3", "rnri_price_family_clustered"), "H4": ("C7", "rnri_price_family_clustered"),
             "H3b": ("C3", "median_ape_family_clustered")}
SCENE_LEVEL = {"per_scan_volume_ape", "per_plate_kcal_ape", "missed_share_scene_mean", "extras_per_scene", "crash_share"}
PAIRED_MAP = {"median_of_item_diffs": "vol_ape_paired_item_diff_median", "share_improved": "share_items_improved",
              "share_worse": "share_items_worse"}
SENS_MAP = {   # official sensitivity key -> (blind subset, blind metric)
    "S4_no_mesh_in_old_pool": ("S4_scenes_without_old_pool_mesh", "vol_ape_median"),
    "S5_convex": ("S5_convex_items", "vol_ape_median"),
    "S5_concave": ("S5_concave_items", "vol_ape_median"),
    "S6_recipe_v1": ("S6_recipe_v1", "vol_ape_median"),
    "S7_kcal_all_kcal_ok_scenes": ("S7_kcal_ok_scenes_incl_mass_suspect", "kcal_scan_ape_median"),
    "S3_fresh_families": ("S3_fresh_families", "vol_ape_median"),
    "S3_seen_families": ("S3_seen_families", "vol_ape_median"),
    # keys of the validation summary (the DEV summary named S4 differently and had no S6 v2, S8, S11 rows)
    "S4_scenes_without_an_old_pool_mesh": ("S4_scenes_without_old_pool_mesh", "vol_ape_median"),
    "S6_recipe_v2": ("S6_recipe_v2", "vol_ape_median"),
    "S8_volume_source_mesh_repaired_meshfix": ("S8_scenes_with_repaired_mesh_item", "vol_ape_median"),
    "S8_volume_source_mesh_weld": ("S8_welded_only_scenes", "vol_ape_median"),
    "S11_identity_bit_exact_scenes": ("S11_identity_bit_exact_scenes", "vol_ape_median"),
    "S11_identity_roundoff_only_scenes": ("S11_identity_roundoff_only_scenes", "vol_ape_median"),
}


class Cmp:
    def __init__(self, blind, spread):
        self.recs = blind["records"]
        self.summary = blind.get("summary", {})
        self.idx = {}
        for r in self.recs:
            self.idx.setdefault((r["arm_or_contrast"], r["subset"], r["statistic"]), []).append(r)
        self.spread = spread or {}
        self.used = set()
        self.rows = []
        self.unmatched_official = []

    def find(self, arm, subset, stat, section=None):
        c = self.idx.get((arm, subset, stat), [])
        if section is not None:
            c = [r for r in c if r["section"].startswith(section)]
        return c[0] if c else None

    @staticmethod
    def contrast_name(c):
        return {"C1": "C1: FROZEN1 - BASE", "C2": "C2: CAP - BASE", "C3": "C3: SEG - BASE", "C4": "C4: FROZEN1 - CAP",
                "C5": "C5: FROZEN1 - SEG", "C6": "C6: GTM_T2 - GTM_T0", "C7": "C7: FROZEN1 - NAM8", "C9": "C9: NAM8 - BASE",
                "C8": "C8: (FROZEN1 - SEG) - (CAP - BASE)"}[c]

    def rng(self, rec, field):
        sp = self.spread.get(rec["quantity_id"], {})
        key = {"ci_low": "lo", "ci_high": "hi", "p_boot": "p", "value": "p"}.get(field)
        if key in sp:
            mn, mx, sd, n = sp[key]
            return mn, mx, sd
        return None

    def add(self, label, official, rec, field, bootstrap=False, note=""):
        if rec is None:
            self.unmatched_official.append((label, official, "no blind record"))
            return
        blind = rec.get(field)
        self.used.add((rec["quantity_id"], field))
        if isinstance(official, str) or isinstance(blind, str) or isinstance(official, bool):
            ok = (official == blind)
            self.rows.append((label, official, blind, None, "EXACT" if ok else "DIFFERENT", note))
            return
        if official is None or blind is None:
            self.rows.append((label, official, blind, None, "EXACT" if official is None and blind is None else "DIFFERENT", note))
            return
        d = abs(float(official) - float(blind))
        verdict = "EXACT" if d <= 1e-9 * max(1.0, abs(float(official))) else "DIFFERENT"
        extra = note
        if verdict == "DIFFERENT" and bootstrap:
            sp = self.rng(rec, field)
            if sp is not None:
                mn, mx, sd = sp
                bound = mx - mn
                if d <= bound:
                    verdict = "MC"
                extra = (note + f" bound(range over seeds)={bound:.4g}, sd={sd:.4g}, |diff|/sd={d / sd:.2f}" if sd > 0
                         else note + f" bound(range over seeds)={bound:.4g}").strip()
        self.rows.append((label, official, blind, d, verdict, extra))

    def ci3(self, label, official3, rec):
        """official [point, lo, hi] against value / ci_low / ci_high of one record"""
        self.add(label + " point", official3[0], rec, "value")
        self.add(label + " lo", official3[1], rec, "ci_low", bootstrap=True)
        self.add(label + " hi", official3[2], rec, "ci_high", bootstrap=True)

    def point_lo_hi_p(self, label, node, rec, n_check=True, scene_level=False):
        self.add(label + " point", node["point"], rec, "value")
        self.add(label + " lo", node["lo"], rec, "ci_low", bootstrap=True)
        self.add(label + " hi", node["hi"], rec, "ci_high", bootstrap=True)
        if "p" in node:
            self.add(label + " p", node["p"], rec, "p_boot", bootstrap=True)
        if n_check:                      # a node without a blind record lists its n / n_scenes leaves too (nothing is dropped silently)
            if "n" in node:
                # the official n is the number of units of the statistic: items for item-level statistics, scenes for per-scan ones
                self.add(label + " n", node["n"], rec, "n_scenes" if scene_level else "n_items")
            if "n_scenes" in node:
                self.add(label + " n_scenes", node["n_scenes"], rec, "n_scenes")


def unhandled(node, handled, prefix, c):
    """Nothing of the official summary is skipped silently: keys this tool has no mapping for are listed."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in handled:
                c.unmatched_official.append((f"{prefix} {k}", v, "no mapping in the compare tool"))


CONTRAST_NODE_KEYS = {"n", "n_scenes", "point", "lo", "hi", "p", "median_of_item_diffs", "share_improved", "share_worse"}


def run_compare(off, blind, spread, extra_recs):
    blind = dict(blind)
    blind["records"] = list(blind["records"]) + list(extra_recs)
    c = Cmp(blind, spread)
    arms = off["arms"]
    unhandled(off, {"B", "arms", "absolute", "contrasts", "hypotheses", "sensitivity", "mismatches"}, "top level", c)
    # ---- absolute
    for arm in arms:
        node = off["absolute"][arm]
        for k, v in node.items():
            lab = f"abs {arm} {k}"
            if k == "n_items":
                c.add(lab, v, c.find(arm, "all", "n_scored_items", "3.6"), "value")
            elif k == "n_scenes":
                c.add(lab, v, c.find("list", "all", "N_scenes", "6.4"), "value")
            elif k in ABS_MAP:
                stat, sub, kind = ABS_MAP[k]
                rec = c.find(arm, sub, stat)
                if kind == "ci":
                    c.ci3(lab, v, rec)
                else:
                    c.add(lab, v, rec, "value")
            else:
                c.unmatched_official.append((lab, v, "no mapping"))
    # ---- contrasts
    for cid, node in off["contrasts"].items():
        cname = c.contrast_name(cid)
        for k, v in node.items():
            lab = f"{cid} {k}"
            if cid == "C8":
                rec = c.find(cname, "all", "vol_ape_median_interaction")
                if k == "median_ape":
                    c.point_lo_hi_p(lab, v, rec, n_check=False)
                    if "n" in v:
                        c.add(lab + " n", v["n"], rec, "n_items")
                continue
            if k in FAM_CON_MAP:                                  # B2: family-clustered interval of the same contrast
                fstat, fsub = FAM_CON_MAP[k]
                unhandled(v, CONTRAST_NODE_KEYS, lab, c)
                c.point_lo_hi_p(lab, v, c.find(cname, fsub, fstat, "B2"))
                continue
            if k not in CON_MAP:
                c.unmatched_official.append((lab, v, "no mapping"))
                continue
            stat, sub = CON_MAP[k]
            rec = c.find(cname, sub, stat, "2.2")
            unhandled(v, CONTRAST_NODE_KEYS, lab, c)
            c.point_lo_hi_p(lab, v, rec, scene_level=k in SCENE_LEVEL)
            if k == "median_ape":
                for pk, ps in PAIRED_MAP.items():
                    if pk in v:
                        c.add(f"{cid} {pk}", v[pk], c.find(cname, "all", ps, "3.5"), "value")
    # ---- hypotheses
    h = off["hypotheses"]
    H = c.summary.get("H", {})
    unhandled(h, {"n_scenes", "H1", "H2", "H3a", "H3b", "H4", "H5", "harm", "ships"}, "hypotheses", c)
    unhandled(h["H1"], {"label", "point", "lo", "hi", "N_scenes", "underpowered", "family_clustered"}, "H1", c)
    for hid in ("H2", "H3a", "H4", "H5"):
        unhandled(h[hid], {"label", "point", "lo", "hi", "p", "p_holm", "family_clustered"}, hid, c)
    unhandled(h["H3b"], {"label", "upper", "upper_family_clustered"}, "H3b", c)
    for arm_, node_ in h["harm"].items():
        unhandled(node_, {"flags", "criteria"}, f"harm {arm_}", c)
    c.add("H n_scenes", h["n_scenes"], c.find("list", "all", "N_scenes", "6.4"), "value")
    h1 = h["H1"]
    r = c.find("H1", "all", "estimate_median_ape_diff", "4 / 7")
    c.add("H1 label", h1["label"], c.find("H1", "all", "label", "4 / 7"), "value")
    c.add("H1 point", h1["point"], r, "value")
    c.add("H1 lo", h1["lo"], r, "ci_low", bootstrap=True)
    c.add("H1 hi", h1["hi"], r, "ci_high", bootstrap=True)
    c.add("H1 N_scenes", h1["N_scenes"], c.find("list", "all", "N_scenes", "6.4"), "value")
    c.rows.append(("H1 underpowered", h1["underpowered"], c.summary.get("underpowered"), None,
                   "EXACT" if h1["underpowered"] == c.summary.get("underpowered") else "DIFFERENT", ""))
    for hid in ("H2", "H3a", "H4", "H5"):
        n = h[hid]
        r = c.find(hid, "all", "estimate", "4 / 7")
        c.add(f"{hid} label", n["label"], c.find(hid, "all", "label", "4 / 7"), "value")
        c.add(f"{hid} point", n["point"], r, "value")
        c.add(f"{hid} lo", n["lo"], r, "ci_low", bootstrap=True)
        c.add(f"{hid} hi", n["hi"], r, "ci_high", bootstrap=True)
        c.add(f"{hid} p", n["p"], c.find(hid, "all", "p_boot", "4 / 7"), "value", bootstrap=True)
        c.add(f"{hid} p_holm", n["p_holm"], c.find(hid, "all", "p_holm", "4 / 7"), "value", bootstrap=True)
    n = h["H3b"]
    c.add("H3b label", n["label"], c.find("H3b", "all", "label", "4 / 7"), "value")
    c.add("H3b upper", n["upper"], c.find("H3b", "all", "estimate", "4 / 7"), "ci_high", bootstrap=True)
    # B2: the hypotheses repeat the family-clustered interval of their contrast (H3b: its upper bound)
    for hid, (cid, ckey) in FAM_H_MAP.items():
        fstat, fsub = FAM_CON_MAP[ckey]
        frec = c.find(c.contrast_name(cid), fsub, fstat, "B2")
        if hid == "H3b":
            if "upper_family_clustered" in h[hid]:
                c.add("H3b upper_family_clustered", h[hid]["upper_family_clustered"], frec, "ci_high", bootstrap=True)
            continue
        fc = h[hid].get("family_clustered")
        if fc is None:
            continue
        unhandled(fc, {"point", "lo", "hi", "p"}, f"{hid} family_clustered", c)
        c.add(f"{hid} family_clustered point", fc["point"], frec, "value")
        c.add(f"{hid} family_clustered lo", fc["lo"], frec, "ci_low", bootstrap=True)
        c.add(f"{hid} family_clustered hi", fc["hi"], frec, "ci_high", bootstrap=True)
        if "p" in fc:
            c.add(f"{hid} family_clustered p", fc["p"], frec, "p_boot", bootstrap=True)
    for arm, node in h["harm"].items():
        blind_flags = H and c.summary.get("harm", {}).get(arm, [])
        got = {str(i): any(f.startswith(str(i) + " ") for f in blind_flags) for i in range(1, 7)}
        c.rows.append((f"harm {arm} flags", node["flags"], blind_flags, None, "EXACT" if (not node["flags"]) == (not blind_flags) else "DIFFERENT",
                       "official flags list against blind flag strings"))
        for i, v in node["criteria"].items():
            c.rows.append((f"harm {arm} criterion {i}", v, got[i], None, "EXACT" if v == got[i] else "DIFFERENT", ""))
    c.rows.append(("ships", h["ships"], c.summary.get("ship"), None, "EXACT" if h["ships"] == c.summary.get("ship") else "DIFFERENT", ""))
    # ---- sensitivity
    for key, node in off.get("sensitivity", {}).items():
        if key not in SENS_MAP:
            c.unmatched_official.append((f"sens {key}", node, "no mapping"))
            continue
        subset, metric = SENS_MAP[key]
        if not node:
            c.unmatched_official.append((f"sens {key}", {}, "official empty"))
            continue
        unhandled(node, {"n_items", "n_scenes", "BASE_median_ape", "FROZEN1_median_ape", "BASE", "FROZEN1", "paired"}, f"sens {key}", c)
        unhandled(node.get("paired"), {"n", "n_scenes", "point", "lo", "hi", "p"}, f"sens {key} paired", c)
        for arm in ("BASE", "FROZEN1"):
            okey = f"{arm}_median_ape" if f"{arm}_median_ape" in node else arm
            rec = c.find(arm, subset, metric, "5")
            if okey in node and rec is not None:
                c.ci3(f"sens {key} {arm}", node[okey], rec)
            elif okey in node:
                c.unmatched_official.append((f"sens {key} {arm}", node[okey], "no blind record (subset not computed on these rows)"))
        rec = c.find("C1: FROZEN1 - BASE", subset, metric + "_delta", "5")
        if rec is None:
            c.unmatched_official.append((f"sens {key} paired", node.get("paired"), "no blind record (subset not computed on these rows)"))
            for nk in ("n_items", "n_scenes"):
                if nk in node:
                    c.unmatched_official.append((f"sens {key} {nk}", node[nk], "no blind record (subset not computed on these rows)"))
        else:
            c.point_lo_hi_p(f"sens {key} paired", node["paired"], rec, scene_level=metric.startswith("kcal_scan"))
            if "n_items" in node:
                c.add(f"sens {key} n_items", node["n_items"], rec, "n_items")
            if "n_scenes" in node:                       # the S7 row carries its scene count at the top of the node
                c.add(f"sens {key} n_scenes", node["n_scenes"], rec, "n_scenes")
    return c


COVERAGE_SKIP = {"B", "arms", "mismatches"}      # the bootstrap size, the arm list and the prose list of the official summary


def count_leaves(x):
    """Number of leaves of an official value: every number, string, bool or null, every element of a list of numbers; a dict is the
    sum of its values (an empty dict has none); any other list (empty, flags, strings) is one leaf."""
    if isinstance(x, dict):
        return sum(count_leaves(v) for v in x.values())
    if isinstance(x, list) and x and all(isinstance(e, (int, float)) and not isinstance(e, bool) for e in x):
        return len(x)
    return 1


def coverage(off, c):
    """(leaves of the official summary, compared rows, leaves listed as not computed): the first minus the other two is 0 when no leaf
    is dropped silently."""
    n_off = sum(count_leaves(v) for k, v in off.items() if k not in COVERAGE_SKIP)
    n_unm = sum(count_leaves(v) for _, v, _ in c.unmatched_official)
    return n_off, len(c.rows), n_unm


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return f"{v:.10g}"
    if v == {}:
        return "{} (empty in the official summary)"
    return str(v).replace("|", "/")


def write_md(c, off_path, blind_path, out_path, n_seeds, set_name="DEV", off=None):
    L = []
    w = L.append
    counts = {}
    for row in c.rows:
        counts[row[4]] = counts.get(row[4], 0) + 1
    exact_d = [row[3] for row in c.rows if row[4] == "EXACT" and row[3] is not None]
    n_num = sum(1 for row in c.rows if row[3] is not None)
    w(f"# compare: official {set_name} summary against the blind recomputation")
    w("")
    w(f"Official: `{off_path}`; blind: `{blind_path}` (frozen scorer, seed 0, B = 10000); interval ends and p-values are judged MC against the "
      f"spread of the blind value over {n_seeds + 1} seeds (0 and 1..{n_seeds}).")
    w("")
    w(f"**Counts: EXACT {counts.get('EXACT', 0)}, MC {counts.get('MC', 0)}, DIFFERENT {counts.get('DIFFERENT', 0)}** "
      f"over {len(c.rows)} compared numbers, labels and flags ({n_num} numbers, {len(c.rows) - n_num} labels / flags / booleans).")
    w("")
    w(f"Largest absolute difference among the EXACT numbers: {max(exact_d) if exact_d else 0.0:.3g} "
      f"(EXACT means <= 1e-9 max(1, |official|)).")
    if off is not None:
        n_off, n_rows, n_unm = coverage(off, c)
        w(f"Coverage: the official summary has {n_off} leaves (numbers, labels, flags; `B`, `arms` and the prose list `mismatches` left out); "
          f"{n_rows} are compared, {n_unm} are listed below as not computed; {n_off} - {n_rows} - {n_unm} = {n_off - n_rows - n_unm} "
          f"(0: no leaf is dropped silently).")
    if c.spread:
        rngs = []
        for q, sp in c.spread.items():
            for k in ("lo", "hi"):
                if k in sp:
                    rngs.append(sp[k][1] - sp[k][0])
        if rngs:
            w(f"Scale of the bootstrap noise, from the blind run itself: over {len(rngs)} interval ends the spread (max - min) across "
              f"{n_seeds + 1} seeds has median {float(np.median(rngs)):.3g} and maximum {max(rngs):.3g}; "
              f"agreement of the official interval ends to <= 1e-9 therefore means the same resamples, not a coincidence.")
    w("")
    w("## Every compared quantity (official | blind | absolute difference | verdict)")
    w("")
    w("| quantity | official | blind | abs diff | verdict | note |")
    w("|---|---|---|---|---|---|")
    for label, off, bl, d, v, note in c.rows:
        w(f"| {label} | {fmt(off)} | {fmt(bl)} | {'' if d is None else format(d, '.3g')} | {v} | {note} |")
    w("")
    w("## Official quantities not computed (or not matched) by the blind scorer")
    w("")
    if c.unmatched_official:
        w("| official quantity | official value | reason |")
        w("|---|---|---|")
        for label, off, why in c.unmatched_official:
            w(f"| {label} | {fmt(off)[:90]} | {why} |")
    else:
        w("none")
    w("")
    w("## Blind quantities the official summary lacks")
    w("")
    lacking = {}
    for r in c.recs:
        fields = [f for f in ("value", "ci_low", "ci_high", "p_boot") if r.get(f) is not None]
        if not any((r["quantity_id"], f) in c.used for f in fields):
            lacking.setdefault((r["section"], r["statistic"]), 0)
            lacking[(r["section"], r["statistic"])] += 1
    w(f"{sum(lacking.values())} blind records have no counterpart in the official summary; by section and statistic (number of records):")
    w("")
    w("| section | statistic | records |")
    w("|---|---|---|")
    for (sec, stat), n in sorted(lacking.items()):
        w(f"| {sec} | {stat} | {n} |")
    w("")
    with open(out_path, "w") as fh:
        fh.write("\n".join(L) + "\n")
    return counts


def cmd_compare(a):
    with open(a.official) as fh:
        off = json.load(fh)
    with open(a.blind) as fh:
        blind = json.load(fh)
    spread, n_seeds = {}, 0
    if a.mc:
        with open(a.mc) as fh:
            mc = json.load(fh)
        spread, n_seeds = mc["spread"], len(mc["seeds"]) - 1
    extra = c9_records(a.rows, 0, off.get("B", 10000)) if a.rows else []
    c = run_compare(off, blind, spread, extra)
    counts = write_md(c, a.official, a.blind, a.out, n_seeds, a.set_name, off)
    n_off, n_rows, n_unm = coverage(off, c)
    print("compare:", counts, "rows", len(c.rows), "official unmatched", len(c.unmatched_official),
          "| leaves", n_off, "compared", n_rows, "listed", n_unm, "gap", n_off - n_rows - n_unm)
    for label, offv, bl, d, v, note in c.rows:
        if v == "DIFFERENT":
            print("  DIFFERENT:", label, offv, bl, d)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mc")
    m.add_argument("--rows", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--seeds", type=int, default=20)
    m.add_argument("--boot", type=int, default=10000)
    m.add_argument("--work", default=None)
    c = sub.add_parser("compare")
    c.add_argument("--official", required=True)
    c.add_argument("--blind", required=True)
    c.add_argument("--mc", default=None)
    c.add_argument("--rows", default=None)
    c.add_argument("--set-name", default="DEV", help="name of the row set in the title of compare.md (DEV, VAL, ...)")
    c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return cmd_mc(a) if a.cmd == "mc" else cmd_compare(a)


if __name__ == "__main__":
    sys.exit(main())
