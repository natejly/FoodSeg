"""Aggregation, graded gates and reading rule of the posereal study (docs/POSE_REALISTIC.md sections 4 and 5; amendment A1).  numpy / scipy only, runs locally on copied JSONs.

    python -m eval.par_posereal_agg agg   --runs ROOT --arms T0,T2,T6s,T6 [--published CSV] [--scenes FILE|ids] [--g1 G1.json] [--out results/par_posereal] [--boot 2000]
    python -m eval.par_posereal_agg gates --runs ROOT --arms ... --scenes FILE|ids [--published CSV] [--strict] [--out FILE]        (exit 0 PASS / PASS_ENV_DRIFT / NA, 3 STOP)
    python -m eval.par_posereal_agg g4    --runs ROOT --arms ... --scenes FILE|ids [--strict] [--out FILE]                         (gate G4 of the forced-carve twins, A2 item 4; exit 3 on STOP)
    python -m eval.par_posereal_agg lowring-table [--published CSV]                                                                 (the table of docs/LOW_RING.md lines 146-156 from items.csv)
    python -m eval.par_posereal_agg cons  --cons-root DIR [--real results/posefix/step2/agg_n24.json] [--out FILE.md]               (match check, section 2.5)

ROOT/<arm>__<cond>/B/<arm>__<cond>/<scene>.json are `eval.par_posereal_run` (= `eval.lowring_run` = `eval.surfbias_run`) outputs, `<scene>.pose.json` its sidecar.  Statistics are those of
`eval.lowring_agg` (imported: `paired_delta`, `boot_stat`, `ape`, `signed`): strict per-item APE = 100 |V_final - V_gt| / V_gt, median over matched items, scene-clustered percentile bootstrap (2000
resamples, seed 0, scenes resampled jointly across the compared conditions), so that the re-run C0 reproduces the published intervals.

Tier 1b (amendment A2, descriptive, never a label): when forced-carve twin runs (C0c, Gc, RFc) are present `agg` also writes twins.{md,json} and sigma.{md,json} (eval.par_posereal_1b: gate G4, the twin
tables, the contrasts, the gate's sigma by frame subset); the gates of the labels (G2, G3) and the labels themselves do not see them.

Reading rule (section 5, thresholds fixed before any number existed).  Per arm, on matched items: a(c) = median APE of condition c, Delta_c = a(c) - a(C0) with interval [lo_c, hi_c], D_c = -Delta_c.
Gap_A = D_G; RESOLVABLE iff Gap_A >= 5.0 points and hi_G < 0.  Claim A (T0, T2): MOST D_RF >= 0.50 a(C0) and hi_RF < 0; PARTIAL 0.25 a(C0) <= D_RF < 0.50 a(C0) and hi_RF < 0; LITTLE D_RF < 0.25 a(C0)
and lo_RF > -0.50 a(C0) (remark WORSE when lo_RF > 0); INCONCLUSIVE otherwise.  Claim B (T6s, T6): the same against Gap_A, NOT RESOLVABLE when the arm is not resolvable.  Flags: ABSORBED,
REFUSAL-DOMINATED (tier 1), NON-MONOTONE (tier 2), FRAGILE (tiers 2 and 3), ENV-DRIFT (graded gates).  Tiers 2 and 3 never change a label.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from eval import lowring_agg as LA
from eval import posefix_poseerr as PE
from eval.par_posereal import ARMS, CONDS, resolve, run_tag

REPO = Path(__file__).resolve().parents[2]
PUBLISHED = REPO / "results" / "lowring" / "dev" / "items.csv"
REAL_JSON = REPO / "results" / "posefix" / "step2" / "agg_n24.json"
DEFAULT_OUT = REPO / "results" / "par_posereal"

BOOT = 2000
CLAIM = {"T0": "A", "T2": "A", "T6s": "B", "T6": "B"}
# section 5 (docs/POSE_REALISTIC.md): thresholds
GAP_MIN_PTS, MOST, PARTIAL = 5.0, 0.50, 0.25
PERSISTS, GONE = 0.75, 0.25
ABSORBED_REL, REFUSAL_SHARE, NONMONO_PTS, TARGET_PCT, MAX_MISSING_SCENES = 0.20, 0.25, 1.0, 10.0, 2
# section 4 / amendment A1.7 and A3.1: graded gates
GATE_ABS_ML, GATE_REL = 1e-6, 1e-3
GATE_REL_BASIS = "volume"      # A3.1: the 0.1 % is taken of the item's volume V_final (= gt_ml + the published total_ml: total_ml is a signed error and can be close to zero), never tighter than 1e-6 mL.
#                                The first implementation (A1.7 read literally) took 0.1 % of |total_ml|: still available as the alternative basis "total_ml"
KAPPA_SEQ = ("G", "K25", "K50", "C0")                    # kappa 0, 0.25, 0.5, 1
LABELS_PRIMARY = ("MOST", "PARTIAL", "LITTLE", "INCONCLUSIVE", "NOT RESOLVABLE")
SIM_V2_6SCENE = {   # docs/SIM_V2.md:61-68 (6 scenes s930000-5, 24 views, condition D): real, v1, v1 + rot x 0.5 (lidar_rot05)
    "icp_r_deg": (0.224, 0.498, 0.337), "icp_t_mm": (3.41, 2.34, 2.03), "normal_rms_deg": (0.784, 1.36, 0.682), "t_vert_mm": (0.546, 0.86, 0.79), "resid_after_mm": (0.468, 0.67, 0.63),
    "gap_t_mm": (4.91, 4.42, 3.73), "gap_r_deg": (0.85, 0.78, 0.51)}


def tag(arm: str, cond: str) -> str:
    """Result tag of (arm, cond): T0's R2 / RT / R2off are R1 / RF / R1off (N = 24, section 2.3)."""
    return run_tag(arm, resolve(arm, cond))


# ------------------------------------------------------------------------------------------------------------- loading
def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except ValueError:
        return v


def load_published(path=PUBLISHED) -> dict:
    """R[arm][rung][(scene, id)] of the published lowring rows (results/lowring/dev/items.csv, written by eval.lowring_agg --dish plate)."""
    R: dict = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            row = {k: (v if k in ("arm", "rung", "scene", "name", "kind", "path") else _num(v)) for k, v in r.items()}
            row["id"] = int(row["id"])
            R.setdefault(r["arm"], {}).setdefault(r["rung"], {})[(r["scene"], row["id"])] = row
    return R


def load_runs(root, tags, rungs=("B",)) -> dict:
    """The runs of `tags` under root: R[tag][rung][(scene, id)] = item row (+ scene, rung); errors[(tag, rung)] = {scene: message}; meta[(tag, rung, scene)] = the sidecar; seconds[(tag, rung, scene)];
    carve[(tag, rung, scene)] = the run's `run.carve` block (mode, used, why, sigma_mm, margin_mm: what the gate saw)."""
    out: dict = {"R": {}, "errors": {}, "meta": {}, "seconds": {}, "carve": {}}
    root = Path(root)
    for t in tags:
        for g in rungs:
            d = root / t / g
            for f in (sorted(d.glob("*/*.json")) if d.is_dir() else []):
                if f.name.endswith((".caps.json", ".pose.json")):
                    continue
                try:
                    z = json.loads(f.read_text())
                except Exception as e:                                                      # noqa: BLE001
                    out["errors"].setdefault((t, g), {})[f.stem] = f"unreadable: {e!r}"
                    continue
                scene = z.get("scene", f.stem)
                if "error" in z:
                    out["errors"].setdefault((t, g), {})[scene] = str(z["error"])[:200]
                    continue
                dst = out["R"].setdefault(t, {}).setdefault(g, {})
                for r in z.get("items", []):
                    dst[(scene, int(r["id"]))] = {**r, "scene": scene, "rung": g}
                out["seconds"][(t, g, scene)] = (z.get("run") or {}).get("seconds")
                out["carve"][(t, g, scene)] = (z.get("run") or {}).get("carve")
                side = f.with_name(f.stem + ".pose.json")
                if side.exists():
                    try:
                        out["meta"][(t, g, scene)] = json.loads(side.read_text())
                    except Exception:                                                       # noqa: BLE001
                        pass
    return out


