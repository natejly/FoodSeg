"""Tier 1b of the posereal study (docs/POSE_REALISTIC.md amendment A2 items 4 and 5, A3 item 15): the forced-carve twins and sigma by frame subset.  numpy only, runs locally on copied JSONs.

    python -m eval.par_posereal_agg g4  --runs ROOT --arms T0,T2,T6s,T6 --scenes FILE|ids [--strict] [--out FILE]        (gate G4: exit 0 PASS / PASS_ENV_DRIFT / NA, 3 STOP)
    python -m eval.par_posereal_agg agg --runs ROOT ...                                                                    (also writes twins.{md,json} and sigma.{md,json} when twin runs exist)

Descriptive supplement: nothing here issues a label or changes one (A2: sections 4 and 5, the labels and the flags are unchanged), and the conditions are not in `eval.par_posereal.CONDS`: the reading rule
of `eval.par_posereal_agg` never sees them.  The runs: C0c, Gc, RFc = C0, G, RF with `--kw '{"volume": "carve"}'` (the estimator forced to carve; refinement ON, rung B, the same scans / variants), tag
`<arm>__<cond>c`, with the gate-sigma hook of `eval.par_posereal_run --sigma-hook` armed.

Gate G4, graded like G2 (A1.7, A3.1: PASS inside 1e-6 mL, PASS_ENV_DRIFT inside 0.1 % of the item's volume V_final, STOP otherwise), per arm and base condition (C0, G, RF):
  (a) on the scenes where the untwinned run chose carve, the twin's `total_ml` equals the untwinned one per item (same item set, same path);
  (b) every twin item has path carve (on every scene);
  (c) sigma is unchanged: the twin's `run.carve.sigma_mm` equals the untwinned run's (the same graded rule, in mm: 1e-6 mm, then 0.1 % of sigma; both absent = equal, one absent = STOP).
A STOP withholds the twin tables (no number is read); the sigma tables carry the G4 status and their own check of sigma(all frames) against `run.carve.sigma_mm` (0.05 mm).

Reported (A2 item 4): per arm and condition the twin against the untwinned median APE and signed bias with the paired difference (`eval.par_posereal_agg.compare`, scene-clustered bootstrap, 2000
resamples, seed 0); the share of items whose untwinned path is plane (the only items a twin changes) and, on those items, the per-item change of volume (mL and % of V_gt) and of APE; the contrasts
T2 - T0, T6 - T2 and T6s - T6 within C0c, Gc, RFc next to the untwinned ones.  (A2 item 5) per arm and condition, median over the scenes with scene-clustered intervals: sigma(all frames) (checked against
`run.carve.sigma_mm` to 0.05 mm), sigma(steep), sigma(low), the scenes above 12 mm with all frames and with steep frames only, the paired sigma(all) - sigma(steep), the 35-degree elevation split for every
arm, and sigma under RF next to the real scans' 2.25 and 4.39 mm (a check of the matched model, not a tuning target).  Steep: T0 all frames; T2 frames with index below 24; T6 and T6s the frames whose
TRUE camera elevation (spec GT) is 35 degrees or more; low = the others (T2: the appended frames).  Sigma of a subset is rebuilt from the per-view histograms (200 bins of 0.1 mm over 0-20 mm) of the sidecars.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eval import lowring_agg as LA
from eval import par_posereal_agg as AG
from eval.par_posereal import CARVE_TWINS, SIGMA_BIN_MM, SIGMA_BINS, SIGMA_GATE_MM, SIGMA_STEEP_DEG, STOCK_N

REPO = Path(__file__).resolve().parents[2]
CARVE_PAIRS = tuple((c.base, tag) for tag, c in CARVE_TWINS.items())               # (C0, C0c), (G, Gc), (RF, RFc)
CONTRASTS = (("T2", "T0"), ("T6", "T2"), ("T6s", "T6"))
SIGMA_ABS_MM, SIGMA_REL = 1e-6, 1e-3                                                 # G4 (c): the graded rule of G2, in mm
SIGMA_CHECK_MM = 0.05                                                                # A2 item 5: sigma(all) from the histograms against run.carve.sigma_mm
SIGMA_MIN_PX = 2000                                                                  # the estimator needs more than this many table pixels (foodscan.volume.depth_noise_sigma)
REAL_SIGMA_DECLARED = {"20261017_212836": 2.25, "20261017_213105": 4.39}             # A2 item 2 (292 and 207 views, gate on); read from the committed run jsons when they are present
REAL_RUNS = REPO / "results" / "frozen" / "real_runs" / "runs" / "BASE" / "real"
SUBSETS = ("all", "steep", "low", "hi35", "lo35")


# ------------------------------------------------------------------------------------------------------------- helpers
def med_ci(vals, boot: int = AG.BOOT):
    """Median over scenes (one value per scene) with the scene-clustered percentile interval of `eval.lowring_agg.boot_stat` (seed 0).  None when there is no value."""
    v = [float(x) for x in vals if x is not None and np.isfinite(x)]
    if not v:
        return None
    return list(LA.boot_stat([(np.array([x]),) for x in v], lambda s: float(np.median(s[0])), boot))


def run_sigma(runs: dict, t: str, scene: str, rung: str = "B") -> tuple:
    """(record present, sigma mm) of one run: `run.carve.sigma_mm` of its json (what the gate used), else the `sigma_mm` of its item rows."""
    c = (runs.get("carve") or {}).get((t, rung, scene))
    if isinstance(c, dict) and c:
        return True, c.get("sigma_mm")
    for k, r in runs["R"].get(t, {}).get(rung, {}).items():
        if k[0] == scene and "sigma_mm" in r:
            return True, r["sigma_mm"]
    return False, None


def sigma_pair_status(a, b) -> str:
    """Graded equality of two sigmas (mm): PASS within 1e-6 mm, PASS_ENV_DRIFT within 0.1 % of sigma, STOP beyond; both None = PASS, one None = STOP."""
    if a is None and b is None:
        return "PASS"
    if a is None or b is None:
        return "STOP"
    d = abs(float(a) - float(b))
    if d <= SIGMA_ABS_MM:
        return "PASS"
    return "PASS_ENV_DRIFT" if d <= max(SIGMA_ABS_MM, SIGMA_REL * abs(float(a))) else "STOP"


# ------------------------------------------------------------------------------------------------------------- gate G4
def grade_cell(runs: dict, arm: str, base: str, twin: str, scenes, strict: bool = False) -> dict:
    """G4 of one arm and one base condition (module doc)."""
    R = runs["R"]
    tb, tt = AG.tag(arm, base), AG.tag(arm, twin)
    want = sorted(set(scenes))
    have = sorted(AG.scenes_of(R, tb) & AG.scenes_of(R, tt) & set(want))
    rb, rt = R.get(tb, {}).get("B", {}), R.get(tt, {}).get("B", {})
    paths = {s: {r.get("path", "carve") for k, r in rb.items() if k[0] == s} for s in have}
    carve_scenes = [s for s in have if paths[s] == {"carve"}]
    plane_scenes = [s for s in have if paths[s] != {"carve"}]
    tot = AG.grade(rb, rt, carve_scenes)
    bad_path = sorted(list(k) for k, r in rt.items() if k[0] in have and r.get("path", "carve") != "carve")
    path_status = "STOP" if bad_path else ("PASS" if any(k[0] in have for k in rt) else "NA")
    sig, sig_status = {}, []
    for s in have:
        okb, vb = run_sigma(runs, tb, s)
        okt, vt = run_sigma(runs, tt, s)
        st = sigma_pair_status(vb, vt) if (okb and okt) else "STOP"
        sig[s] = {"untwinned_mm": vb, "twin_mm": vt, "status": st, "recorded": bool(okb and okt)}
        sig_status.append(st)
    sigma_state = AG._worst(sig_status)
    out = {"arm": arm, "base": base, "twin": twin, "scenes_have": have, "scenes_carve": carve_scenes, "scenes_plane": plane_scenes, "scenes_missing": sorted(set(want) - set(have)),
           "totals": {k: tot.get(k) for k in ("status", "n_items", "n_scenes", "item_set_equal", "path_equal", "max_abs_diff_ml", "max_rel_diff", "worst_item")}, "twin_items_not_carve": bad_path[:10],
           "path_status": path_status, "sigma_status": sigma_state, "sigma_max_abs_diff_mm": max((abs(v["untwinned_mm"] - v["twin_mm"]) for v in sig.values() if v["untwinned_mm"] is not None and v["twin_mm"] is not None), default=None),
           "sigma_unrecorded": sorted(s for s, v in sig.items() if not v["recorded"])}
    out["status"] = AG._worst([tot["status"], path_status, sigma_state])
    if strict and out["scenes_missing"]:
        out["status"] = "STOP"
        out["why"] = "requested scenes without a valid untwinned or twin run: " + ",".join(out["scenes_missing"])
    return out


def run_g4(runs: dict, arms, scenes, strict: bool = False) -> dict:
    """Gate G4 over every arm and base condition (C0, G, RF), graded like G2; the worst status overall.  `strict` (the task gate): a requested scene without both runs is a STOP."""
    cells = {a: {b: grade_cell(runs, a, b, t, scenes, strict) for b, t in CARVE_PAIRS} for a in arms}
    st = [c["status"] for per in cells.values() for c in per.values()]
    status = AG._worst(st)
    return {"status": status, "env_drift": "PASS_ENV_DRIFT" in st, "stop": "STOP" in st, "per_arm": cells}


# ------------------------------------------------------------------------------------------------------------- twin tables (A2 item 4)
def _item_stat(keys: list, x, boot: int):
    return list(LA.boot_stat(LA.by_scene(keys, np.asarray(x, float)), lambda s: float(np.median(s[0])), boot))


def twin_vs_untwinned(R: dict, arm: str, base: str, twin: str, expected, boot: int) -> dict:
    """The twin against the untwinned run on the same items: `compare` (twin - untwinned, scene-clustered), the share of items whose untwinned path is plane, and on those items the per-item change of
    volume (mL, % of V_gt) and of APE (points) with scene-clustered intervals."""
    tb, tt = AG.tag(arm, base), AG.tag(arm, twin)
    c = AG.compare(R, tt, tb, expected, boot)
    out: dict = {"compare": c, "plane": None}
    if not c.get("n"):
        return out
    sc = AG.scenes_of(R, tt) & AG.scenes_of(R, tb) & set(expected)
    ks = LA.matched(R, tt, "B", tb, sc)
    plane = [k for k in ks if R[tb]["B"][k].get("path", "carve") == "plane"]
    out["share_plane_items"] = len(plane) / len(ks)
    out["n_plane_items"], out["n_plane_scenes"] = len(plane), len({k[0] for k in plane})
    twin_keys, base_keys = {k for k in R[tt]["B"] if k[0] in sc}, {k for k in R[tb]["B"] if k[0] in sc}          # a forced carve can keep an item the plane path lost (or the reverse): counted, never paired
    out["n_twin"], out["n_untwinned"] = len(twin_keys), len(base_keys)
    out["twin_only"], out["untwinned_only"] = [list(k) for k in sorted(twin_keys - base_keys)[:10]], [list(k) for k in sorted(base_keys - twin_keys)[:10]]
    if plane:
        dv = np.array([R[tt]["B"][k]["total_ml"] - R[tb]["B"][k]["total_ml"] for k in plane])
        gt = np.array([R[tb]["B"][k]["gt_ml"] for k in plane])
        da = np.array([LA.ape(R[tt]["B"][k]) - LA.ape(R[tb]["B"][k]) for k in plane])
        out["plane"] = {"n": len(plane), "n_scenes": len({k[0] for k in plane}), "dV_ml": _item_stat(plane, dv, boot), "dV_pct_of_gt": _item_stat(plane, 100.0 * dv / gt, boot), "dAPE": _item_stat(plane, da, boot),
                        "share_worse": float(np.mean(da > 0)), "share_better": float(np.mean(da < 0))}
    return out


def restricted_to_untwinned(R: dict) -> dict:
    """R with the rung-B rows of every forced-carve twin restricted to the items of its untwinned run (same arm, base condition)."""
    out = dict(R)
    for t, rows in R.items():
        arm, _, cond = t.partition("__")
        base = next((b for b, tw in CARVE_PAIRS if tw == cond), None)
        if base and f"{arm}__{base}" in R and "B" in rows:
            allowed = R[f"{arm}__{base}"].get("B", {})
            out[t] = {**rows, "B": {k: r for k, r in rows["B"].items() if k in allowed}}
    return out


def contrast_tables(R: dict, expected, boot: int) -> dict:
    """T2 - T0, T6 - T2 and T6s - T6 within each of C0, G, RF and their forced-carve twins (paired on the items both arms have).  A twin's rows are restricted to the items of its untwinned run, so that the twin
    contrast and the untwinned one rest on the same items (a forced carve can keep an item the published rows lack: T6s s902016 item 3)."""
    R = restricted_to_untwinned(R)
    out: dict = {}
    for cond in ("C0", "G", "RF", "C0c", "Gc", "RFc"):
        row = {}
        for a, b in CONTRASTS:
            ta, tb = AG.tag(a, cond), AG.tag(b, cond)
            if ta in R and tb in R:
                x = AG.compare(R, ta, tb, expected, boot)
                if x.get("n"):
                    row[f"{a}-{b}"] = x
        if row:
            out[cond] = row
    return out


# ------------------------------------------------------------------------------------------------------------- sigma by frame subset (A2 item 5)
def hist_matrix(blk: dict):
    """The per-view histograms of a sidecar `sigma` block as an (n_views, bins) integer array, None when absent or malformed."""
    h = blk.get("hist") if isinstance(blk, dict) else None
    if not h:
        return None
    a = np.asarray(h, dtype=np.int64)
    return a if a.ndim == 2 and a.shape[1] == int(blk.get("bins", SIGMA_BINS)) else None


def sigma_from_counts(counts, bin_mm: float = SIGMA_BIN_MM):
    """1.4826 x the median |residual| (mm) read off pooled bin counts, linear inside the bin: the gate's estimator (`foodscan.volume.depth_noise_sigma`: median about ZERO of the table residuals) with the
    resolution of the histogram; None at 2000 pixels or fewer (the estimator's rule)."""
    c = np.clip(np.nan_to_num(np.asarray(counts, float)), 0.0, None)                       # a corrupt count (negative, NaN) is no pixel
    n = float(c.sum())
    if n <= SIGMA_MIN_PX:
        return None
    cum = np.cumsum(c)
    half = n / 2.0
    j = int(np.searchsorted(cum, half, side="left"))
    before = float(cum[j - 1]) if j > 0 else 0.0
    frac = (half - before) / c[j] if c[j] > 0 else 0.5
    return 1.4826 * (j + frac) * bin_mm


def frame_sets(arm: str, view_index, elev) -> dict:
    """Positions (in the list of views) of the frame subsets of one scene: all; steep (T0 all frames, T2 frame index below 24, T6 / T6s true elevation of at least 35 degrees); low (T0 none, T2 the
    appended frames, T6 / T6s the others); hi35 / lo35 (the 35-degree split of every arm).  A subset that cannot be formed (no frame index / no elevation recorded) is None."""
    n = len(view_index) if view_index is not None else (len(elev) if elev is not None else None)
    if n is None:
        return {k: None for k in SUBSETS}
    sets: dict = {"all": list(range(n)), "steep": None, "low": None, "hi35": None, "lo35": None}
    if elev is not None and len(elev) == n and all(e is not None for e in elev):
        sets["hi35"] = [k for k in range(n) if elev[k] >= SIGMA_STEEP_DEG]
        sets["lo35"] = [k for k in range(n) if elev[k] < SIGMA_STEEP_DEG]
    if arm == "T0":
        sets["steep"], sets["low"] = list(range(n)), []
    elif arm == "T2":
        if view_index is not None:
            sets["steep"] = [k for k in range(n) if view_index[k] < STOCK_N]
            sets["low"] = [k for k in range(n) if view_index[k] >= STOCK_N]
    else:
        sets["steep"], sets["low"] = sets["hi35"], sets["lo35"]
    return sets


def scene_sigma(blk: dict, arm: str, sigma_run_mm) -> dict | None:
    """Sigma (mm) of one scene for every frame subset from its sidecar block, with the check of sigma(all) against the gate's own value `run.carve.sigma_mm` (A2 item 5: 0.05 mm) and against the value the
    hook saw returned (exact).  None when the hook recorded nothing."""
    H = hist_matrix(blk)
    if not blk or not blk.get("recorded") or H is None:
        return None
    sets = frame_sets(arm, blk.get("view_index"), blk.get("elev_true_deg"))
    out: dict = {"n_views": {k: (None if v is None else len(v)) for k, v in sets.items()}}
    for k, idx in sets.items():
        out[k] = None if idx is None or not len(idx) else sigma_from_counts(H[idx].sum(axis=0))
    out["sigma_run_mm"] = None if sigma_run_mm is None else float(sigma_run_mm)
    out["hook_mm"] = blk.get("sigma_hook_mm")
    out["diff_all_vs_run_mm"] = None if (out["all"] is None or sigma_run_mm is None) else abs(out["all"] - float(sigma_run_mm))
    out["hook_vs_run_mm"] = None if (out["hook_mm"] is None or sigma_run_mm is None) else abs(float(out["hook_mm"]) - float(sigma_run_mm))
    out["both_none"] = out["all"] is None and sigma_run_mm is None
    out["plane_tilt_deg"], out["gravity_fallback"] = blk.get("plane_tilt_deg"), blk.get("gravity_fallback")
    return out


def summarize_sigma(per_scene: dict, boot: int) -> dict:
    """Median over the scenes with scene-clustered intervals: sigma(all), steep, low, the 35-degree split; the scenes above 12 mm with all frames and with steep frames only; the paired sigma(all) -
    sigma(steep); the check of sigma(all) against run.carve.sigma_mm."""
    recs = [r for r in per_scene.values() if r]
    out: dict = {"n_scenes": len(recs), "scenes": sorted(s for s, r in per_scene.items() if r)}
    for k in SUBSETS:
        vals = [r[k] for r in recs if r[k] is not None]
        out[k] = {"n": len(vals), "median_ci": med_ci(vals, boot)}
    for k in ("all", "steep"):
        vals = [r[k] for r in recs if r[k] is not None]
        out["above_" + k] = {"n_above": int(sum(v > SIGMA_GATE_MM for v in vals)), "n_defined": len(vals)}
    d = [r["all"] - r["steep"] for r in recs if r["all"] is not None and r["steep"] is not None]
    out["paired_all_minus_steep"] = {"n": len(d), "median_ci": med_ci(d, boot), "n_scenes_steep_lower": int(sum(x > 0 for x in d))}
    diffs = [r["diff_all_vs_run_mm"] for r in recs if r["diff_all_vs_run_mm"] is not None]
    hooks = [r["hook_vs_run_mm"] for r in recs if r["hook_vs_run_mm"] is not None]
    consistent = [bool(r["both_none"] or (r["diff_all_vs_run_mm"] is not None and r["diff_all_vs_run_mm"] <= SIGMA_CHECK_MM)) for r in recs]          # a histogram value where the gate had none (or the reverse) is not consistent
    out["check"] = {"n": len(diffs), "max_abs_diff_mm": max(diffs) if diffs else None, "tolerance_mm": SIGMA_CHECK_MM, "ok": bool(recs) and all(consistent), "n_inconsistent": len(consistent) - sum(consistent),
                    "n_unchecked": len(recs) - len(diffs), "hook_max_abs_diff_mm": max(hooks) if hooks else None}
    out["gravity_fallback_scenes"] = int(sum(bool(r["gravity_fallback"]) for r in recs))
    out["n_without_elevation"] = int(sum(r["n_views"]["hi35"] is None for r in recs))
    return out


def sigma_tables(runs: dict, arms, expected, boot: int) -> dict:
    """Per arm and forced-carve twin condition (the hook is armed in tier 1b only), the sigma summary of `summarize_sigma` from the sidecars of the scenes."""
    out: dict = {}
    for a in arms:
        for _, twin in CARVE_PAIRS:
            t = AG.tag(a, twin)
            per = {}
            for s in sorted(expected):
                blk = (runs["meta"].get((t, "B", s)) or {}).get("sigma")
                if blk is None:
                    continue
                per[s] = scene_sigma(blk, a, run_sigma(runs, t, s)[1])
            if per:
                out.setdefault(a, {})[twin] = {**summarize_sigma(per, boot), "per_scene": {s: r for s, r in per.items()}}
    return out


def stored_sigma(runs: dict, arms, expected, boot: int) -> dict:
    """The gate's own sigma (`run.carve.sigma_mm`, stored in every run json: no hook needed) per arm and condition, median over the scenes with the interval, the scenes above 12 mm and the gate decisions."""
    out: dict = {}
    for a in arms:
        for cond in ("C0", "G", "RF", "C0c", "Gc", "RFc"):
            t = AG.tag(a, cond)
            vals, on = [], 0
            have = sorted(AG.scenes_of(runs["R"], t) & set(expected))
            for s in have:
                ok, v = run_sigma(runs, t, s)
                c = (runs.get("carve") or {}).get((t, "B", s)) or {}
                vals.append(v)
                on += bool(c.get("used"))
            if have:
                f = [x for x in vals if x is not None]
                out.setdefault(a, {})[cond] = {"n_scenes": len(have), "median_ci": med_ci(f, boot), "n_above": int(sum(x > SIGMA_GATE_MM for x in f)), "n_defined": len(f), "gate_on": on}
    return out


def real_sigmas() -> dict:
    """The real scans' sigma (mm): the committed run jsons (`support.carve.sigma_mm` of results/frozen/real_runs/runs/BASE/real) when present, else the values declared in A2 item 2."""
    out = {}
    if REAL_RUNS.is_dir():
        for f in sorted(REAL_RUNS.glob("*_scan.json")):
            try:
                out[f.name.replace("_scan.json", "")] = float(json.loads(f.read_text())["support"]["carve"]["sigma_mm"])
            except Exception:                                                           # noqa: BLE001
                pass
    return {"values_mm": out or dict(REAL_SIGMA_DECLARED), "source": "results/frozen/real_runs/runs/BASE/real/*.json (support.carve.sigma_mm)" if out else "declared in A2 item 2 (2.25 and 4.39 mm)"}


# ------------------------------------------------------------------------------------------------------------- report
def twin_tags(arms) -> list:
    return [AG.tag(a, t) for a in arms for t in CARVE_TWINS]


def has_twins(R: dict, arms) -> bool:
    return any(t in R for t in twin_tags(arms))


def report(runs: dict, arms, expected, boot: int = AG.BOOT, strict: bool = False) -> dict:
    """Gate G4, the twin tables, the contrasts and the sigma tables of tier 1b from the runs loaded by `par_posereal_agg.load_runs`."""
    R = runs["R"]
    expected = sorted(expected)
    rep: dict = {"schema": 1, "amendment": "A2 items 4 and 5", "boot": boot, "scenes": expected, "arms": list(arms), "g4": run_g4(runs, arms, expected, strict)}
    rep["readable"] = not rep["g4"]["stop"]
    rep["twins"] = {a: {b: twin_vs_untwinned(R, a, b, t, expected, boot) for b, t in CARVE_PAIRS if AG.tag(a, t) in R and AG.tag(a, b) in R} for a in arms}
    rep["contrasts"] = contrast_tables(R, expected, boot)
    rep["sigma"] = sigma_tables(runs, arms, expected, boot)
    rep["sigma_stored"] = stored_sigma(runs, arms, expected, boot)
    rep["real_sigma"] = real_sigmas()
    return rep


def _f(t, d: int = 1) -> str:
    return "n/a" if not t else LA.fmt(t, d)


def _cell(c: dict) -> str:
    return "n/a" if not c.get("n") else _f(c["ape"]) + " / " + _f(c["signed"])


def render_g4(g4: dict) -> list:
    L = ["## Gate G4 (graded like G2: A1.7, A3.1)", "",
         "Per arm and base condition: (a) on the scenes where the untwinned run chose carve the twin's `total_ml` equals it per item (same item set and path; 1e-6 mL, then 0.1 % of the item's volume); (b) every twin item has path "
         "carve; (c) sigma is unchanged (`run.carve.sigma_mm` of the twin against the untwinned run; 1e-6 mm, then 0.1 %).", "",
         "| arm | condition | status | (a) totals: status, items, max abs diff mL | (b) twin items not carve | (c) sigma: status, max abs diff mm | carve / plane scenes (untwinned) | scenes missing |", "|---|---|---|---|---|---|---|---|"]
    for a, per in g4["per_arm"].items():
        for b, c in per.items():
            t = c["totals"]
            md = t.get("max_abs_diff_ml")
            sd = c.get("sigma_max_abs_diff_mm")
            L.append("| %s | %s -> %sc | **%s** | %s, %s, %s | %d | %s, %s | %d / %d | %d |" % (a, b, b, c["status"], t.get("status"), t.get("n_items"), "n/a" if md is None else "%.2e" % md, len(c["twin_items_not_carve"]), c["sigma_status"],
                                                                                           "n/a" if sd is None else "%.2e" % sd, len(c["scenes_carve"]), len(c["scenes_plane"]), len(c["scenes_missing"])))
    line = "G4: **%s**" % g4["status"]
    if g4["env_drift"]:
        line += "; ENV-DRIFT flag raised (printed next to every number below)"
    if g4["stop"]:
        line += "; **STOP: the twin tables are withheld, no number is read**"
    return L + ["", line + ".", ""]


def render_twins_md(rep: dict, show: bool | None = None) -> str:
    show = rep["readable"] if show is None else show
    L = ["# posereal: forced-carve twins of the pose conditions (amendment A2 item 4)", "",
         "C0c, Gc, RFc = C0, G, RF with the estimator fixed to carve (`--kw '{\"volume\": \"carve\"}'`, never `volume=plane`), refinement ON, rung B, plates, GT masks, oracle names, learned correction off; the same scans and "
         "variants as the untwinned runs.  Descriptive only: no label, no threshold, no flag; the reading rule of section 5 reads the shipped conditions only.  A twin changes only the items whose untwinned path is plane "
         "(the gate decides once per scan).  Fixing carve is not a repair (on the T0 plates it is worse than the shipped gate), and a forced carve on a scan the gate refuses is an output no user gets.  Statistics: strict "
         "per-item APE, median over matched items, scene-clustered percentile bootstrap (%d resamples, seed 0), paired on the same items; the groups defined by the gate's outcome are selected and small." % rep["boot"], ""]
    L += render_g4(rep["g4"])
    if not show:
        return "\n".join(L) + "\n"
    fl = " [ENV-DRIFT]" if rep["g4"]["env_drift"] else ""
    L += ["## 1. Twin against untwinned: median strict APE % / signed bias % (twin; untwinned on the same items), paired difference twin - untwinned" + fl, "",
          "| arm | condition | items / scenes (matched) | items twin / untwinned | twin: APE [CI] / signed [CI] | untwinned: APE [CI] / signed [CI] | Delta APE [CI] | Delta signed [CI] | items improved / worse | share of items on the plane path (untwinned) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a, per in rep["twins"].items():
        for b, x in per.items():
            c = x["compare"]
            if c.get("n"):
                L.append("| %s | %sc vs %s | %d / %d | %d / %d | %s / %s | %s / %s | **%s** | %s | %.2f / %.2f | %.2f (%d items, %d scenes) |" % (a, b, b, c["n"], c["n_scenes"], x["n_twin"], x["n_untwinned"], _f(c["ape"]), _f(c["signed"]), _f(c["ape_ref"]),
                                                                                                                                  _f(c["signed_ref"]), _f(c["delta"]), _f(c["delta_signed"]), c["share_improved"], c["share_worse"], x["share_plane_items"], x["n_plane_items"], x["n_plane_scenes"]))
    odd = [(a, b, x) for a, per in rep["twins"].items() for b, x in per.items() if x.get("twin_only") or x.get("untwinned_only")]
    if odd:
        L += ["", "Items only one of the two runs has (counted, never paired, not in the tables): " + "; ".join("%s %sc vs %s: only in the twin %s, only in the untwinned run %s" % (a, b, b, x["twin_only"] or "none", x["untwinned_only"] or "none") for a, b, x in odd) + "."]
    L += ["", "## 2. On the items whose untwinned path is plane (the only items a twin changes): per-item change of volume and of APE (median [scene-clustered CI]; twin - untwinned)" + fl, "",
          "| arm | condition | items / scenes | change of volume mL | change of volume % of V_gt | change of APE (points) | items with a higher APE |", "|---|---|---|---|---|---|---|"]
    for a, per in rep["twins"].items():
        for b, x in per.items():
            p = x.get("plane")
            if p:
                L.append("| %s | %sc vs %s | %d / %d | %s | %s | %s | %.2f |" % (a, b, b, p["n"], p["n_scenes"], _f(p["dV_ml"], 2), _f(p["dV_pct_of_gt"]), _f(p["dAPE"]), p["share_worse"]))
    L += ["", "## 3. Contrasts between arms within each condition, untwinned next to forced carve (paired on the items both arms share; a twin on the items of its untwinned run; Delta median APE [CI], points)" + fl, "",
          "| condition | T2 - T0 | T6 - T2 | T6s - T6 |", "|---|---|---|---|"]
    for cond, row in rep["contrasts"].items():
        L.append("| %s | %s |" % (cond, " | ".join(("n/a" if k not in row else "**%s** (n %d)" % (_f(row[k]["delta"]), row[k]["n"])) for k in ("T2-T0", "T6-T2", "T6s-T6"))))
    L += ["", "Reading, in words and not as a rule (A2 item 6): if the T6 - T2 contrast of C0c keeps the sign and size of the shipped +8.4, the switch is not what carries the loss; if it shrinks toward 0, the gate is.  "
          "With ground-truth poses no scan flipped at rung P, so G and RF should differ little from Gc and RFc and the twins matter mostly at C0 (expected, not a result)."]
    return "\n".join(L) + "\n"


def render_sigma_md(rep: dict) -> str:
    L = ["# posereal: the gate's noise estimate by frame subset (amendment A2 item 5)", "",
         "sigma = 1.4826 x the median |observed - predicted table depth| over the table pixels of every view the gate saw (`foodscan.volume.depth_noise_sigma`, after the in-run pose refinement, ALL frames pooled); the gate "
         "refuses carving above 12 mm.  The hook of `eval.par_posereal_run --sigma-hook` (tier 1b: the forced-carve runs) records per-view histograms (200 bins of 0.1 mm over 0-20 mm), the views' TRUE camera elevations "
         "(spec GT), the plane tilt and the gravity-fallback flag; sigma of a subset is read off the pooled histogram (linear inside the bin) and sigma(all frames) is checked against the stored `run.carve.sigma_mm` "
         "(tolerance 0.05 mm).  Steep: T0 all frames; T2 frames 0-23 (the stock ring); T6 and T6s frames whose true elevation is 35 degrees or more; low: the others (T2: the 8 appended frames).  The 35-degree split is "
         "reported for every arm.  Medians over the scenes with scene-clustered 95%% intervals (%d resamples, seed 0).  Descriptive; a check of the matched model, not a tuning target." % rep["boot"], "",
         "Gate G4: **%s**%s" % (rep["g4"]["status"], " (the twin tables are withheld; the numbers below are the hook's own)" if rep["g4"]["stop"] else ""), ""]
    S = rep["sigma"]
    if S:
        L += ["## 1. Sigma by frame subset, forced-carve runs with the hook (mm)" + (" [ENV-DRIFT]" if rep["g4"]["env_drift"] else ""), "",
              "| arm | condition | scenes | sigma(all) | sigma(steep) | sigma(low) | scenes above 12 mm: all frames | steep frames only | paired sigma(all) - sigma(steep) | sigma(elev >= 35) | sigma(elev < 35) | check vs run.carve.sigma_mm: max abs diff mm (0.05) | gravity fallback scenes |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for a, per in S.items():
            for twin, x in per.items():
                ck = x["check"]
                chk = "n/a" if not x["n_scenes"] else "%s %s" % ("n/a" if ck["max_abs_diff_mm"] is None else "%.4f" % ck["max_abs_diff_mm"], "OK" if ck["ok"] else "**MISMATCH (%d scenes)**" % ck["n_inconsistent"])
                L.append("| %s | %s | %d | %s | %s | %s | %d of %d | %d of %d | %s (steep lower in %d of %d) | %s | %s | %s | %d |" % (
                    a, twin, x["n_scenes"], _f(x["all"]["median_ci"], 2), _f(x["steep"]["median_ci"], 2), _f(x["low"]["median_ci"], 2), x["above_all"]["n_above"], x["above_all"]["n_defined"], x["above_steep"]["n_above"],
                    x["above_steep"]["n_defined"], _f(x["paired_all_minus_steep"]["median_ci"], 2), x["paired_all_minus_steep"]["n_scenes_steep_lower"], x["paired_all_minus_steep"]["n"], _f(x["hi35"]["median_ci"], 2),
                    _f(x["lo35"]["median_ci"], 2), chk, x["gravity_fallback_scenes"]))
        L += ["", "Scenes without a defined subset (fewer than 2001 table pixels, or no elevation recorded) are left out of that column's median; the counts of scenes above 12 mm are over the scenes where the sigma is defined.", ""]
    st = rep["sigma_stored"]
    if st:
        real = rep["real_sigma"]
        L += ["## 2. The gate's own sigma (`run.carve.sigma_mm`, all frames) per arm and condition, next to the real scans", "",
              "Real scans (two iPad scans of one meal, 292 and 207 views, the gate on): " + ", ".join("%s %.2f mm" % (k, v) for k, v in real["values_mm"].items()) + " (source: " + real["source"] + ").  "
              "Sigma under RF is a check of the matched model, not a tuning target.", "",
              "| arm | condition | scenes | sigma median [CI] mm | scenes above 12 mm | gate on (carve) |", "|---|---|---|---|---|---|"]
        for a, per in st.items():
            for cond, x in per.items():
                L.append("| %s | %s | %d | %s | %d of %d | %d |" % (a, cond, x["n_scenes"], _f(x["median_ci"], 2), x["n_above"], x["n_defined"], x["gate_on"]))
        L += [""]
    L += ["Reading (A2 item 6, in words and not as a rule): if sigma(steep) is below 12 mm where sigma(all) is above it, low frames trip the gate under pose error; if both are above, the pose error does."]
    return "\n".join(L) + "\n"
