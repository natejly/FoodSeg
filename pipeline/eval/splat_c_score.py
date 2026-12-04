"""splatfuse stage C scoring (docs/SPLAT_FUSION.md section 4): volume use 1 (old recipe) and volume use 2 (blind-spot completion), paired, scene-clustered.

    python -m eval.splat_c_score --stock ROOT --fit FITDIR --far-csv far_items.csv --out DIR [--scenes a,b,...] [--boot 2000] [--freeze frozen_C.json | --write-freeze frozen_C.json]

Items: the stock rows (GT masks, learned correction off) of rungs B and NP; carve-path items only for the completion (rung B plane-closing items have no survivors).  Halves: EVEN scene number = tune
(plates), ODD = check (bowls).  Arms of the unseen volume X (mL; V' = V_final + frac - clip(X, 0, 0.5 survivors), frac = -hidden_model):
  stock    X = frac            off  X = 0             scale  X = s x frac (s fitted on the even half, pooled B + NP, minimising the mean APE)
  oracleT1 / oracleT2  X = the true hidden + far / hidden + farfix cavity (CEILING, uses the truth: what a perfect unseen-volume estimate would give)
  <cond>   X = median over the item's captured views of the completion of that condition's SAM 3D shapes (cond in R, Rref, Idish, Iitem, Isam); `+canon` adds the canonical view; `canon` = canonical only
  <cond>+fb  the same with the do-no-harm fallback to stock frac (median alignment residual > r_max, spread > s_max, < 2 views)
Writes DIR/C_scores.json and DIR/C_scores.md.  Truth (GT) enters ONLY the scoring: V_gt, U* = hidden + far (T1), hidden + farfix cavity (T2).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

CONDS = ("R", "Rref", "Idish", "Iitem", "Isam")
FB_R = (1.5, 2.0, 3.0, 4.0, np.inf)
FB_S = (0.25, 0.5, 1.0, np.inf)


# ------------------------------------------------------------------------------------------------ stats
def boot_stat(vals, scenes, stat=np.median, n=2000, seed=0):
    vals, scenes = np.asarray(vals, float), np.asarray(scenes)
    ok = np.isfinite(vals)
    vals, scenes = vals[ok], scenes[ok]
    if len(vals) == 0:
        return (float("nan"),) * 3
    us = np.unique(scenes)
    groups = [vals[scenes == s] for s in us]
    rng = np.random.default_rng(seed)
    est = np.array([stat(np.concatenate([groups[i] for i in rng.integers(0, len(us), len(us))])) for _ in range(n)])
    return float(stat(vals)), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def fmt(t, d=1):
    return "n/a" if not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


# ------------------------------------------------------------------------------------------------ data
def load_rows(stock: Path, rung: str, scenes: set | None) -> list[dict]:
    rows = []
    for f in sorted((stock / "stock" / rung / "segbench").glob("*.json")):
        if f.name.endswith(".caps.json"):
            continue
        z = json.loads(f.read_text())
        if "error" in z or (scenes is not None and z["scene"] not in scenes):
            continue
        for r in z.get("items", []):
            rows.append({"rung": rung, "scene": z["scene"], "id": int(r["id"]), "name": r.get("name"), "dish": r.get("kind"), "gt": float(r["gt_ml"]), "vfinal": float(r["v_final_ml"]),
                         "frac": -float(r.get("hidden_model") or 0.0), "surv": r.get("survivors_ml"), "hidden": float(r.get("hidden") or 0.0), "far": float(r.get("far") or 0.0),
                         "conv": r.get("convexity"), "path": r.get("path") or "carve", "half": "even" if int(z["scene"][1:]) % 2 == 0 else "odd"})
    return rows


def cavity_table(csv_path: Path) -> dict:
    tab = {}
    for r in csv.DictReader(open(csv_path)):
        if r["masks"] == "gt" and r["path"] == "carve":
            tab[(r["rung"], r["scene"], int(r["item_id"]))] = float(r["c_cavity_dish"]) + float(r["c_cavity_open"])
    return tab


def load_fits(fit_dir) -> dict:
    """fit_dir: one directory or a comma-separated list; the per-scene JSONs are merged (item -> condition -> frame) so conditions fitted in separate jobs can be combined."""
    out: dict = {}
    for d in str(fit_dir).split(","):
        for f in sorted(Path(d).glob("s*.json")):
            z = json.loads(f.read_text())
            tgt = out.setdefault(f.stem, {})
            for iid, conds in z.items():
                for c, fr in conds.items():
                    tgt.setdefault(iid, {}).setdefault(c, {}).update(fr)
    return out


def item_view(fits: dict, scene: str, iid: int, cond: str, rung: str, viewset: str):
    """Per-view records of an item, one condition, one rung: list of dicts with x_ml, resid_mm, table_ml (B only), surv_ml."""
    recs = ((fits.get(scene) or {}).get(str(iid)) or {}).get(cond) or {}
    out = []
    for frame, r in recs.items():
        if viewset == "cap3" and frame == "canon":
            continue
        if viewset == "canon" and frame != "canon":
            continue
        q = r.get(rung)
        if q is not None and (q.get("x_ml") is not None):
            out.append(q)
    return out


def agg_x(views: list[dict]) -> dict | None:
    if not views:
        return None
    x = np.array([v["x_ml"] for v in views])
    surv = float(np.median([v["surv_ml"] for v in views]))
    med = float(np.median(x))
    xs = [v["x_snap_ml"] if v.get("x_snap_ml") is not None else v["x_ml"] for v in views]       # no snap needed (the shape already reaches the floor) = the plain completion
    return {"x": med, "xv": float(np.median([v["x_vox_ml"] for v in views])), "xs": float(np.median(xs)), "resid": float(np.median([v["resid_mm"] for v in views])), "n": len(x), "surv": surv,
            "spread": float((x.max() - x.min()) / max(med, 0.02 * surv))}


def fallback(a: dict | None, r_max: float, s_max: float) -> bool:
    return a is None or a["n"] < 2 or a["resid"] > r_max or a["spread"] > s_max


def vprime(r: dict, x: float, surv: float) -> float:
    return r["vfinal"] + r["frac"] - float(np.clip(x, 0.0, 0.5 * surv))


def ape(v, g):
    return 100.0 * abs(v - g) / g


def sgn(v, g):
    return 100.0 * (v - g) / g


# ------------------------------------------------------------------------------------------------ analysis
def build(rows: list[dict], fits: dict, cav: dict, viewset: str, conds=CONDS) -> list[dict]:
    """One record per (rung, scene, item) carve-path item with the aggregated X of every condition."""
    out = []
    for r in rows:
        if r["path"] != "carve" or r["surv"] is None:
            continue
        rec = dict(r)
        rec["cav"] = cav.get((r["rung"], r["scene"], r["id"]))
        rec["U1"] = r["hidden"] + r["far"]
        rec["U2"] = None if rec["cav"] is None else r["hidden"] + rec["cav"]
        for c in conds:
            rec[c] = agg_x(item_view(fits, r["scene"], r["id"], c, r["rung"], viewset))
        out.append(rec)
    return out


def arm_x(rec: dict, arm: str, s: float, fb: tuple | None) -> tuple[float, float] | None:
    """(X, survivors) of an arm for a record, or None when the arm has no value for the item."""
    surv = float(rec["surv"])
    if arm == "stock":
        return rec["frac"], surv
    if arm == "off":
        return 0.0, surv
    if arm == "scale":
        return s * rec["frac"], surv
    if arm == "oracleT1":                      # CEILING (uses the truth): the true hidden + far of the budget as the unseen volume
        return rec["U1"], surv
    if arm == "oracleT2":
        return (None if rec["U2"] is None else (rec["U2"], surv))
    key = "x"
    if arm.endswith("~snap"):                  # SENSITIVITY: the shape stretched down to the support floor (amendment A3); not selectable
        arm, key = arm[:-5], "xs"
    elif arm.endswith("~vox"):                 # SENSITIVITY: voxel-wise removal outside the dilated shape
        arm, key = arm[:-4], "xv"
    a = rec.get(arm)
    if a is None:
        return None
    if fb is not None and fallback(a, *fb):
        return rec["frac"], surv
    return a[key], a["surv"] if a["surv"] else surv


def summarise(recs: list[dict], arm: str, s: float, fb, boot: int) -> dict | None:
    xs = [(r, arm_x(r, arm, s, fb)) for r in recs]
    xs = [(r, x) for r, x in xs if x is not None]
    if len(xs) < 3:
        return None
    sc = [r["scene"] for r, _ in xs]
    gt = np.array([r["gt"] for r, _ in xs])
    v = np.array([vprime(r, x[0], x[1]) for r, x in xs])
    v0 = np.array([r["vfinal"] for r, _ in xs])
    a, a0 = 100 * np.abs(v - gt) / gt, 100 * np.abs(v0 - gt) / gt
    out = {"n": len(xs), "n_scenes": len(set(sc)), "ape": boot_stat(a, sc, np.median, boot), "ape_mean": boot_stat(a, sc, np.mean, boot), "signed": boot_stat(100 * (v - gt) / gt, sc, np.median, boot),
           "d_ape_vs_stock": boot_stat(a - a0, sc, np.median, boot), "d_ape_mean_vs_stock": boot_stat(a - a0, sc, np.mean, boot)}
    u2 = [(r, x) for r, x in xs if r["U2"] is not None]
    if len(u2) >= 3:
        scu = [r["scene"] for r, _ in u2]
        g = np.array([r["gt"] for r, _ in u2])
        e = np.array([x[0] - r["U2"] for r, x in u2])
        e0 = np.array([r["frac"] - r["U2"] for r, _ in u2])
        out["U2_abs_err_pct"] = boot_stat(100 * np.abs(e) / g, scu, np.mean, boot)
        out["U2_signed_pct"] = boot_stat(100 * e / g, scu, np.mean, boot)
        out["U2_d_abs_vs_stock"] = boot_stat(100 * (np.abs(e) - np.abs(e0)) / g, scu, np.mean, boot)
        out["U2_n"] = len(u2)
        if len({round(x[0], 6) for r, x in u2}) > 2:
            from scipy.stats import spearmanr
            out["U2_spearman"] = float(spearmanr([x[0] for r, x in u2], [r["U2"] for r, x in u2]).correlation)
    return out


def fit_scale(recs: list[dict]) -> float:
    grid = np.arange(0.0, 3.01, 0.05)
    best = min(grid, key=lambda s: np.mean([ape(vprime(r, s * r["frac"], r["surv"]), r["gt"]) for r in recs]))
    return float(best)


def fit_fallback(recs: list[dict], arm: str) -> tuple:
    best, bv = (np.inf, np.inf), np.inf
    for rm in FB_R:
        for sm in FB_S:
            xs = [arm_x(r, arm, 0.0, (rm, sm)) for r in recs]
            if any(x is None for x in xs):
                xs = [x if x is not None else (r["frac"], float(r["surv"])) for r, x in zip(recs, xs)]
            m = np.mean([ape(vprime(r, x[0], x[1]), r["gt"]) for r, x in zip(recs, xs)])
            if m < bv - 1e-9:
                bv, best = m, (rm, sm)
    return best


def volume_use1(rows_b: list[dict], fits: dict, conds: list[str], viewset: str, boot: int) -> dict:
    """Volume use 1 (the old study's frozen recipe, S1 = table clip, consensus = median over the item's views): per-item APE of the SAM 3D volume against GT for every input condition, on the items
    that have a value in ALL conditions shown (carve and plane-closing items alike: the recipe does not use the carve), paired against the stock volume S0 (run_meal rung B) and against R."""
    def s1(r, c):
        recs = ((fits.get(r["scene"]) or {}).get(str(r["id"])) or {}).get(c) or {}
        vals = [x["B"]["table_ml"] for f, x in recs.items() if (f != "canon" if viewset == "cap3" else (f == "canon" if viewset == "canon" else True)) and x.get("B") and x["B"].get("table_ml") is not None]
        return float(np.median(vals)) if vals else None
    use = [c for c in conds if c in ("R", "Rref", "Idish", "Iitem", "Isam")]
    items = [r for r in rows_b if all(s1(r, c) is not None for c in use)]
    out = {"n": len(items), "n_scenes": len({r["scene"] for r in items}), "conds": use, "arms": {}}
    if len(items) < 3:
        return out
    sc = [r["scene"] for r in items]
    gt = np.array([r["gt"] for r in items])
    v0 = np.array([r["vfinal"] for r in items])
    a0 = 100 * np.abs(v0 - gt) / gt
    out["arms"]["S0 stock (run_meal B)"] = {"ape": boot_stat(a0, sc, np.median, boot), "signed": boot_stat(100 * (v0 - gt) / gt, sc, np.median, boot)}
    vR = None
    for c in use:
        v = np.array([s1(r, c) for r in items])
        a = 100 * np.abs(v - gt) / gt
        e = {"ape": boot_stat(a, sc, np.median, boot), "signed": boot_stat(100 * (v - gt) / gt, sc, np.median, boot), "d_vs_S0": boot_stat(a - a0, sc, np.median, boot)}
        if c == "R":
            vR = a
        elif vR is not None:
            e["d_vs_R"] = boot_stat(a - vR, sc, np.median, boot)
        out["arms"]["S1 " + c] = e
    return out


def pair_diff(recs: list[dict], a: str, b: str, s: float, fb_a, fb_b, boot: int) -> dict | None:
    """Paired b - a on the items where both arms have a value: change of the per-item APE (points) and of the unseen-volume error |X - U2| (% of V_true); scene-clustered CI."""
    xa = [(r, arm_x(r, a, s, fb_a), arm_x(r, b, s, fb_b)) for r in recs]
    xa = [(r, x, y) for r, x, y in xa if x is not None and y is not None]
    if len(xa) < 3:
        return None
    sc = [r["scene"] for r, _, _ in xa]
    gt = np.array([r["gt"] for r, _, _ in xa])
    d_ape = np.array([ape(vprime(r, y[0], y[1]), r["gt"]) - ape(vprime(r, x[0], x[1]), r["gt"]) for r, x, y in xa])
    out = {"n": len(xa), "d_ape": boot_stat(d_ape, sc, np.median, boot), "d_ape_mean": boot_stat(d_ape, sc, np.mean, boot)}
    u = [(r, x, y) for r, x, y in xa if r["U2"] is not None]
    if len(u) >= 3:
        out["d_abs_U2_pct"] = boot_stat([100 * (abs(y[0] - r["U2"]) - abs(x[0] - r["U2"])) / r["gt"] for r, x, y in u], [r["scene"] for r, _, _ in u], np.mean, boot)
        out["n_U2"] = len(u)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--fit", required=True, help="fit directory or a comma-separated list of directories (merged)")
    ap.add_argument("--far-csv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", default="")
    ap.add_argument("--viewset", default="cap3", choices=["cap3", "cap4", "canon"])
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--freeze", type=Path, default=None, help="read the frozen (s, fallback thresholds) from this file instead of fitting on the even half")
    ap.add_argument("--write-freeze", type=Path, default=None)
    ap.add_argument("--only-half", default="all", choices=["all", "even", "odd"], help="restrict every table to this half (the freeze run uses `even`: the odd half is not touched before the thresholds are committed)")
    a = ap.parse_args(argv)
    scenes = set(a.scenes.split(",")) if a.scenes else None
    cav = cavity_table(a.far_csv)
    fits = load_fits(a.fit)
    conds = [c for c in CONDS if any(c in (v.get(i) or {}) for v in fits.values() for i in v)] or list(CONDS)
    res: dict = {"viewset": a.viewset, "conds": conds}
    allrecs = {}
    for rung in ("B", "NP"):
        allrecs[rung] = [r for r in build(load_rows(a.stock, rung, scenes), fits, cav, a.viewset, conds) if a.only_half == "all" or r["half"] == a.only_half]
    # ---- freeze (even half, pooled B + NP)
    even = [r for rung in allrecs for r in allrecs[rung] if r["half"] == "even"]
    odd = [r for rung in allrecs for r in allrecs[rung] if r["half"] == "odd"]
    if a.freeze:
        fz = json.loads(a.freeze.read_text())
    else:
        fz = {"scale_s": fit_scale(even), "fallback": {}}
        for c in conds:
            ev = [r for r in even if r.get(c) is not None]
            fz["fallback"][c] = list(fit_fallback(ev, c)) if len(ev) >= 5 else [float("inf"), float("inf")]
    fz = json.loads(json.dumps(fz, default=lambda x: None if x is None else float(x)))
    res["frozen"] = fz
    if a.write_freeze:
        a.write_freeze.write_text(json.dumps(fz, indent=1))
    arms = ["stock", "off", "scale", "oracleT1", "oracleT2"] + [c for c in conds] + [c + "+fb" for c in conds] + [c + "~snap" for c in conds] + [c + "~vox" for c in conds]

    def run(arm, recs):
        fb = None
        base = arm
        if arm.endswith("+fb"):
            base = arm[:-3]
            fb = tuple(1e9 if (x is None or x == float("inf")) else x for x in fz["fallback"].get(base, [1e9, 1e9]))
        return summarise(recs, base, fz["scale_s"], fb, a.boot)
    out = {}
    for rung in ("B", "NP"):
        for half, sel in (("even", lambda r: r["half"] == "even"), ("odd", lambda r: r["half"] == "odd"), ("all", lambda r: True)):
            recs = [r for r in allrecs[rung] if sel(r)]
            out[f"{rung}/{half}"] = {"n_items": len(recs), "arms": {arm: run(arm, recs) for arm in arms}}
    res["tables"] = out
    # ---- common items per condition (the paired comparison between inputs)
    common = {}
    for rung in ("B", "NP"):
        recs = [r for r in allrecs[rung] if all(r.get(c) is not None for c in ("R", "Idish", "Iitem"))]
        common[rung] = {"n": len(recs), "arms": {arm: summarise(recs, arm if not arm.endswith("+fb") else arm[:-3], fz["scale_s"], None if not arm.endswith("+fb") else tuple(1e9 if (x is None or x == float("inf")) else x for x in fz["fallback"].get(arm[:-3], [1e9, 1e9])), a.boot) for arm in ["stock", "off", "scale", "R", "Rref", "Idish", "Iitem", "R+fb", "Idish+fb", "Iitem+fb"] if arm.split("+")[0] in conds or arm in ("stock", "off", "scale")}}
    res["common_RIdishIitem"] = common
    fbf = lambda c: tuple(1e9 if (x is None or x == float("inf")) else x for x in fz["fallback"].get(c, [1e9, 1e9]))        # noqa: E731
    res["paired_inputs"] = {}
    for rung in ("B", "NP"):
        for half in ("all", "even", "odd"):
            recs = [r for r in allrecs[rung] if half == "all" or r["half"] == half]
            for aa, bb in (("R", "Idish"), ("R", "Iitem"), ("Iitem", "Idish"), ("Idish", "Isam"), ("R", "Rref"), ("scale", "R"), ("scale", "Rref"), ("scale", "Idish"), ("scale", "Isam"), ("stock", "scale")):
                if (aa in conds or aa in ("stock", "scale")) and bb in conds + ["scale"]:
                    for fbm in ("", "+fb"):
                        res["paired_inputs"][f"{rung}/{half}/{bb}{fbm} - {aa}{fbm}"] = pair_diff(recs, aa, bb, fz["scale_s"], fbf(aa) if fbm else None, fbf(bb) if fbm else None, a.boot)
    rows_B_all = [r for r in load_rows(a.stock, "B", scenes) if a.only_half == "all" or r["half"] == a.only_half]
    res["volume_use1"] = {"B": volume_use1(rows_B_all, fits, conds, a.viewset, a.boot)}
    # ---- strata and heavy tail for the main arms at the check half
    far_items = sorted([r for r in allrecs["B"]], key=lambda r: -r["far"])[:10]
    top = {(r["scene"], r["id"]) for r in far_items}
    strata = {}
    for rung in ("B", "NP"):
        for name, sel in (("plate", lambda r: r["dish"] == "plate"), ("bowl", lambda r: r["dish"] == "bowl"), ("heavy-tail 10", lambda r: (r["scene"], r["id"]) in top),
                          ("rest", lambda r: (r["scene"], r["id"]) not in top), ("convex", lambda r: (r["conv"] or 0) >= np.median([x["conv"] or 0 for x in allrecs[rung]])),
                          ("concave", lambda r: (r["conv"] or 0) < np.median([x["conv"] or 0 for x in allrecs[rung]]))):
            recs = [r for r in allrecs[rung] if sel(r)]
            strata[f"{rung}/{name}"] = {"n_items": len(recs), "arms": {arm: run(arm, recs) for arm in ["stock", "off", "scale", "oracleT1", "oracleT2"] + list(conds) + [c + "+fb" for c in conds]}}
    res["strata"] = strata
    res["heavy_tail"] = [{"scene": r["scene"], "id": r["id"], "name": r["name"], "dish": r["dish"], "far_B": r["far"], "gt": r["gt"]} for r in far_items]
    # ---- decision rule at the check half
    dec = {}
    for c in conds:
        for fbk in ("", "+fb"):
            arm = c + fbk
            good = {}
            for rung in ("B", "NP"):
                t = out[f"{rung}/odd"]["arms"].get(arm)
                if t is None:
                    good[rung] = None
                    continue
                lo, hi = t["d_ape_vs_stock"][1], t["d_ape_vs_stock"][2]
                good[rung] = "improves" if hi < 0 else ("worse" if lo > 0 else "null")
            if any(v is None for v in good.values()):
                dec[arm] = {"rungs": good, "verdict": "not scored"}
                continue
            guard = all((strata.get(f"{r}/{d}", {}).get("arms", {}).get(arm) or {}).get("d_ape_vs_stock", [0.0])[0] <= 1.0 for r in ("B", "NP") for d in ("plate", "bowl"))
            if good["B"] == "improves" and good["NP"] == "improves":
                v = "ADOPT" if guard else "IMPROVES at both rungs but violates the plate / bowl +1.0 guard"
            elif good["B"] == "improves":
                v = "COMPENSATION (helps B, not NP)"
            elif "worse" in good.values():
                v = "HARMFUL"
            else:
                v = "NULL"
            dec[arm] = {"rungs": good, "verdict": v}
    res["decision_rule_odd_half"] = dec
    # ---- fallback rate under the frozen thresholds (share of carve-path items that use the stock frac), per condition / rung / half
    fbr = {}
    for c in conds:
        th = tuple(1e9 if (x is None or x == float("inf")) else x for x in fz["fallback"].get(c, [1e9, 1e9]))
        for rung in ("B", "NP"):
            for half in ("even", "odd", "all"):
                rs = [r for r in allrecs[rung] if half == "all" or r["half"] == half]
                if rs:
                    fbr[f"{c}/{rung}/{half}"] = {"n": len(rs), "no_mesh_or_x": float(np.mean([r.get(c) is None for r in rs])), "fallback_share": float(np.mean([fallback(r.get(c), *th) for r in rs])), "thresholds": list(th)}
    res["fallback_rate"] = fbr
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "C_scores.json").write_text(json.dumps(res, indent=1, default=float))
    L = [f"# Stage C scores (viewset {a.viewset}); frozen s = {fz['scale_s']:.2f}; fallback (r_max mm, s_max) per condition: " + ", ".join(f"{k} {v}" for k, v in fz["fallback"].items()), ""]
    for key, t in out.items():
        L += [f"## {key}: {t['n_items']} carve-path items", "| arm | n | APE median [CI] | APE mean | signed median [CI] | paired dAPE vs stock (median) [CI] | dAPE mean [CI] | U2 |abs err| % of V (mean) | U2 signed | U2 d|err| vs stock | Spearman(X, U2) |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for arm, s in t["arms"].items():
            if s is None:
                continue
            L.append(f"| {arm} | {s['n']} | {fmt(s['ape'])} | {s['ape_mean'][0]:.1f} | {fmt(s['signed'])} | {fmt(s['d_ape_vs_stock'])} | {fmt(s['d_ape_mean_vs_stock'])} | "
                     + (f"{fmt(s['U2_abs_err_pct'])} (n={s['U2_n']}) | {fmt(s['U2_signed_pct'])} | {fmt(s['U2_d_abs_vs_stock'])} | {s.get('U2_spearman', float('nan')):.2f} |" if "U2_abs_err_pct" in s else "| | | |"))
        L.append("")
    L += ["## Paired input comparison (b - a on the items where both have a value; negative = b better)", "| rung / half / comparison | n | d APE median [CI] | d APE mean [CI] | d |X - U2| % of V (mean) [CI] |", "|---|---|---|---|---|"]
    for k, e in res["paired_inputs"].items():
        if e:
            L.append(f"| {k} | {e['n']} | {fmt(e['d_ape'])} | {fmt(e['d_ape_mean'])} | " + (f"{fmt(e['d_abs_U2_pct'])} (n={e['n_U2']})" if "d_abs_U2_pct" in e else "") + " |")
    L += [""]
    vu = res["volume_use1"]["B"]
    L += [f"## Volume use 1 (old recipe: S1 table clip, consensus over the item's views) at rung B, {vu['n']} items in {vu.get('n_scenes')} scenes with every shown condition", "| volume | APE median [CI] | signed median [CI] | paired vs S0 [CI] | paired vs R [CI] |", "|---|---|---|---|---|"]
    for k, e in vu["arms"].items():
        L.append(f"| {k} | {fmt(e['ape'])} | {fmt(e['signed'])} | {fmt(e['d_vs_S0']) if 'd_vs_S0' in e else ''} | {fmt(e['d_vs_R']) if 'd_vs_R' in e else ''} |")
    L += [""]
    L += ["## Fallback rate under the frozen thresholds (share of the carve-path items that use the stock frac)", "| condition / rung / half | n | no value | falls back | (r_max mm, s_max) |", "|---|---|---|---|---|"]
    for k, e in res.get("fallback_rate", {}).items():
        L.append(f"| {k} | {e['n']} | {100 * e['no_mesh_or_x']:.0f} % | {100 * e['fallback_share']:.0f} % | {e['thresholds'][0]:.3g}, {e['thresholds'][1]:.3g} |")
    L += [""]
    L += ["## decision rule on the odd (check) half, thresholds frozen on the even half", "| arm | rung B | rung NP | verdict |", "|---|---|---|---|"]
    for arm, d in dec.items():
        L.append(f"| {arm} | {d['rungs'].get('B')} | {d['rungs'].get('NP')} | {d['verdict']} |")
    (a.out / "C_scores.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