def scenes_of(R: dict, t: str, rung: str = "B") -> set:
    return {k[0] for k in R.get(t, {}).get(rung, {})}


def expected_scenes(R_pub: dict, arms, rung: str = "B") -> list:
    return sorted(set().union(*[{k[0] for k in R_pub.get(a, {}).get(rung, {})} for a in arms]))


# ------------------------------------------------------------------------------------------------------------- paired comparison
def compare(R: dict, c: str, ref: str, expected, boot: int = BOOT, rung: str = "B") -> dict:
    """Condition (tag) c against ref on the items matched in both, scenes complete in both (a scene missing in either is dropped and counted).  Delta = a(c) - a(ref); D = -Delta (positive: c lowers
    the error), D interval = [-hi, -lo].  Reuses eval.lowring_agg.paired_delta (the bootstrap of the published tables)."""
    exp = set(expected)
    sc = scenes_of(R, c, rung) & scenes_of(R, ref, rung) & exp
    out: dict = {"c": c, "ref": ref, "dropped_scenes": sorted(exp - sc), "n": 0, "n_scenes": 0}
    ks = LA.matched(R, c, rung, ref, sc) if sc else []
    if not ks:
        return out
    pa = LA.paired_delta(R, c, rung, ref, sc, LA.ape, keys=ks, n=boot)
    ps = LA.paired_delta(R, c, rung, ref, sc, LA.signed, keys=ks, n=boot)
    a = np.array([LA.ape(R[c][rung][k]) for k in ks])
    b = np.array([LA.ape(R[ref][rung][k]) for k in ks])
    d = pa["delta"]
    out.update(n=pa["n"], n_scenes=pa["n_scenes"], ape=pa["arm"], ape_ref=pa["base"], delta=d, D=(-d[0] + 0.0, -d[2] + 0.0, -d[1] + 0.0), item_median_delta=pa["item_median_delta"],
               share_improved=pa["share_improved"], share_worse=pa["share_worse"], signed=ps["arm"], signed_ref=ps["base"], delta_signed=ps["delta"], mean_ape=float(a.mean()), mean_ape_ref=float(b.mean()),
               path_changed=float(np.mean([R[c][rung][k].get("path", "carve") != R[ref][rung][k].get("path", "carve") for k in ks])),
               below_target=bool(pa["arm"][0] < TARGET_PCT and pa["arm"][2] < TARGET_PCT))
    return out


def floor_ratio(R: dict, arm: str, expected, boot: int = BOOT, rung: str = "B") -> tuple:
    """FLOOR = D_G / a(C0) = 1 - a(G) / a(C0), scene-clustered bootstrap (point, lo, hi): the most any pose model can remove inside the shipped path."""
    c, ref = tag(arm, "G"), tag(arm, "C0")
    sc = scenes_of(R, c, rung) & scenes_of(R, ref, rung) & set(expected)
    ks = LA.matched(R, c, rung, ref, sc)
    if not ks:
        return (float("nan"),) * 3
    a = np.array([LA.ape(R[c][rung][k]) for k in ks])
    b = np.array([LA.ape(R[ref][rung][k]) for k in ks])

    def st(s):
        m = float(np.median(s[1]))
        return float("nan") if m == 0 else float(1 - np.median(s[0]) / m)
    return LA.boot_stat(LA.by_scene(ks, a, b), st, boot)


# ------------------------------------------------------------------------------------------------------------- the reading rule (pure functions of numbers)
def is_resolvable(gap: float, hi_g: float) -> bool:
    return bool(np.isfinite(gap) and np.isfinite(hi_g) and gap >= GAP_MIN_PTS and hi_g < 0)


def label_claim_a(a0: float, D: float, lo: float, hi: float) -> tuple[str, list]:
    """Claim A, reference a(C0).  D = D_RF, [lo, hi] = interval of Delta_RF."""
    if not all(np.isfinite([a0, D, lo, hi])):
        return "INCONCLUSIVE", []
    if hi < 0 and D >= MOST * a0:
        return "MOST", []
    if hi < 0 and PARTIAL * a0 <= D < MOST * a0:
        return "PARTIAL", []
    if D < PARTIAL * a0 and lo > -MOST * a0:
        return "LITTLE", (["WORSE"] if lo > 0 else [])
    return "INCONCLUSIVE", []


def label_claim_b(gap: float, D: float, lo: float, hi: float, resolvable: bool) -> tuple[str, list]:
    """Claim B, reference Gap_A = D_G; NOT RESOLVABLE when the arm is not."""
    if not resolvable:
        return "NOT RESOLVABLE", []
    if not all(np.isfinite([gap, D, lo, hi])):
        return "INCONCLUSIVE", []
    if hi < 0 and D >= MOST * gap:
        return "MOST", []
    if hi < 0 and PARTIAL * gap <= D < MOST * gap:
        return "PARTIAL", []
    if D < PARTIAL * gap and lo > -MOST * gap:
        return "LITTLE", (["RF raises the error (interval above 0)"] if lo > 0 else [])        # the remark WORSE belongs to claim A in section 5; the same fact is stated plainly here
    return "INCONCLUSIVE", []


def loss_status(l: float, lo: float, hi: float, l0: float) -> str:
    """Descriptive status of the T6-against-T2 loss L_c under a condition against L_C0: GONE (L <= 0.25 L_C0 and the interval contains 0), PERSISTS (L >= 0.75 L_C0), else PARTLY.  When L_C0 <= 0
    the rule has no denominator: reported as NO LOSS AT C0 (not in the pre-declaration, which published +8.4)."""
    if not (np.isfinite(l) and np.isfinite(l0)):
        return "n/a"
    if l0 <= 0:
        return "NO LOSS AT C0"
    if l <= GONE * l0 and lo <= 0 <= hi:
        return "GONE"
    if l >= PERSISTS * l0:
        return "PERSISTS"
    return "PARTLY"


def flag_absorbed(rf_t: float, c0_t: float, rf_r: float, c0_r: float) -> bool:
    """Medians over the arm's scenes of the rigid translation / rotation error of the poses the fusion used differ between RF and C0 by less than 20 % of C0's value in BOTH."""
    return bool(abs(rf_t - c0_t) < ABSORBED_REL * c0_t and abs(rf_r - c0_r) < ABSORBED_REL * c0_r)


def flag_non_monotone(medians: dict) -> bool:
    """Median APE along G, K25, K50, C0 (kappa 0 .. 1) DECREASES by more than 1.0 point between adjacent kappa values."""
    seq = [medians[t] for t in KAPPA_SEQ if t in medians]
    return bool(any(b - a < -NONMONO_PTS for a, b in zip(seq, seq[1:])))


# ------------------------------------------------------------------------------------------------------------- gates (section 4, graded by amendment A1.7)
def _gate_ref(row: dict, basis: str) -> float:
    """The size the relative band of a graded gate is a fraction of, from a PUBLISHED row: its volume V_final = gt_ml + total_ml (basis 'volume', A3.1) or |total_ml| (basis 'total_ml', the first reading)."""
    if basis == "volume":
        return abs(float(row["gt_ml"]) + float(row["total_ml"]))
    if basis == "total_ml":
        return abs(float(row["total_ml"]))
    raise ValueError(f"unknown gate basis {basis!r} (volume | total_ml)")


def grade(pub: dict, new: dict, scenes, basis: str | None = None) -> dict:
    """Gate G2 / G3 (and G4 / G5) grading of the re-run rows `new` against the reference rows `pub` ({(scene, id): row}) on `scenes`.  PASS: same item set, same carve / plane path, every `total_ml` within 1e-6 mL.
    PASS_ENV_DRIFT: same item set and path, every `total_ml` within 0.1 % of the item's volume V_final of the reference row (GATE_REL_BASIS, A3.1; never tighter than 1e-6 mL).  STOP otherwise.  NA: nothing to compare."""
    basis = basis or GATE_REL_BASIS
    scenes = set(scenes)
    P = {k: r for k, r in pub.items() if k[0] in scenes}
    N = {k: r for k, r in new.items() if k[0] in scenes}
    common = sorted(set(P) & set(N))
    rec = {"n_scenes": len({k[0] for k in common}), "n_items": len(common), "item_set_equal": set(P) == set(N), "missing_in_new": sorted(set(P) - set(N))[:10], "extra_in_new": sorted(set(N) - set(P))[:10],
           "rel_basis": basis}
    if not common:
        return {**rec, "status": "NA", "path_equal": None, "max_abs_diff_ml": None, "max_rel_diff": None}
    diff = {k: abs(float(N[k]["total_ml"]) - float(P[k]["total_ml"])) for k in common}
    path_equal = all(P[k].get("path", "carve") == N[k].get("path", "carve") for k in common)
    rel = {k: diff[k] / max(_gate_ref(P[k], basis), 1e-12) for k in common}
    strict = all(d <= GATE_ABS_ML for d in diff.values())
    graded = all(diff[k] <= max(GATE_ABS_ML, GATE_REL * _gate_ref(P[k], basis)) for k in common)
    worst = max(common, key=lambda k: diff[k])
    status = "PASS" if (rec["item_set_equal"] and path_equal and strict) else "PASS_ENV_DRIFT" if (rec["item_set_equal"] and path_equal and graded) else "STOP"
    return {**rec, "status": status, "path_equal": path_equal, "max_abs_diff_ml": diff[worst], "max_rel_diff": max(rel.values()), "worst_item": list(worst),
            "path_changed": [list(k) for k in common if P[k].get("path", "carve") != N[k].get("path", "carve")][:10]}


def _worst(statuses) -> str:
    for s in ("STOP", "PASS_ENV_DRIFT", "PASS"):
        if s in statuses:
            return s
    return "NA"


def refine_mode(meta: dict, t: str, scene: str, rung: str = "B"):
    m = meta.get((t, rung, scene))
    return None if m is None else m.get("refine_mode")


def run_gates(runs: dict, R_pub: dict, arms, scenes, strict: bool = False) -> dict:
    """G2: the re-run C0 against the published rung-B rows of its arm, every scene.  G3: G against the published rung-P rows on every scene where the refinement mode on G is not 'refine'.  `strict`:
    a requested scene without a valid result is a STOP (smoke / task gates); otherwise only the scenes present are graded (missing scenes are counted by the reading rule)."""
    R, meta, errors = runs["R"], runs["meta"], runs["errors"]
    scenes = sorted(set(scenes))
    per = {"G2": {}, "G3": {}}
    for arm in arms:
        t0, tg = tag(arm, "C0"), tag(arm, "G")
        have0, haveg = scenes_of(R, t0) & set(scenes), scenes_of(R, tg) & set(scenes)
        r2 = grade(R_pub.get(arm, {}).get("B", {}), R.get(t0, {}).get("B", {}), have0)
        r2["scenes_missing"] = sorted(set(scenes) - have0)
        if strict and r2["scenes_missing"]:
            r2["status"] = "STOP"
            r2["why"] = "requested scenes without a valid run: " + ",".join(r2["scenes_missing"])
        per["G2"][arm] = r2
        modes = {s: refine_mode(meta, tg, s) for s in haveg}
        graded = sorted(s for s, m in modes.items() if m is not None and m != "refine")
        r3 = grade(R_pub.get(arm, {}).get("P", {}), R.get(tg, {}).get("B", {}), graded)
        r3.update(scenes_missing=sorted(set(scenes) - haveg), scenes_refined=sorted(s for s, m in modes.items() if m == "refine"), scenes_unclassified=sorted(s for s, m in modes.items() if m is None),
                  scenes_graded=graded)
        if strict and r3["scenes_missing"]:
            r3["status"] = "STOP"
            r3["why"] = "requested scenes without a valid run: " + ",".join(r3["scenes_missing"])
        elif strict and r3["scenes_unclassified"]:
            r3["status"] = "STOP"
            r3["why"] = "scenes whose G run has no sidecar (refinement mode unknown, the hook did not record): " + ",".join(r3["scenes_unclassified"])
        per["G3"][arm] = r3
    out = {g: {"status": _worst([v["status"] for v in per[g].values()]), "per_arm": per[g]} for g in per}
    out["env_drift"] = any(out[g]["status"] == "PASS_ENV_DRIFT" for g in per)
    out["stop"] = any(out[g]["status"] == "STOP" for g in per)
    # information, not a gate: the published rung P re-run on the original scans (smoke wave) shows what the environment does to a rung whose numbers do not depend on the refinement
    out["P_rerun"] = {arm: grade(R_pub.get(arm, {}).get("P", {}), R[tag(arm, "C0")]["P"], scenes_of(R, tag(arm, "C0"), "P") & set(scenes))
                      for arm in arms if scenes_of(R, tag(arm, "C0"), "P") & set(scenes)}
    out["errors"] = {f"{t}/{g}": v for (t, g), v in errors.items()}
    return out


# ------------------------------------------------------------------------------------------------------------- pose / refinement metadata
def scene_values(meta: dict, t: str, scenes, getter) -> list:
    vals = []
    for s in sorted(scenes):
        m = meta.get((t, "B", s))
        try:
            v = getter(m) if m is not None else None
        except (KeyError, TypeError):
            v = None
        if v is not None and np.isfinite(v):
            vals.append(float(v))
    return vals


def refusal(meta: dict, t: str, scenes) -> dict:
    """Share of the scenes of a condition (refinement ON) in which the refinement did not accept (refused / none / not called): those scenes used the injected poses as given.  Scenes without a
    sidecar are left out of the share and counted (`n_unrecorded`)."""
    modes = [refine_mode(meta, t, s) for s in sorted(scenes)]
    rec = [m for m in modes if m is not None]
    out = {"n": len(rec), "n_unrecorded": len(modes) - len(rec), "share": None}
    if rec:
        out.update(share=float(np.mean([m != "refine" for m in rec])), refused=int(sum(m != "refine" for m in rec)))
    return out


def pose_summary(meta: dict, t: str, scenes) -> dict:
    """Medians over scenes of the given / used pose errors against the spec GT (raw and rigid-aligned, mm / deg), the refinement mode counts, the plane tilt and the gravity fallback rate."""
    out: dict = {}
    for which in ("given", "used"):
        for k in ("raw_t_med", "raw_r_med", "rigid_t_med", "rigid_r_med"):
            v = scene_values(meta, t, scenes, lambda m, w=which, kk=k: m[w][kk])
            out[f"{which}_{k}"] = float(np.median(v)) if v else None
            out[f"{which}_{k}_ci"] = list(PE.boot_median(np.array(v), 2000)[1:3]) if v else None          # scene bootstrap, eval.posefix_poseerr.boot_median
    modes: dict = {}
    for s in scenes:
        m = refine_mode(meta, t, s)
        if m is not None:
            modes[m] = modes.get(m, 0) + 1
    out["modes"] = modes
    tilt = scene_values(meta, t, scenes, lambda m: m["plane"]["tilt_deg"])
    out["plane_tilt_deg_med"] = float(np.median(tilt)) if tilt else None
    fb = [meta[(t, "B", s)]["plane"].get("gravity_fallback") for s in scenes if (t, "B", s) in meta and meta[(t, "B", s)].get("plane")]
    out["gravity_fallback_rate"] = float(np.mean([bool(x) for x in fb])) if fb else None
    return out


# ------------------------------------------------------------------------------------------------------------- one arm
def build_pool(R: dict, arm: str, rung: str = "B") -> bool:
    """R[<arm>__RFpool]: the per-item mean of the APE over the replicates k = 0, 1, 2 (RF, RFk1, RFk2), stored as a row whose `total_ml` carries that mean APE (only `ape` is meaningful)."""
    ts = [tag(arm, c) for c in ("RF", "RFk1", "RFk2")]
    if not all(t in R and rung in R[t] for t in ts):
        return False
    ks = sorted(set.intersection(*[set(R[t][rung]) for t in ts]))
    if not ks:
        return False
    pool = {}
    for k in ks:
        row = dict(R[ts[0]][rung][k])
        row["total_ml"] = float(np.mean([LA.ape(R[t][rung][k]) for t in ts])) * float(row["gt_ml"]) / 100.0
        pool[k] = row
    R.setdefault(tag(arm, "RFpool"), {})[rung] = pool
    return True


TWINS = (("C0off", "C0"), ("RFoff", "RF"), ("R1off", "R1"), ("R2off", "R2"))     # refinement OFF against ON on the same poses (section 4: refinement twins)


def per_scene_table(R: dict, arm: str, expected, conds=("C0", "G", "RF"), rung: str = "B") -> list:
    """Heterogeneity at N = 21 scenes: per scene, the median item APE of C0, G and RF on the items matched in all three, and the paired differences RF - C0 and G - C0."""
    tags = [tag(arm, c) for c in conds]
    if not all(t in R and rung in R[t] for t in tags):
        return []
    rows = []
    for s in sorted(expected):
        ks = sorted(k for k in R[tags[0]][rung] if k[0] == s and all(k in R[t][rung] for t in tags))
        if ks:
            med = [float(np.median([LA.ape(R[t][rung][k]) for k in ks])) for t in tags]
            rows.append({"scene": s, "n": len(ks), **dict(zip(conds, med)), "RF_minus_C0": med[2] - med[0], "G_minus_C0": med[1] - med[0]})
    return rows


def per_scene_delta(R: dict, arm: str, expected, rung: str = "B") -> dict:
    """{condition: {scene: median item APE of the condition - that of C0}} on the items matched with C0 in that scene, every condition present (per-scene paired differences)."""
    c0 = tag(arm, "C0")
    out: dict = {}
    for c in CONDS:
        t = tag(arm, c)
        if c == "C0" or t not in R or c0 not in R or rung not in R[t]:
            continue
        d = {}
        for s in sorted(expected):
            ks = [k for k in R[c0][rung] if k[0] == s and k in R[t][rung]]
            if ks:
                d[s] = float(np.median([LA.ape(R[t][rung][k]) for k in ks]) - np.median([LA.ape(R[c0][rung][k]) for k in ks]))
        if d:
            out[c] = d
    return out


def read_arm(R: dict, meta: dict, arm: str, expected, gates: dict | None = None, boot: int = BOOT, g1_ok: bool | None = None) -> dict:
    """Everything the reading rule says about one arm (section 5), from the runs in R (tags `<arm>__<cond>`) and the sidecars in meta."""
    expected = sorted(expected)
    rep: dict = {"arm": arm, "claim": CLAIM[arm], "flags": [], "remarks": [], "conditions": {}}
    present = {c: scenes_of(R, tag(arm, c)) & set(expected) for c in CONDS}
    rep["conditions_present"] = [c for c in CONDS if present[c]]
    complete = set(expected)
    for c in ("C0", "G", "RF"):                           # the tier 1 conditions the label needs
        complete &= present[c]
    rep["missing_scenes"] = sorted(set(expected) - complete)
    c0 = tag(arm, "C0")
    comps = {c: compare(R, tag(arm, c), c0, expected, boot) for c in CONDS if c != "C0" and present[c] and present["C0"]}
    comps["C0"] = compare(R, c0, c0, expected, boot) if present["C0"] else {"n": 0}
    rep["conditions"] = comps
    cg, crf = comps.get("G", {"n": 0}), comps.get("RF", {"n": 0})
    rep["floor"] = floor_ratio(R, arm, expected, boot) if present["G"] and present["C0"] else (float("nan"),) * 3
    gap = cg["D"][0] if cg.get("n") else float("nan")
    hi_g = cg["delta"][2] if cg.get("n") else float("nan")
    rep["gap"] = {"gap_pts": gap, "D_G": cg.get("D"), "hi_G": hi_g, "resolvable": is_resolvable(gap, hi_g)}
    # ---- label (tier 1 conditions only: C0, G, RF)
    why = None
    if gates is not None and gates.get("stop"):
        why = "plumbing gate STOP: no label issued"
    elif g1_ok is False:
        why = "gate G1 failed: no label issued"
    elif not (cg.get("n") and crf.get("n")):
        why = "conditions missing"
    elif len(rep["missing_scenes"]) > MAX_MISSING_SCENES:
        why = f"conditions missing for {len(rep['missing_scenes'])} scenes (more than {MAX_MISSING_SCENES})"
    rep["gate_failed"] = bool(why and "gate" in why)
    if why is not None:                                     # section 5: INCONCLUSIVE also covers a failed plumbing gate (no label), missing conditions (> 2 scenes) and an interval containing both thresholds
        rep["label"], rep["label_reason"] = "INCONCLUSIVE", why
    else:
        D, lo, hi = crf["D"][0], crf["delta"][1], crf["delta"][2]
        if CLAIM[arm] == "A":
            rep["label"], rem = label_claim_a(crf["ape_ref"][0], D, lo, hi)
        else:
            rep["label"], rem = label_claim_b(gap, D, lo, hi, rep["gap"]["resolvable"])
        rep["remarks"] += rem
        if CLAIM[arm] == "A" and not rep["gap"]["resolvable"]:
            rep["remarks"].append("arm NOT RESOLVABLE (Gap_A < 5.0 points or hi_G >= 0): the pose effect is not separable from sensing noise at this N")
        rep["label_reason"] = None
    rep["claim_basis"] = {"a_C0": crf.get("ape_ref"), "D_RF": crf.get("D"), "delta_RF": crf.get("delta")}
    if cg.get("n") and crf.get("n") and cg["n"] != crf["n"]:
        rep["remarks"].append(f"G and RF are compared with C0 on different item sets (n = {cg['n']} and {crf['n']}: items matched pairwise)")
    # ---- flags
    flags = rep["flags"]
    if g1_ok is None:
        flags.append("G1 NOT VERIFIED (no g1.json given)")
    if gates is not None and gates.get("env_drift"):
        flags.append("ENV-DRIFT")
    sc_all = complete
    rt, rr = (scene_values(meta, tag(arm, "RF"), sc_all, lambda m: m["used"]["rigid_t_med"]), scene_values(meta, tag(arm, "RF"), sc_all, lambda m: m["used"]["rigid_r_med"]))
    ct, cr = (scene_values(meta, c0, sc_all, lambda m: m["used"]["rigid_t_med"]), scene_values(meta, c0, sc_all, lambda m: m["used"]["rigid_r_med"]))
    if rt and rr and ct and cr:
        rep["absorbed"] = {"rf_t": float(np.median(rt)), "c0_t": float(np.median(ct)), "rf_r": float(np.median(rr)), "c0_r": float(np.median(cr))}
        rep["absorbed"]["flag"] = flag_absorbed(rep["absorbed"]["rf_t"], rep["absorbed"]["c0_t"], rep["absorbed"]["rf_r"], rep["absorbed"]["c0_r"])
        if rep["absorbed"]["flag"]:
            flags.append("ABSORBED")
    rep["refusal"] = {c: refusal(meta, tag(arm, c), present[c]) for c in CONDS if present[c] and CONDS[c].refine and (c == "C0" or c in comps)}      # every refinement-ON condition, reported
    rf_ref = {c: rep["refusal"][c] for c in ("C0", "RF") if c in rep["refusal"]}                                                                         # the flag reads the conditions with injected poses the label uses
    hit = [f"{c} {v['share']:.0%}" for c, v in rf_ref.items() if v["share"] is not None and v["share"] >= REFUSAL_SHARE]
    if hit:
        flags.append("REFUSAL-DOMINATED (" + ", ".join(hit) + ")")
    seq_tags = [tag(arm, c) for c in KAPPA_SEQ]
    if all(present[c] for c in KAPPA_SEQ):
        sc = set.intersection(*[scenes_of(R, t) for t in seq_tags]) & set(expected)
        ks = set.intersection(*[{k for k in R[t]["B"] if k[0] in sc} for t in seq_tags])
        meds = {c: float(np.median([LA.ape(R[tag(arm, c)]["B"][k]) for k in sorted(ks)])) for c in KAPPA_SEQ} if ks else {}
        if meds:
            rep["non_monotone"] = {"medians": meds, "flag": flag_non_monotone(meds)}
            if rep["non_monotone"]["flag"]:
                flags.append("NON-MONOTONE (labels unreliable)")
    # fragile: the label under RFpool, RFlo, RFhi (tier 3) and, for claim B, under RT (G_time)
    alts = {}
    if why is None:
        if build_pool(R, arm):
            present["RFpool"] = scenes_of(R, tag(arm, "RFpool")) & set(expected)
            comps["RFpool"] = compare(R, tag(arm, "RFpool"), c0, expected, boot)
        for c in ("RFpool", "RFlo", "RFhi") + (("RT",) if CLAIM[arm] == "B" else ()):
            x = comps.get(c)
            if not x or not x.get("n"):
                continue
            if CLAIM[arm] == "A":
                alts[c] = label_claim_a(x["ape_ref"][0], x["D"][0], x["delta"][1], x["delta"][2])[0]
            else:
                alts[c] = label_claim_b(gap, x["D"][0], x["delta"][1], x["delta"][2], rep["gap"]["resolvable"])[0]
        rep["alt_labels"] = alts
        changed = sorted(c for c, l in alts.items() if l != rep["label"])
        if changed:
            flags.append("FRAGILE (" + ", ".join(f"{c}: {alts[c]}" for c in changed) + ")")
    rep["twins"] = {off: compare(R, tag(arm, off), tag(arm, on), expected, boot) for off, on in TWINS if present[off] and present[on]}
    rep["per_scene"] = per_scene_table(R, arm, expected)
    rep["per_scene_delta"] = per_scene_delta(R, arm, expected)
    rep["modes_by_scene"] = {c: {s: refine_mode(meta, tag(arm, c), s) for s in sorted(present[c])} for c in CONDS if present[c] and CONDS[c].refine}
    rep["poses"] = {c: pose_summary(meta, tag(arm, c), present[c]) for c in CONDS if present[c]}
    return rep


def read_all(R: dict, meta: dict, arms, expected, gates: dict | None = None, boot: int = BOOT, g1_ok: bool | None = None) -> dict:
    res: dict = {"arms": {a: read_arm(R, meta, a, expected, gates, boot, g1_ok) for a in arms}}
    loss: dict = {}
    if "T6" in arms and "T2" in arms:
        for c in ("C0", "G", "RF", "RT"):
            t6, t2 = tag("T6", c), tag("T2", c)
            if scenes_of(R, t6) and scenes_of(R, t2):
                loss[c] = compare(R, t6, t2, expected, boot)
        l0 = loss.get("C0", {})
        for c, x in loss.items():
            x["status"] = "reference" if c == "C0" else loss_status(x["delta"][0], x["delta"][1], x["delta"][2], l0["delta"][0]) if x.get("n") and l0.get("n") else "n/a"
        res["loss_T6_vs_T2"] = loss
        g = loss.get("G")
        res["loss_persists_under_G"] = bool(g and g.get("status") == "PERSISTS")
    res["gates"] = gates
    res["expected_scenes"] = sorted(expected)
    res["boot"] = boot
    return res


# ------------------------------------------------------------------------------------------------------------- the published table (docs/LOW_RING.md 146-156)
def lowring_table(R_pub: dict, boot: int = BOOT) -> list:
    """The arm x rung table of docs/LOW_RING.md section 1.1 recomputed from items.csv with the lowring statistics: n, APE arm (T0 on the same items), Delta [CI], signed arm (T0), Delta signed [CI]."""
    arms, rungs = ("T0", "T2", "T6s", "T6"), ("B", "P", "NP")
    scenes, _ = LA.complete_scenes(R_pub, arms, rungs)
    rows = []
    for a in arms[1:]:
        for g in rungs:
            x = LA.paired_delta(R_pub, a, g, "T0", scenes, LA.ape, n=boot)
            s = LA.paired_delta(R_pub, a, g, "T0", scenes, LA.signed, n=boot)
            rows.append({"arm": a, "rung": g, "n": x["n"], "ape": x["arm"], "ape_t0": x["base"], "delta": x["delta"], "signed": s["arm"], "signed_t0": s["base"], "delta_signed": s["delta"]})
    return rows


def lowring_table_md(rows: list) -> str:
    L = ["| arm | rung | n | APE arm (T0 on the same items) | Delta APE [CI] | signed bias arm (T0) | Delta signed [CI] |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['arm']} | {r['rung']} | {r['n']} | {r['ape'][0]:.1f} ({r['ape_t0'][0]:.1f}) | **{LA.fmt(r['delta'])}** | {r['signed'][0]:.1f} ({r['signed_t0'][0]:.1f}) | {LA.fmt(r['delta_signed'])} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------- match check (section 2.5)
CONS_COMBOS = (("T0", "C0"), ("T0", "R1"), ("T0", "RF"), ("T6", "C0"), ("T6", "RF"))
CONS_STATS = (("t_mm", "ICP translation correction (mm)", "frame"), ("r_deg", "ICP rotation correction (deg)", "frame"), ("t_vert_mm", "correction along table normal (mm)", "frame"),
              ("resid_after_mm", "residual after ICP (mm)", "frame"), ("plane.normal_rms_deg", "table-normal spread RMS (deg)", "scan"),
              ("summary.gap_first_last_t_mm", "first-vs-last gap, t (mm)", "scan"), ("summary.gap_first_last_r_deg", "first-vs-last gap, r (deg)", "scan"))


def cons_stats(recs: list) -> dict:
    """Medians of the consistency statistics over scans (frame-level: pooled frames; scan-level: scans), as eval.posefix_consist.cmd_agg."""
    from eval import posefix_consist as PC
    out: dict = {"n_scans": len(recs)}
    for key, _, kind in CONS_STATS:
        if kind == "frame":
            v = [f[key] for r in recs for f in r["frames"] if f.get(key) is not None]
        else:
            v = [x for x in (PC._get(r, key) for r in recs) if x is not None]
        out[key] = float(np.median(v)) if v else None
    return out


def cons_table(cons_root, real_json=REAL_JSON, nsub: int = 24) -> dict:
    from eval import posefix_consist as PC
    root = Path(cons_root)
    groups = {f"{a}__{c}": cons_stats(PC.load_group(root / f"{a}__{c}", "D", nsub)) for a, c in CONS_COMBOS if (root / f"{a}__{c}").is_dir()}
    real = json.loads(Path(real_json).read_text())["medians"]
    ref = {"real": {k: (real["real"][k]["median"] if real["real"].get(k) else None) for k, _, _ in CONS_STATS},
           "published_D_25_dev": {k: (real["D"][k]["median"] if real["D"].get(k) else None) for k, _, _ in CONS_STATS}}
    return {"groups": groups, "reference": ref, "sim_v2_6_scenes": SIM_V2_6SCENE}


def cons_md(tab: dict) -> str:
    g = tab["groups"]
    cols = list(g)
    s6 = tab["sim_v2_6_scenes"]
    six = {"t_mm": "icp_t_mm", "r_deg": "icp_r_deg", "t_vert_mm": "t_vert_mm", "resid_after_mm": "resid_after_mm", "plane.normal_rms_deg": "normal_rms_deg", "summary.gap_first_last_t_mm": "gap_t_mm",
           "summary.gap_first_last_r_deg": "gap_r_deg"}
    L = ["| statistic | real (2 scans) | published D (25 DEV, stock) | SIM_V2 6 scenes: v1 | v1 + rot x 0.5 | " + " | ".join(cols) + " |", "|---|---|---|---|---|" + "---|" * len(cols)]
    f = lambda v: "n/a" if v is None else f"{v:.3g}"                                                # noqa: E731
    for key, name, _ in CONS_STATS:
        L.append(f"| {name} | {f(tab['reference']['real'][key])} | {f(tab['reference']['published_D_25_dev'][key])} | {s6[six[key]][1]} | {s6[six[key]][2]} | " + " | ".join(f(g[c].get(key)) for c in cols) + " |")
    L.append("")
    L.append("Scans per column: " + ", ".join(f"{c} {g[c]['n_scans']}" for c in cols) + ".  Reported, never used to tune (section 2.5).")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------- report
def fmt(t, d: int = 1) -> str:
    return LA.fmt(t, d) if t is not None else "n/a"


def _f(v, d=1) -> str:
    return "n/a" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:.{d}f}"


def _row_md(a: str, r: dict, c: str, x: dict) -> str:
    ps = r["poses"].get(c, {})
    rs = (r["refusal"].get(c) or {}).get("share") if c in r["refusal"] else None
    if rs is None and ps.get("modes") and CONDS[c].refine:
        tot = sum(ps["modes"].values())
        rs = sum(v for m, v in ps["modes"].items() if m != "refine") / tot if tot else None
    gf = ps.get("gravity_fallback_rate")
    name = c if resolve(a, c) == c else f"{c} (= {resolve(a, c)})"
    return (f"| {name} | {x['n']} / {x['n_scenes']} | {fmt(x['ape'])} ({fmt(x['ape_ref'])}) | {fmt(x['signed'])} | {fmt(x['delta'])} | {_f(x['D'][0])} | {fmt(x['item_median_delta'])} | {x['share_improved']:.2f} / {x['share_worse']:.2f} | "
            f"{_f(x['mean_ape'])} | {'yes' if x['below_target'] else 'no'} | {x['path_changed']:.2f} | {'-' if rs is None else f'{rs:.0%}'} | {_f(ps.get('plane_tilt_deg_med'), 2)} / {'-' if gf is None else f'{gf:.0%}'} | "
            f"{_f(ps.get('given_rigid_t_med'), 1)} / {_f(ps.get('given_rigid_r_med'), 2)} / {_f(ps.get('given_raw_t_med'), 1)} / {_f(ps.get('given_raw_r_med'), 2)} | "
            f"{_f(ps.get('used_rigid_t_med'), 1)} / {_f(ps.get('used_rigid_r_med'), 2)} / {_f(ps.get('used_raw_t_med'), 1)} / {_f(ps.get('used_raw_r_med'), 2)} |")


HEAD_MD = ["| condition | n items / scenes | APE median [CI] (C0 same items) | signed [CI] | Delta [CI] | D | median of the paired item differences [CI] | items improved / worse | mean APE | below 10 % (median and upper bound) | path != C0 | refinement not accepted | plane tilt med deg / gravity fallback | "
           "poses given: rigid t mm / r deg / raw t mm / r deg | used by the fusion |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]


def _arm_md(a: str, r: dict) -> list:
    L = ["", f"## {a}: all conditions against C0 (matched items; Delta negative = lowers the error)", ""] + HEAD_MD
    for c in CONDS:
        x = r["conditions"].get(c)
        if x and x.get("n"):
            L.append(_row_md(a, r, c, x))
    drop = {c: x["dropped_scenes"] for c, x in r["conditions"].items() if x.get("dropped_scenes")}
    if drop:
        L += ["", "Scenes dropped from a comparison (missing in a compared condition): " + "; ".join(f"{c}: {len(v)}" for c, v in drop.items())]
    sect = (("Ladder (C0, R1, R2, RF, RT)", ("C0", "R1", "R2", "RF", "RT")), ("Dose-response, kappa 0 .. 1 (G, K25, K50, C0)", ("G", "K25", "K50", "C0")))
    for title, cs in sect:
        rows = [(c, r["conditions"].get(c)) for c in cs if r["conditions"].get(c, {}).get("n")]
        if len(rows) > 1:
            L += ["", f"### {a}: {title}", "", "| condition | APE median [CI] | Delta vs C0 [CI] | D | items improved |", "|---|---|---|---|---|"]
            L += [f"| {c} | {fmt(x['ape'])} | {fmt(x['delta'])} | {_f(x['D'][0])} | {x['share_improved']:.2f} |" for c, x in rows]
    if r.get("twins"):
        L += ["", f"### {a}: refinement twins (the same poses, refinement OFF against ON; Delta = a(off) - a(on), positive = the refinement lowers the error)", "", "| twin | n | a(off) | a(on) | Delta [CI] |", "|---|---|---|---|---|"]
        L += [f"| {off} vs {on} | {x['n']} | {fmt(x['ape'])} | {fmt(x['ape_ref'])} | {fmt(x['delta'])} |" for (off, on) in TWINS if (x := r["twins"].get(off)) and x.get("n")]
    if r.get("alt_labels"):
        L += ["", "Label under the alternative models (FRAGILE test): " + ", ".join(f"{c}: {l}" for c, l in r["alt_labels"].items())]
    if r.get("non_monotone"):
        L += ["", "Median APE along kappa 0 .. 1 (G, K25, K50, C0): " + ", ".join(f"{c} {_f(v)}" for c, v in r["non_monotone"]["medians"].items())]
    if r.get("absorbed"):
        ab = r["absorbed"]
        L += ["", f"Poses the fusion used, medians over scenes, rigid t mm / r deg: RF {_f(ab['rf_t'], 2)} / {_f(ab['rf_r'], 3)}, C0 {_f(ab['c0_t'], 2)} / {_f(ab['c0_r'], 3)} (ABSORBED when both differ by < 20 %)."]
    if r.get("per_scene"):
        modes = r.get("modes_by_scene", {})
        r2 = (r.get("per_scene_delta") or {}).get("R2", {})
        L += ["", f"### {a}: per scene (median item APE on the items matched in C0, G, RF; refinement mode per scene: A accepted, R refused, N none, - not recorded)", "",
              "| scene | items | C0 | G | RF | RF - C0 | R2 - C0 | G - C0 | refinement C0 / G / RF |", "|---|---|---|---|---|---|---|---|---|"]
        mk = lambda c, s: {"refine": "A", "refused": "R", "none": "N", "off": "off", "not_called": "-"}.get((modes.get(c) or {}).get(s), "-")          # noqa: E731
        L += [f"| {p['scene']} | {p['n']} | {_f(p['C0'])} | {_f(p['G'])} | {_f(p['RF'])} | {_f(p['RF_minus_C0'])} | {_f(r2.get(p['scene']))} | {_f(p['G_minus_C0'])} | "
              f"{mk('C0', p['scene'])} / {mk('G', p['scene'])} / {mk('RF', p['scene'])} |" for p in r["per_scene"]]
    psd = {c: d for c, d in (r.get("per_scene_delta") or {}).items() if resolve(a, c) == c}
    if psd:
        cs = [c for c in ("RF", "R2", "G") if c in psd] + [c for c in CONDS if c in psd and c not in ("RF", "R2", "G")]
        L += ["", f"### {a}: per-scene paired difference of the median item APE, condition - C0 (points; items matched with C0 in the scene)", "", "| scene | " + " | ".join(cs) + " |", "|---|" + "---|" * len(cs)]
        L += [f"| {sc} | " + " | ".join(_f(psd[c].get(sc)) for c in cs) + " |" for sc in sorted({sc for d in psd.values() for sc in d})]
    return L


def render_md(res: dict, title: str = "posereal (track PAR): reading of the runs") -> str:
    L = [f"# {title}", "",
         f"Statistics of `eval.lowring_agg` (strict per-item APE, scene-clustered bootstrap, {res.get('boot', BOOT)} resamples, seed 0, scenes resampled jointly); Delta = a(c) - a(C0) on the matched items, negative = c lowers the error, "
         "D = -Delta.  Pre-declaration docs/POSE_REALISTIC.md, amendment A1.", ""]
    gt = res.get("gates")
    if gt:
        L += ["## Plumbing gates (graded, A1.7)", "", "| gate | status | per arm: status (max |diff| mL, items, scenes) |", "|---|---|---|"]
        for g in ("G2", "G3"):
            per = "; ".join(f"{a}: {v['status']} ({_f(v.get('max_abs_diff_ml'), 6)}, {v['n_items']}, {v['n_scenes']})" for a, v in gt[g]["per_arm"].items())
            L.append(f"| {g} | **{gt[g]['status']}** | {per} |")
        L += ["", f"ENV-DRIFT flag: {'ON (printed next to every label)' if gt.get('env_drift') else 'off'}.  Gate STOP: {'YES: no label is issued' if gt.get('stop') else 'no'}."]
        if gt.get("P_rerun"):
            L += ["", "Information, not a gate: the published rung P re-run on the original scans: " + "; ".join(f"{a}: {v['status']} (max |diff| {_f(v.get('max_abs_diff_ml'), 6)} mL, {v['n_items']} items)" for a, v in gt["P_rerun"].items())]
        L += [""]
    L += ["## The four primary readings (Look 1: tier 1 conditions C0, G, RF only)", "",
          "| arm | claim | label | remarks | flags | a(C0) | D_G = Gap_A [CI] | resolvable | D_RF [CI] | D_R2 [CI] (T0: = R1) | FLOOR D_G / a(C0) [CI] |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a, r in res["arms"].items():
        crf, cg = r["conditions"].get("RF", {}), r["conditions"].get("G", {})
        lab = r["label"] + (f" ({r['label_reason']})" if r.get("label_reason") else "")
        L.append(f"| {a} | {r['claim']} | **{lab}** | {'; '.join(r['remarks']) or '-'} | {'; '.join(r['flags']) or '-'} | {fmt(crf.get('ape_ref'))} | {fmt(cg.get('D'))} | {'yes' if r['gap']['resolvable'] else 'no'} | "
                 f"{fmt(crf.get('D'))} | {fmt(r['conditions'].get('R2', {}).get('D'))} | {fmt([100 * x for x in r['floor']], 0) if np.isfinite(r['floor'][0]) else 'n/a'} % |")
    present_flags = sorted({f.split(" (")[0] for r in res["arms"].values() for f in r["flags"]})
    notes = {"ABSORBED": "the shipped pipeline is insensitive to this pose model after its refinement (the poses the fusion used differ by less than 20 % between RF and C0, in translation and rotation); the label answers that, and not 'real poses would give the same volume'",
             "REFUSAL-DOMINATED": "the refinement did not accept in at least 25 % of the scenes of C0 or RF: those scenes used the injected poses as given",
             "NON-MONOTONE": "the median APE along G, K25, K50, C0 decreases by more than 1.0 point between adjacent kappa values: the labels of the arm are unreliable",
             "FRAGILE": "the label changes when RF is replaced by the replicate-pooled RF, RFlo or RFhi, or (claim B) when read with RT",
             "ENV-DRIFT": "gates G2 / G3 passed only within 0.1 % of the item's volume V_final (graded, A1.7 and A3.1); the paired reference is the re-run C0",
             "G1": "no g1.json was given: the generator identity (gate G1) is not verified in this report"}
    if present_flags:
        L += ["", "Flags: " + "; ".join(f"{f}: {notes.get(f.split(' ')[0] if f.startswith('G1') else f, '')}" for f in present_flags) + "."]
    if gt and gt.get("G3", {}).get("status") == "NA":
        L += ["", "G3 is NA: no scene has a refinement mode other than 'refine' on G, so nothing was graded against the published rung-P rows."]
    if "loss_T6_vs_T2" in res:
        L += ["", "## T6 against T2: the rung-B loss under each pose model (paired, scene-clustered; L = a(T6, c) - a(T2, c))", "", "| condition | n | a(T6) | a(T2) | L [CI] | status vs L_C0 |", "|---|---|---|---|---|---|"]
        for c, x in res["loss_T6_vs_T2"].items():
            if x.get("n"):
                L.append(f"| {c} | {x['n']} | {fmt(x['ape'])} | {fmt(x['ape_ref'])} | **{fmt(x['delta'])}** | {x.get('status', 'n/a')} |")
        if res.get("loss_persists_under_G"):
            L += ["", "The T6 loss PERSISTS under ground-truth poses: it is declared not a pose-model effect, whatever RF says (section 5); a NOT RESOLVABLE arm keeps this statement."]
    for a, r in res["arms"].items():
        L += _arm_md(a, r)
    L += ["", "## Is any condition below the 10 % target? (descriptive, no label)", ""]
    ok = [f"{a} {c}" for a, r in res["arms"].items() for c, x in r["conditions"].items() if c in CONDS and x.get("n") and x.get("below_target")]
    L.append("Median APE below 10.0 with its upper bound below 10.0: " + (", ".join(ok) if ok else "none") + ".")
    return "\n".join(L) + "\n"


def write_items_csv(R: dict, tags, path: Path, rung: str = "B") -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tag", "rung", "scene", "id", "name", "kind", "path", "gt_ml", "total_ml", "ape", "signed"])
        for t in tags:
            for k, r in sorted(R.get(t, {}).get(rung, {}).items()):
                w.writerow([t, rung, k[0], k[1], r.get("name"), r.get("kind"), r.get("path"), r.get("gt_ml"), r.get("total_ml"), round(LA.ape(r), 4), round(LA.signed(r), 4)])


# ------------------------------------------------------------------------------------------------------------- CLI
def _scenes_arg(s: str | None, R_pub: dict, arms) -> list:
    if not s:
        return expected_scenes(R_pub, arms)
    p = Path(s)
    if p.exists():
        return [ln.split()[0] for ln in p.read_text().splitlines() if ln.strip()]
    return [x for x in s.split(",") if x]


def all_tags(arms, rungs=("B",)) -> list:
    return [run_tag(a, c) for a in arms for c in CONDS]


def cmd_gates(a) -> int:
    arms = a.arms.split(",")
    R_pub = load_published(a.published)
    scenes = _scenes_arg(a.scenes, R_pub, arms)
    runs = load_runs(a.runs, [tag(x, "C0") for x in arms] + [tag(x, "G") for x in arms], rungs=("B", "P"))
    g = run_gates(runs, R_pub, arms, scenes, strict=a.strict)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(g, indent=1, default=float))
    for k in ("G2", "G3"):
        print(k, g[k]["status"], {x: (v["status"], v.get("max_abs_diff_ml"), v["n_items"]) for x, v in g[k]["per_arm"].items()})
    print("env_drift", g["env_drift"], "stop", g["stop"])
    return 3 if g["stop"] else 0


def _json_default(o):
    return sorted(o) if isinstance(o, set) else float(o)


def cmd_g4(a) -> int:
    """Gate G4 of the forced-carve twins (amendment A2 item 4; eval.par_posereal_1b): the twin against the untwinned run, per arm and base condition."""
    from eval import par_posereal_1b as B1
    arms = a.arms.split(",")
    scenes = _scenes_arg(a.scenes, load_published(a.published), arms)
    runs = load_runs(a.runs, [tag(x, c) for x in arms for c in ("C0", "G", "RF", "C0c", "Gc", "RFc")], rungs=("B",))
    g = B1.run_g4(runs, arms, scenes, strict=a.strict)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(g, indent=1, default=_json_default))
    for x, per in g["per_arm"].items():
        print("G4", x, {b: (c["status"], c["totals"].get("max_abs_diff_ml"), c["totals"].get("n_items"), c["sigma_status"]) for b, c in per.items()})
    print("G4", g["status"], "env_drift", g["env_drift"], "stop", g["stop"])
    return 3 if g["stop"] else 0


def cmd_agg(a) -> int:
    from eval import par_posereal_1b as B1                  # lazy: par_posereal_1b imports this module
    arms = a.arms.split(",")
    R_pub = load_published(a.published)
    expected = _scenes_arg(a.scenes, R_pub, arms)
    tags = [run_tag(x, c) for x in arms for c in CONDS]
    twin_t = B1.twin_tags(arms)
    runs = load_runs(a.runs, tags + twin_t, rungs=("B", "P"))
    R = runs["R"]
    gates = run_gates(runs, R_pub, arms, expected)
    g1_ok = json.loads(Path(a.g1).read_text()).get("ok") if a.g1 else None
    res = read_all(R, runs["meta"], arms, expected, gates, a.boot, g1_ok)
    res["g1"] = {"provided": a.g1 is not None, "ok": g1_ok}
    res["missing_or_errors"] = {f"{t}/{g}": v for (t, g), v in runs["errors"].items()}
    res["seconds_median"] = {t: float(np.median([v for (tt, g, s), v in runs["seconds"].items() if tt == t and g == "B" and v is not None] or [float("nan")])) for t in tags if t in R}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(res, indent=1, default=_json_default))
    (out / "summary.md").write_text(render_md(res))
    write_items_csv(R, [t for t in tags + twin_t if t in R], out / "items.csv")
    if a.cons:
        (out / "match_check.md").write_text(cons_md(cons_table(a.cons)))
    rc = 0
    if B1.has_twins(R, arms):                                # tier 1b (amendment A2): descriptive, separate from the labels and their gates
        try:
            rep = B1.report(runs, arms, expected, a.boot)
            (out / "twins.json").write_text(json.dumps({k: v for k, v in rep.items() if k not in ("sigma", "sigma_stored", "real_sigma")}, indent=1, default=_json_default))
            (out / "twins.md").write_text(B1.render_twins_md(rep))
            (out / "sigma.json").write_text(json.dumps({k: rep[k] for k in ("schema", "amendment", "boot", "scenes", "arms", "g4", "sigma", "sigma_stored", "real_sigma")}, indent=1, default=_json_default))
            (out / "sigma.md").write_text(B1.render_sigma_md(rep))
        except Exception as e:                               # noqa: BLE001  the labels above are written and printed whatever happens to the supplement
            import traceback
            traceback.print_exc()
            print(f"par_posereal_agg: the tier-1b report (twins, sigma) failed: {e!r}; summary.* is written", flush=True)
            rc = 1
    print((out / "summary.md").read_text()[:4000])
    return rc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("agg")
    g.add_argument("--runs", type=Path, required=True)
    g.add_argument("--arms", default=",".join(ARMS))
    g.add_argument("--published", type=Path, default=PUBLISHED)
    g.add_argument("--scenes", default=None)
    g.add_argument("--g1", default=None)
    g.add_argument("--cons", type=Path, default=None)
    g.add_argument("--out", type=Path, default=DEFAULT_OUT)
    g.add_argument("--boot", type=int, default=BOOT)
    s = sp.add_parser("gates")
    s.add_argument("--runs", type=Path, required=True)
    s.add_argument("--arms", default=",".join(ARMS))
    s.add_argument("--published", type=Path, default=PUBLISHED)
    s.add_argument("--scenes", default=None)
    s.add_argument("--strict", action="store_true")
    s.add_argument("--out", type=Path, default=None)
    f4 = sp.add_parser("g4")
    f4.add_argument("--runs", type=Path, required=True)
    f4.add_argument("--arms", default=",".join(ARMS))
    f4.add_argument("--published", type=Path, default=PUBLISHED)
    f4.add_argument("--scenes", default=None)
    f4.add_argument("--strict", action="store_true")
    f4.add_argument("--out", type=Path, default=None)
    t = sp.add_parser("lowring-table")
    t.add_argument("--published", type=Path, default=PUBLISHED)
    t.add_argument("--boot", type=int, default=BOOT)
    c = sp.add_parser("cons")
    c.add_argument("--cons-root", type=Path, required=True)
    c.add_argument("--real", type=Path, default=REAL_JSON)
    c.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "lowring-table":
        print(lowring_table_md(lowring_table(load_published(a.published), a.boot)))
        return 0
    if a.cmd == "cons":
        md = cons_md(cons_table(a.cons_root, a.real))
        if a.out:
            Path(a.out).write_text(md)
        print(md)
        return 0
    return {"agg": cmd_agg, "gates": cmd_gates, "g4": cmd_g4}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
