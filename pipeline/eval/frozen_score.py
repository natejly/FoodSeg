"""FROZEN-1 scorer: implements docs/CONFIRM_PREREG.md section 3 (metric definitions), the statistics of 3.5, the hypotheses of 4, the harm flags of 7.3 and the labels of 7.1 / 7.2 / 7.4.

    python -m eval.frozen_score all   --root ROOT --out OUT [--arms A,B,..] [--meta META.json] [--verify-rows rows.sha256] [--seal SEAL.json] [--variant iphone_v2] [--boot 10000]   rows + statistics (THE scoring command)
    python -m eval.frozen_score rows  --root ROOT --out OUT ...        only the per-item / per-scene / crash rows (rows_items.csv, rows_scenes.csv, crash_rows.csv)
    python -m eval.frozen_score stats --rows OUT --out OUT             only the statistics, from the three CSVs (no GT, no scan data)
    python -m eval.frozen_score gates --root ROOT --out OUT            regression gates g1 / g2 / g3 of the runner (docs/FROZEN_CONFIG.md section 7)
    python -m eval.frozen_score hash-rows --root ROOT                  sha256 of the run JSON tree (8.2 step 4; `all --seal` writes it to OUT/rows.sha256 BEFORE any row is read)
    python -m eval.frozen_score variants --main OUT0 --variants v3b_nom=OUT1,v3b_high=OUT2 --out OUT     S1 / S2: BASE vs FROZEN1 on the sensor variants next to the iphone_v2 numbers of the same scenes
    python -m eval.frozen_score s9 --main OUT0 --s9 OUT9 --out OUT                                      S9: BASE on the scenes absent for a T2 failure vs BASE on the listed scenes
    python -m eval.frozen_score real-table --root ROOT --truth data/demo_truth.json --out OUT   the two real scans next to the weighed truth (report only)
    python -m eval.frozen_score dev-meta --lowring-items results/lowring/dev/items.csv --out META.json   scene / item metadata of the DEV scenes from the existing item tables

Inputs: ROOT/lists/{T0,T2}.txt (lines `set<TAB>scan dir`; T0 = stock scans, T2 = low-ring scans; the same scenes), ROOT/runs/<arm>/<set>/<scene>.json (+ .lift.npz) written by eval.frozen_run.
GT is read from each scan dir (gt.json, gt/points.npz, gt/underside.npz); the run JSONs carry no GT.  Matching of predicted items to GT items is by geometry only (never by name):
synth_learn.rm_match.match_scene (registration + 5 mm rule) and the strict one-row-per-GT-item assignment of eval.kcal_e2e_plated.assign with the overlaps of samlift_freed.overlap.
An absent run file is a CRASH ROW (every scored GT item missed), never a skipped scene.

Prereg mismatches (what could not be implemented as written; also listed in docs/FROZEN_CONFIG.md): see MISMATCHES below.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

from eval import cropname_core as CC
from eval import frozen_config as C
from eval import kcal_e2e_plated as KP

B_DEFAULT = 10000                    # 3.5: every interval of this study
CONVEX_CUT = 0.8411                  # M8: median convexity of the 66 DEV plate items (results/prereg/dev_power.json, convexity_median_T0_plates)
HOLM_FAMILY = ("H2", "H3a", "H4", "H5")
MISMATCHES = [
    "M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (samlift_freed.overlap skips it silently); the prereg says the scorer stops. Implemented as a pipeline-failure crash row "
    "('no usable lift') so that one degenerate cell cannot block the whole scoring; the scorer prints the number of such cells.",
    "3.4: the population flag any_mass_suspect is read from --meta (manifest); DEV scenes have no such flag, so every DEV scene counts as not suspect (S7 equals the main kcal row on DEV).",
    "3.8: family / family_fresh / mesh_in_old_pool / volume_source / recipe come from --meta; for DEV the meta file holds recipe v1, family = the item's food name and no freshness flags (DEV has no manifest).",
    "M8: convexity is computed from gt/points.npz (+ underside samples) exactly as surfbias_run does; the DEV meta file also carries the table values and the scorer asserts that they agree.",
    "S1 / S2 (sensor variants) are run by scoring the variant roots separately (frz_confirm.sh runs the same chain per root); `frozen_score variants` joins their rows with the main rows; S9 needs confirmcap_summary.json and `ARMSET=base` runs (see docs/FROZEN_AUDIT.md).",
]

ITEM_FIELDS = ["arm", "scene", "gid", "true_name", "V_g", "convexity", "convex", "family", "family_fresh", "mesh_in_old_pool", "recipe", "variant", "found", "row_item", "V_hat", "ape", "signed",
               "pred_name", "exact", "price", "true_kcal", "pred_kcal", "k_ape", "mass_suspect", "volume_source", "identity_exact"]
SCENE_FIELDS = ["arm", "scene", "status", "failure_reason", "n_items", "extras", "absorbed", "extra_vol_share", "tot_v_ape", "tot_v_sgn", "tot_k_ape", "tot_k_sgn", "kcal_ok", "any_mass_suspect", "kcal_pop",
                "missed_share", "runtime_s", "n_scored", "recipe", "hm_strict_diff_items", "refine_mode", "refine_gain_all", "refine_gain_obj", "carve_used"]


# ------------------------------------------------------------------------------------------------------------------------------ truth, meta
def read_list(p: Path) -> dict[str, tuple[str, Path]]:
    out = {}
    for ln in Path(p).read_text().splitlines():
        if ln.strip():
            sset, d = ln.split("\t")[:2]
            out[Path(d.strip()).name] = (sset, Path(d.strip()))
    return out


def load_gt(sd: Path) -> dict:
    return json.loads((Path(sd) / "gt.json").read_text())


def check_truth_equal(gt0: dict, gt2: dict, scene: str) -> None:
    """M0: the scored GT items (ids, names, volumes, mass, kcal) of the stock and the T2 gt.json are identical."""
    a, _ = KP.gt_rows(gt0)
    b, _ = KP.gt_rows(gt2)
    if set(a) != set(b) or any(a[g]["name"] != b[g]["name"] or abs(a[g]["v"] - b[g]["v"]) > 1e-9 or a[g]["m"] != b[g]["m"] or a[g]["k"] != b[g]["k"] for g in a):
        raise AssertionError(f"scene {scene}: scored GT items differ between the stock and the T2 gt.json (scene-list error)")


def convexity_by_gid(sd: Path) -> dict[int, float]:
    """M8: V_g / ConvexHull(item surface samples).volume with the samples of eval.surfbias_truth.ItemTruth built exactly as eval.surfbias_run.score_scene builds them."""
    from scipy.spatial import ConvexHull
    from eval import surfbias_truth as T
    sd = Path(sd)
    z = np.load(sd / "gt/points.npz")
    gj = load_gt(sd)
    A = np.array(gj["world_to_arkit"])
    gxyz, glab = z["xyz"].astype(float), z["label"].astype(int)
    und = np.load(sd / "gt/underside.npz") if (sd / "gt/underside.npz").exists() else {}
    out = {}
    for it in gj["items"]:
        i = int(it["id"])
        if float(it["volume_ml"]) <= KP.SCORED_MIN_ML or it.get("off_container"):
            continue
        p = gxyz[glab == i]
        hid = T.world_to_arkit(und[f"hidden_{i}"], A) if f"hidden_{i}" in und else None
        con = T.world_to_arkit(und[f"contact_{i}"], A) if f"contact_{i}" in und else None
        tr = T.ItemTruth(p, float(it["volume_ml"]), hid, con)
        try:
            out[i] = float(float(it["volume_ml"]) / (ConvexHull(tr.pts).volume * 1e6))
        except Exception:                                                                       # noqa: BLE001
            out[i] = float("nan")
    return out


def dev_meta(items_csv: Path) -> dict:
    """Scene / item metadata of the DEV scenes from results/lowring/dev/items.csv (T0 rows at rung B): convexity per item; recipe v1; family = the food name."""
    meta: dict = {"scenes": {}, "items": {}}
    for r in csv.DictReader(open(items_csv)):
        if r["arm"] != "T0" or r["rung"] != "B":
            continue
        meta["scenes"].setdefault(r["scene"], {"recipe": "v1", "variant": "iphone_v2", "any_mass_suspect": False, "volume_source": ""})
        meta["items"][f"{r['scene']}:{r['id']}"] = {"convexity": float(r["convexity"]), "family": r["name"], "name": r["name"]}
    return meta


# ------------------------------------------------------------------------------------------------------------------------------ rows
def _is_failure(j: dict | None) -> str | None:
    if j is None:
        return "absent run file"
    if "error" in j:
        return "exception: " + str(j["error"])[:160]
    if j.get("status") == "naming_failed":
        return "naming failed (no specific name)"
    if not j.get("items"):
        return "no kept items"
    for it in j["items"]:
        v = it.get("volume_pipeline_ml", it.get("volume_ml"))
        if v is None or not np.isfinite(float(v)):
            return "non-finite volume"
    return None


def _norm_items(j: dict) -> dict:
    """M4: the scored volume is volume_pipeline_ml when present, else volume_ml."""
    items = []
    for it in j["items"]:
        it2 = dict(it)
        if it.get("volume_pipeline_ml") is not None:
            it2["volume_ml"] = float(it["volume_pipeline_ml"])
        items.append(it2)
    return {**j, "items": items}


def compute_overlaps(root: Path, arm: str, cells: list[tuple[str, Path]], ov_root: Path) -> None:
    """eval.samlift_freed.overlap on the cells that have a run file and a lift (strict: a missing file is an error)."""
    from eval import samlift_freed as SF
    lst = ov_root / f"list_{arm}.txt"
    ov_root.mkdir(parents=True, exist_ok=True)
    lst.write_text("".join(f"{sset}\t{sd}\n" for sset, sd in cells))
    SF.overlap(root / "runs", arm, lst, ov_root / arm, strict=False)


def build_rows(root: Path, arms: list[str], lists: dict[str, dict], meta: dict, work: Path, log=print, variant: str | None = None) -> tuple[list[dict], list[dict], list[dict]]:
    """-> (item rows, scene rows, crash rows) for every (arm, scene) of the frozen list."""
    from synth_learn import rm_match
    t0, t2 = lists["T0"], lists["T2"]
    scenes = sorted(t0)
    if set(t2) != set(t0):
        raise AssertionError(f"scene lists differ: stock-only {sorted(set(t0) - set(t2))}, T2-only {sorted(set(t2) - set(t0))}")
    for sc in scenes:
        check_truth_equal(load_gt(t0[sc][1]), load_gt(t2[sc][1]), sc)
    conv_cache: dict = {}
    reruns = json.loads((root / "infra_reruns.json").read_text()) if (root / "infra_reruns.json").exists() else {}      # {"arm/scene": cause}: cells re-run after an INFRASTRUCTURE failure (8.4), logged beforehand
    if meta.get("scenes"):                                      # a metadata file was given: every scene of the list must be in it (3.7 item 5: a scene missing from a manifest aborts the scoring)
        miss = [sc for sc in scenes if sc not in meta["scenes"]]
        if miss:
            raise AssertionError(f"scenes missing from the metadata file: {miss[:5]} ({len(miss)})")
    items_out, scenes_out, crash = [], [], []
    for arm in arms:
        cap = C.ARM_SPEC[arm][0]
        L = lists[cap] if cap in lists else lists["T2"]
        cells = []
        for sc in scenes:
            sset, sd = L[sc]
            f = root / "runs" / arm / sset / f"{sc}.json"
            if f.exists() and (f.with_suffix(".lift.npz")).exists() and "error" not in json.loads(f.read_text()):
                cells.append((sset, sd))
        compute_overlaps(root, arm, cells, work / "ov")
        for sc in scenes:
            sset, sd = L[sc]
            f = root / "runs" / arm / sset / f"{sc}.json"
            j = json.loads(f.read_text()) if f.exists() else None
            reason = _is_failure(j)
            gt = load_gt(sd)
            truth, kcal_ok = KP.gt_rows(gt)
            truth_asset = {int(i["id"]): i.get("asset_id") for i in gt["items"]}
            ov = None
            gm = None
            if reason is None:
                lift = f.with_suffix(".lift.npz")
                ovf = work / "ov" / arm / sset / f"{sc}.json"
                if not lift.exists():
                    reason = "no lift file"
                elif not ovf.exists():
                    reason = "no usable lift (< 50 lifted food points)"          # MISMATCHES[0]
                else:
                    ov = {tuple(map(int, k.split(","))): n for k, n in json.loads(ovf.read_text())["cnt"].items()}
                    gm = rm_match.match_scene(j, lift, sd, identity=arm.startswith("GTM"))
                    gm["items"] = {str(k): v for k, v in gm["items"].items()}
            if reason is None:
                j2 = {**_norm_items(j), "gt_match": gm}
                rec = KP.scene_record(j2, gt, sc, ov)
                row_of, frag_of = KP.assign(j2, truth, ov)
                by_id = {int(i["id"]): i for i in j2["items"]}
            else:
                rec = KP.scene_record(None, gt, sc, None)
                row_of, frag_of, by_id = {}, {}, {}
            av = KP.arm_values({sc: rec}, "")
            hm_diff = None
            if reason is None:                                    # P2 (8.1): the glue reproduces honest_metric's strict per-item APE (differs only where fragments exist: honest_metric lets the last fragment win)
                from eval import honest_metric as HM
                hrows, _ = HM.scene_rows(j2, sc, "volume_ml", ov)
                hm = {r["gid"]: (100.0 if r["missed"] else float(HM.ape(r["est"], r["vol"]))) for r in hrows}
                hm_diff = sum(1 for g_, v_ in hm.items() if abs(av["items"][(sc, g_)]["v_ape"] - v_) > 1e-6)
            m = meta.get("scenes", {}).get(sc, {})
            mass_susp = bool(m.get("any_mass_suspect", False))
            sd0 = t0[sc][1]                                      # M8: convexity is a property of the item, not of a capture: always the stock scan's ground-truth samples
            if sd0 not in conv_cache:
                conv_cache[sd0] = convexity_by_gid(sd0)
            kcal_pop = bool(kcal_ok and not mass_susp)
            n_found = 0
            for r in rec["rows"]:
                gid = r["gid"]
                key = f"{sc}:{gid}"
                im = meta.get("items", {}).get(key, {})
                if meta.get("items") and not im:
                    raise AssertionError(f"scored GT item {key} has no entry in the metadata file (metadata join failed)")
                conv = conv_cache[sd0].get(gid, float("nan"))
                if "convexity" in im:                            # DEV metadata carries the table value: it must agree with the one computed from the ground truth
                    assert abs(im["convexity"] - conv) < 1e-3, f"convexity mismatch {key}: metadata {im['convexity']} computed {conv}"
                    conv = im["convexity"]
                if im.get("mesh") and (truth_asset.get(gid) not in (None, im["mesh"])):
                    raise AssertionError(f"metadata join failed for {key}: gt.json asset_id {truth_asset.get(gid)!r} != metadata mesh {im['mesh']!r}")
                it = by_id.get(row_of.get(gid)) if gid in row_of else None
                found = r["pred"] is not None
                n_found += found
                pname = it.get("name") if it else None
                lv = CC.match_level(pname, r["true"]["name"]) if found else {"exact": False, "row": False, "price": False}
                ai = av["items"][(sc, gid)]
                items_out.append({
                    "arm": arm, "scene": sc, "gid": gid, "true_name": r["true"]["name"], "V_g": r["true"]["v"], "convexity": conv, "convex": (None if not np.isfinite(conv) else bool(conv >= CONVEX_CUT)),
                    "family": im.get("family", m.get("family", r["true"]["name"])), "family_fresh": im.get("family_fresh", m.get("family_fresh")),
                    "mesh_in_old_pool": im.get("mesh_in_old_pool", m.get("mesh_in_old_pool")), "recipe": m.get("recipe", ""), "variant": variant or m.get("variant", ""),
                    "found": int(found), "row_item": (row_of.get(gid) if found else None), "V_hat": (r["pred"]["v"] if found else 0.0), "ape": ai["v_ape"], "signed": ai["v_sgn"],
                    "pred_name": pname, "exact": int(lv["exact"]), "price": int(lv["price"]), "true_kcal": r["true"]["k"], "pred_kcal": ((r["pred"]["k"] or 0.0) if found else 0.0),
                    "k_ape": ai.get("k_ape"), "mass_suspect": int(bool(im.get("mass_suspect", False))), "volume_source": m.get("volume_source", ""), "identity_exact": m.get("identity_exact")})
            n_scored = len(rec["rows"])
            sup = (j or {}).get("support") or {}                                                    # what the run recorded about the pose refinement and the carve gate (sensitivity family M, REAL_MASKS.md)
            rf = ((sup.get("pose_correct") or {}).get("refine")) or {}
            kept_v = (sum((r["pred"]["v"] or 0.0) for r in rec["rows"] if r["pred"]) + sum((f["v"] or 0.0) for r in rec["rows"] for f in r["frags"]) + sum((e["v"] or 0.0) for e in rec["extras"]))
            extra_share = (sum((e["v"] or 0.0) for e in rec["extras"]) / kept_v) if kept_v > 0 else None       # M2: the share of the predicted volume that belongs to extras (not defined without a kept item)
            status = "ok" if reason is None else "pipeline_failure"
            if reason is None and f"{arm}/{sc}" in reruns:
                status = "infra_rerun_ok"
            scenes_out.append({
                "arm": arm, "scene": sc, "status": status, "failure_reason": reason or (f"infra re-run: {reruns[f'{arm}/{sc}']}" if status == "infra_rerun_ok" else ""),
                "n_items": (len(j["items"]) if (j and "items" in j) else 0), "extras": len(rec["extras"]), "absorbed": sum(len(r["frags"]) for r in rec["rows"]), "extra_vol_share": extra_share,
                "tot_v_ape": (float(av["tot_v_ape"][0]) if len(av["tot_v_ape"]) else 100.0), "tot_v_sgn": (float(av["tot_v_sgn"][0]) if len(av["tot_v_sgn"]) else -100.0),
                "tot_k_ape": (float(av["tot_ape"][0]) if len(av["tot_ape"]) else None), "tot_k_sgn": (float(av["tot_sgn"][0]) if len(av["tot_sgn"]) else None),
                "kcal_ok": int(kcal_ok), "any_mass_suspect": int(mass_susp), "kcal_pop": int(kcal_pop), "missed_share": (n_scored - n_found) / max(n_scored, 1),
                "runtime_s": (j or {}).get("seconds"), "n_scored": n_scored, "recipe": m.get("recipe", ""), "hm_strict_diff_items": hm_diff,
                "refine_mode": rf.get("mode"), "refine_gain_all": rf.get("gain_all"), "refine_gain_obj": rf.get("gain_obj"), "carve_used": (sup.get("carve") or {}).get("used")})
            if reason is not None:
                crash.append({"arm": arm, "scene": sc, "status": "pipeline_failure", "failure_reason": reason, "log": str(f)})
        log(f"rows {arm}: {len(scenes)} scenes, {sum(1 for c in crash if c['arm'] == arm)} crash rows")
    return items_out, scenes_out, crash


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def read_csv(path: Path) -> list[dict]:
    return list(csv.DictReader(open(path)))


def _f(x):
    return None if x in ("", None) else float(x)


# ------------------------------------------------------------------------------------------------------------------------------ statistics (3.5)
def _groups(labels) -> list[np.ndarray]:
    labels = np.asarray(labels, object)
    u = sorted(set(labels.tolist()))
    return [np.flatnonzero(labels == s) for s in u]


def boot1(vals, labels, stat=np.median, B: int = B_DEFAULT) -> tuple[float, float, float]:
    """Single-arm interval: scene-clustered percentile bootstrap, np.random.default_rng(0) afresh, scenes drawn with replacement with all their items, 2.5 / 97.5 percentiles."""
    vals = np.asarray(vals, float)
    if not len(vals):
        return (float("nan"),) * 3
    g = _groups(labels)
    rng = np.random.default_rng(0)
    d = np.array([stat(np.concatenate([vals[g[i]] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)])
    return float(stat(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot2(a, b, labels, stat=np.median, B: int = B_DEFAULT) -> dict:
    """Paired difference stat(a) - stat(b) over the common units (a = the arm of the claim, b = the comparator), both resampled jointly by scene, default_rng(0) afresh; the bootstrap
    p-value of 3.5: p = min(1, 2 (1 + min(#{d* <= 0}, #{d* >= 0})) / (B + 1))."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a):
        return {"n": 0, "point": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan")}
    g = _groups(labels)
    rng = np.random.default_rng(0)
    d = np.empty(B)
    for k in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d[k] = stat(a[idx]) - stat(b[idx])
    p = min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B + 1))
    return {"n": int(len(a)), "n_scenes": len(g), "point": float(stat(a) - stat(b)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "p": float(p)}


def holm(ps: dict[str, float]) -> dict[str, float]:
    order = sorted(ps, key=lambda k: ps[k])
    m, out, run = len(order), {}, 0.0
    for r, k in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[k]))
        out[k] = run
    return out


class Rows:
    """Row tables as arrays, aligned per arm by the sorted (scene, gid) / scene keys."""

    def __init__(self, items: list[dict], scenes: list[dict]):
        self.arms = sorted({r["arm"] for r in items})
        self.items = {a: sorted([r for r in items if r["arm"] == a], key=lambda r: (r["scene"], int(r["gid"]))) for a in self.arms}
        self.scenes = {a: sorted([r for r in scenes if r["arm"] == a], key=lambda r: r["scene"]) for a in self.arms}

    def keys(self, arm):
        return [(r["scene"], int(r["gid"])) for r in self.items[arm]]

    def item_vec(self, arm, field, mask=None):
        rows = self.items[arm]
        v = np.array([float(r[field]) if r[field] not in ("", None) else np.nan for r in rows])
        sc = np.array([r["scene"] for r in rows], object)
        keep = np.ones(len(rows), bool) if mask is None else mask(rows)
        return v[keep], sc[keep]

    def family_labels(self, arm) -> np.ndarray:
        """Cluster labels of the item rows by FOOD FAMILY (manifest `family`; meshes repeat across scenes): the amendment of docs/CONFIRM_PREREG.md appendix B (b).  A row without a family is its own cluster
        '(none)' (DEV rows carry the food name as family)."""
        return np.array([str(r.get("family") or "(none)") for r in self.items[arm]], object)

    def scene_vec(self, arm, field, pop=None):
        rows = [r for r in self.scenes[arm] if pop is None or int(r[pop])]
        return np.array([float(r[field]) if r[field] not in ("", None) else np.nan for r in rows]), np.array([r["scene"] for r in rows], object)


def absolute(R: Rows, arm: str, B: int) -> dict:
    ape, sc = R.item_vec(arm, "ape")
    sgn_all, _ = R.item_vec(arm, "signed")
    found, _ = R.item_vec(arm, "found")
    fm = found > 0
    out = {"n_items": int(len(ape)), "n_scenes": int(len(set(sc.tolist()))),
           "median_ape": boot1(ape, sc, np.median, B), "median_ape_family_clustered": boot1(ape, R.family_labels(arm), np.median, B), "median_signed_found": boot1(sgn_all[fm], sc[fm], np.median, B), "median_signed_all": boot1(sgn_all, sc, np.median, B),
           "missed_share_items": float(1 - fm.mean()) if len(fm) else float("nan"), "share_ape_le_10": float((ape <= 10).mean()) if len(ape) else float("nan"),
           "mean_ape_cap100": float(np.minimum(ape, 100).mean()) if len(ape) else float("nan"), "p90_ape": float(np.percentile(ape, 90)) if len(ape) else float("nan")}
    ex, _ = R.item_vec(arm, "exact")
    pr, _ = R.item_vec(arm, "price")
    out["rnri_exact"] = boot1(ex, sc, np.mean, B)
    out["rnri_price"] = boot1(pr, sc, np.mean, B)
    out["name_acc_found_exact"] = boot1(ex[fm], sc[fm], np.mean, B) if fm.any() else (float("nan"),) * 3
    out["name_acc_found_price"] = boot1(pr[fm], sc[fm], np.mean, B) if fm.any() else (float("nan"),) * 3
    tv, ts = R.scene_vec(arm, "tot_v_ape")
    out["per_scan_volume_ape"] = boot1(tv, ts, np.median, B)
    kv, ks = R.scene_vec(arm, "tot_k_ape", "kcal_pop")
    ksg, _ = R.scene_vec(arm, "tot_k_sgn", "kcal_pop")
    ok = ~np.isnan(kv)
    out["per_plate_kcal_ape"] = boot1(kv[ok], ks[ok], np.median, B) if ok.any() else (float("nan"),) * 3
    out["per_plate_kcal_signed"] = boot1(ksg[ok], ks[ok], np.median, B) if ok.any() else (float("nan"),) * 3
    ev, es = R.scene_vec(arm, "extras")
    ms, _ = R.scene_vec(arm, "missed_share")
    out["extras_per_scene"] = float(ev.mean()) if len(ev) else float("nan")
    out["missed_share_scene_mean"] = float(ms.mean()) if len(ms) else float("nan")
    out["crashed_scenes"] = int(sum(1 for r in R.scenes[arm] if r["status"] == "pipeline_failure"))
    xs = np.array([float(r["extra_vol_share"]) for r in R.scenes[arm] if r.get("extra_vol_share") not in ("", None)])
    out["extra_volume_share_mean"] = float(xs.mean()) if len(xs) else float("nan")
    rt = [float(r["runtime_s"]) for r in R.scenes[arm] if r["runtime_s"] not in ("", None)]
    out["runtime_s_median"] = float(np.median(rt)) if rt else None
    return out


def contrast(R: Rows, b: str, a: str, B: int) -> dict:
    """b - a (the arm of the claim minus the comparator) for every quantity of 4.1 / 7.3."""
    out = {}
    for fld, key in (("ape", "median_ape"),):
        x, sc = R.item_vec(b, fld)
        y, _ = R.item_vec(a, fld)
        out[key] = {**boot2(x, y, sc, np.median, B), "median_of_item_diffs": float(np.median(x - y)) if len(x) else float("nan"), "share_improved": float(np.mean(x < y)) if len(x) else float("nan"),
                    "share_worse": float(np.mean(x > y)) if len(x) else float("nan")}
    for fld in ("exact", "price"):
        x, sc = R.item_vec(b, fld)
        y, _ = R.item_vec(a, fld)
        out[f"rnri_{fld}"] = boot2(x, y, sc, np.mean, B)
    assert R.keys(b) == R.keys(a), f"{b} and {a} do not hold the same (scene, gid) rows"
    fam = R.family_labels(b)
    ax, _ = R.item_vec(b, "ape")
    ay, _ = R.item_vec(a, "ape")
    out["median_ape_family_clustered"] = boot2(ax, ay, fam, np.median, B)           # sensitivity (appendix B (b)): same difference of medians, families resampled instead of scenes
    for fld in ("exact", "price"):
        x, _ = R.item_vec(b, fld)
        y, _ = R.item_vec(a, fld)
        out[f"rnri_{fld}_family_clustered"] = boot2(x, y, fam, np.mean, B)
    sx, sc = R.item_vec(b, "signed")
    sy, _ = R.item_vec(a, "signed")
    out["median_signed_all"] = boot2(sx, sy, sc, np.median, B)         # difference of the medians of the signed error, every scored item (a missed item counts -100)
    assert R.keys(b) == R.keys(a), f"{b} and {a} do not hold the same (scene, gid) rows"
    for fld, key, pop in (("tot_v_ape", "per_scan_volume_ape", None), ("tot_k_ape", "per_plate_kcal_ape", "kcal_pop")):
        x, sc = R.scene_vec(b, fld, pop)
        y, _ = R.scene_vec(a, fld, pop)
        ok = ~(np.isnan(x) | np.isnan(y))
        out[key] = boot2(x[ok], y[ok], sc[ok], np.median, B)
    for fld, key in (("missed_share", "missed_share_scene_mean"), ("extras", "extras_per_scene")):
        x, sc = R.scene_vec(b, fld)
        y, _ = R.scene_vec(a, fld)
        out[key] = boot2(x, y, sc, np.mean, B)
    crash_b = np.array([float(r["status"] == "pipeline_failure") for r in R.scenes[b]])
    crash_a = np.array([float(r["status"] == "pipeline_failure") for r in R.scenes[a]])
    out["crash_share"] = boot2(crash_b, crash_a, np.array([r["scene"] for r in R.scenes[b]], object), np.mean, B)
    return out


CONTRASTS = {"C1": ("FROZEN1", "BASE"), "C2": ("CAP", "BASE"), "C3": ("SEG", "BASE"), "C4": ("FROZEN1", "CAP"), "C5": ("FROZEN1", "SEG"), "C6": ("GTM_T2", "GTM_T0"), "C7": ("FROZEN1", "NAM8")}


def hypotheses(R: Rows, ct: dict, ab: dict) -> dict:
    """4.1 / 7.1 / 7.2 / 7.3 / 7.4 on the contrasts."""
    n_sc = len(set(r["scene"] for r in R.scenes.get("BASE", []) if int(float(r.get("n_scored") or 0)) > 0))        # 6.4: N = plate scenes of the list with at least one scored GT item
    out: dict = {"n_scenes": n_sc}
    c1 = ct.get("C1", {}).get("median_ape")
    if c1:
        L, U = c1["lo"], c1["hi"]
        lab = "SUPPORTED" if U < 0 else ("NOT SUPPORTED" if L > -2.0 else "INCONCLUSIVE")
        if lab == "NOT SUPPORTED" and n_sc < 100:
            lab = "INCONCLUSIVE"
        note = " below the 1-point threshold of docs/LOW_RING.md 0.9" if lab == "SUPPORTED" and abs(c1["point"]) < 1.0 else ""
        out["H1"] = {"label": lab + note, "point": c1["point"], "lo": L, "hi": U, "N_scenes": n_sc, "underpowered": n_sc < 100}
        fc = ct["C1"].get("median_ape_family_clustered")
        if fc:
            out["H1"]["family_clustered"] = {k: fc[k] for k in ("point", "lo", "hi")}      # sensitivity only: the label above is decided by the scene-clustered interval
    ps = {}
    if "C6" in ct:
        ps["H2"] = ct["C6"]["median_ape"]["p"]
    if "C3" in ct:
        ps["H3a"] = ct["C3"]["rnri_price"]["p"]
    if "C7" in ct:
        ps["H4"] = ct["C7"]["rnri_price"]["p"]
    if "C1" in ct:
        ps["H5"] = ct["C1"]["per_plate_kcal_ape"]["p"]
    tested = set(ps)
    adj = holm({h: ps.get(h, 1.0) for h in HOLM_FAMILY}) if ps else {}                  # 4.2: the family is ALWAYS the four secondaries; an untested one enters with p = 1 (it cannot make the others look better)
    spec = {"H2": ("C6", "median_ape", -1), "H3a": ("C3", "rnri_price", +1), "H4": ("C7", "rnri_price", +1), "H5": ("C1", "per_plate_kcal_ape", -1)}
    for h, (c, q, sign) in spec.items():
        if h not in tested:
            out[h] = {"label": "NOT TESTED"}
            continue
        d = ct[c][q]
        good = d["point"] * sign > 0
        label = "SUPPORTED" if (adj[h] < 0.05 and good) else ("REVERSED" if (adj[h] < 0.05 and not good) else "NOT SHOWN")
        if h == "H4" and label == "SUPPORTED":
            e = ct[c]["rnri_exact"]
            if e["hi"] < 0 or e["lo"] > 0:
                if e["point"] < 0:
                    label = "SUPPORTED WITH CAVEAT (exact reverses)"
        out[h] = {"label": label, "point": d["point"], "lo": d["lo"], "hi": d["hi"], "p": d["p"], "p_holm": adj[h]}
        fq = {"H2": "median_ape_family_clustered", "H3a": "rnri_price_family_clustered", "H4": "rnri_price_family_clustered"}.get(h)
        if fq and ct[c].get(fq):
            out[h]["family_clustered"] = {k: ct[c][fq][k] for k in ("point", "lo", "hi", "p")}
    if "C3" in ct:
        u = ct["C3"]["median_ape"]["hi"]
        out["H3b"] = {"label": "NO HARM" if u < 2.0 else "HARM POSSIBLE", "upper": u, "upper_family_clustered": ct["C3"].get("median_ape_family_clustered", {}).get("hi")}
    # 7.3 harm flags against BASE
    harm = {}
    for arm, c in (("FROZEN1", "C1"), ("CAP", "C2"), ("SEG", "C3")):
        if c not in ct:
            continue
        d = ct[c]
        h = {1: d["median_ape"]["lo"] > 0, 2: d["per_plate_kcal_ape"]["lo"] > 0, 3: d["rnri_price"]["hi"] < 0,
             4: d["missed_share_scene_mean"]["lo"] > 0 and d["missed_share_scene_mean"]["point"] > 0.02, 5: d["extras_per_scene"]["lo"] > 0 and d["extras_per_scene"]["point"] > 0.25,
             6: d["crash_share"]["point"] > 0.02}
        harm[arm] = {"flags": [k for k, v in h.items() if v], "criteria": {str(k): bool(v) for k, v in h.items()}}
    out["harm"] = harm
    # 7.4 what ships
    ship = "BASE"
    if "H1" in out and out["H1"]["label"].startswith("SUPPORTED") and not harm.get("FROZEN1", {}).get("flags"):
        ship = "FROZEN1"
    else:
        cands = []
        if "C2" in ct and ct["C2"]["median_ape"]["hi"] < 0 and not harm.get("CAP", {}).get("flags"):
            cands.append(("CAP", ab["CAP"]["median_ape"][0]))
        if ("C3" in ct and out.get("H3a", {}).get("label") == "SUPPORTED" and out.get("H3b", {}).get("label") == "NO HARM" and ct["C3"]["per_plate_kcal_ape"]["hi"] < 3.0
                and not harm.get("SEG", {}).get("flags")):
            cands.append(("SEG", ab["SEG"]["median_ape"][0]))
        if cands:
            cands.sort(key=lambda t: (t[1], 0 if t[0] == "CAP" else 1))
            ship = cands[0][0]
    out["ships"] = ship
    return out


def sensitivity(R: Rows, B: int) -> dict:
    """Section 5 rows computable from the row tables: S3, S4, S5, S6, S7, S8 and S11 (appendix B, amendment B19: bit-identical vs round-off-only shared-frame identity) (S1 / S2: `frozen_score variants`; S9: `frozen_score s9`).  A subset is chosen ONCE, by the (scene, gid) keys of the BASE rows,
    and applied to every arm, so the paired arrays are aligned whatever a row's own flags say."""
    rows = {}
    if "BASE" not in R.arms or "FROZEN1" not in R.arms:
        return rows
    assert R.keys("BASE") == R.keys("FROZEN1"), "BASE and FROZEN1 do not hold the same (scene, gid) rows"
    base_rows = R.items["BASE"]

    def one(name, keep):
        mask = np.array([bool(keep(r)) for r in base_rows])
        res = {}
        ib, sc = R.item_vec("BASE", "ape", lambda rows_, m=mask: m)
        ifz, _ = R.item_vec("FROZEN1", "ape", lambda rows_, m=mask: m)
        if len(ib):
            res["n_items"] = int(len(ib))
            res["BASE_median_ape"], res["FROZEN1_median_ape"] = boot1(ib, sc, np.median, B), boot1(ifz, sc, np.median, B)
            res["paired"] = boot2(ifz, ib, sc, np.median, B)
        rows[name] = res

    tr = lambda r, k: str(r.get(k)).lower() == "true"                   # noqa: E731
    scene_any_old = {}
    for r in base_rows:
        scene_any_old[r["scene"]] = scene_any_old.get(r["scene"], False) or tr(r, "mesh_in_old_pool")
    one("S3_fresh_families", lambda r: tr(r, "family_fresh"))
    one("S3_seen_families", lambda r: str(r.get("family_fresh")).lower() == "false")
    one("S4_scenes_without_an_old_pool_mesh", lambda r: not scene_any_old[r["scene"]])          # 5: SCENES with no item whose mesh was in the old pool (all their items)
    one("S5_convex", lambda r: str(r.get("convex")) == "True")
    one("S5_concave", lambda r: str(r.get("convex")) == "False")
    for rec in sorted({r.get("recipe") for r in base_rows if r.get("recipe")}):
        one(f"S6_recipe_{rec}", lambda r, rec=rec: r.get("recipe") == rec)
    for vs in sorted({r.get("volume_source") for r in base_rows if r.get("volume_source")}):
        one(f"S8_volume_source_{vs}", lambda r, vs=vs: r.get("volume_source") == vs)
    one("S11_identity_bit_exact_scenes", lambda r: tr(r, "identity_exact"))                    # amendment B19: scenes whose stock / T2 shared-frame records are bit-identical (= the strict 248-scene list)
    one("S11_identity_roundoff_only_scenes", lambda r: str(r.get("identity_exact")).lower() == "false")
    kb, ks = R.scene_vec("BASE", "tot_k_ape")
    kf, _ = R.scene_vec("FROZEN1", "tot_k_ape")
    kok = [str(r.get("kcal_ok")) == "1" for r in R.scenes["BASE"]]
    ok = np.array(kok) & ~np.isnan(kb) & ~np.isnan(kf)
    if ok.any():
        rows["S7_kcal_all_kcal_ok_scenes"] = {"n_scenes": int(ok.sum()), "BASE": boot1(kb[ok], ks[ok], np.median, B), "FROZEN1": boot1(kf[ok], ks[ok], np.median, B), "paired": boot2(kf[ok], kb[ok], ks[ok], np.median, B)}
    return rows


def s9_report(main_dir: Path, s9_dir: Path, B: int) -> dict:
    """S9 (docs/CONFIRM_PREREG.md section 5): BASE on the scenes that are absent from the list ONLY because their T2 capture failed QA (run by `ARMSET=base`) against BASE on the listed scenes: median strict
    APE with its scene-clustered interval for each set and the difference of medians (excluded minus included) with an independent two-sample scene bootstrap (each set resampled by its own scenes)."""
    def load(d):
        rs = sorted([r for r in read_csv(Path(d) / "rows_items.csv") if r["arm"] == "BASE"], key=lambda r: (r["scene"], int(r["gid"])))
        return np.array([float(r["ape"]) for r in rs]), np.array([r["scene"] for r in rs], object)
    xi, si = load(main_dir)
    xe, se = load(s9_dir)
    gi, ge = _groups(si), _groups(se)
    rng = np.random.default_rng(0)
    d = np.empty(B)
    for k in range(B):
        a = xi[np.concatenate([gi[i] for i in rng.integers(0, len(gi), len(gi))])]
        b = xe[np.concatenate([ge[i] for i in rng.integers(0, len(ge), len(ge))])]
        d[k] = np.median(b) - np.median(a)
    return {"included": {"n_items": int(len(xi)), "n_scenes": len(gi), "median_ape": boot1(xi, si, np.median, B)}, "excluded_t2_failed": {"n_items": int(len(xe)), "n_scenes": len(ge), "median_ape": boot1(xe, se, np.median, B)},
            "difference_excluded_minus_included": {"point": float(np.median(xe) - np.median(xi)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5))}}


def variants_report(main_dir: Path, var_dirs: dict[str, Path], B: int) -> dict:
    """S1 / S2: for each sensor variant, BASE (stock scan) and FROZEN1 (T2 scan) on the scenes the variant root scored, the paired difference of medians, and the iphone_v2 numbers of the SAME scenes
    (from the main root's rows) next to them.  Rows are read from <dir>/rows_items.csv; nothing is re-run."""
    main_items = read_csv(Path(main_dir) / "rows_items.csv")
    out = {}
    for name, d in var_dirs.items():
        vit = read_csv(Path(d) / "rows_items.csv")
        scenes = sorted({r["scene"] for r in vit})
        res = {"n_scenes": len(scenes)}
        for tag, items in (("variant", vit), ("iphone_v2_same_scenes", [r for r in main_items if r["scene"] in set(scenes)])):
            arms = {}
            for arm in ("BASE", "FROZEN1"):
                rs = sorted([r for r in items if r["arm"] == arm], key=lambda r: (r["scene"], int(r["gid"])))
                arms[arm] = (np.array([float(r["ape"]) for r in rs]), np.array([r["scene"] for r in rs], object), [(r["scene"], int(r["gid"])) for r in rs])
            if arms["BASE"][2] != arms["FROZEN1"][2]:
                raise AssertionError(f"{name}/{tag}: BASE and FROZEN1 rows are not the same (scene, gid) set")
            x, sc, _ = arms["FROZEN1"]
            y, _, _ = arms["BASE"]
            res[tag] = {"n_items": int(len(x)), "BASE_median_ape": boot1(y, sc, np.median, B), "FROZEN1_median_ape": boot1(x, sc, np.median, B), "paired": boot2(x, y, sc, np.median, B)}
        out[name] = res
    return out


def stats_from_rows(items: list[dict], scenes: list[dict], B: int = B_DEFAULT) -> dict:
    R = Rows(items, scenes)
    ab = {a: absolute(R, a, B) for a in R.arms}
    ct = {}
    for cid, (b, a) in CONTRASTS.items():
        if b in R.arms and a in R.arms:
            ct[cid] = contrast(R, b, a, B)
    if all(x in R.arms for x in ("FROZEN1", "SEG", "CAP", "BASE")):               # C8: (FROZEN1 - SEG) - (CAP - BASE), exploratory interaction
        def per(a_, b_):
            x, sc = R.item_vec(a_, "ape")
            y, _ = R.item_vec(b_, "ape")
            return x, y, sc
        g = _groups(per("FROZEN1", "SEG")[2])
        f1, s0, _ = per("FROZEN1", "SEG")
        c0, b0, _ = per("CAP", "BASE")
        rng = np.random.default_rng(0)
        d = np.empty(B)
        for k in range(B):
            idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
            d[k] = (np.median(f1[idx]) - np.median(s0[idx])) - (np.median(c0[idx]) - np.median(b0[idx]))
        # FROZEN1 / SEG / CAP / BASE items share the same sorted (scene, gid) keys, so the rows align
        ct["C8"] = {"median_ape": {"point": float((np.median(f1) - np.median(s0)) - (np.median(c0) - np.median(b0))), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "n": int(len(f1))}}
    if "NAM8" in R.arms and "BASE" in R.arms:
        ct["C9"] = contrast(R, "NAM8", "BASE", B)                      # exploratory: NAM8 against BASE (shown in the 2 x 2 table)
    hyp = hypotheses(R, ct, ab)
    return {"B": B, "arms": R.arms, "absolute": ab, "contrasts": ct, "hypotheses": hyp, "sensitivity": sensitivity(R, B), "mismatches": MISMATCHES}


# ------------------------------------------------------------------------------------------------------------------------------ summary.md
def _ci(t, nd=1):
    return "n/a" if t is None or any(x != x for x in t) else f"{t[0]:.{nd}f} [{t[1]:.{nd}f}, {t[2]:.{nd}f}]"


def _d(d, nd=1):
    return "n/a" if not d or d.get("point") != d.get("point") else f"{d['point']:+.{nd}f} [{d['lo']:+.{nd}f}, {d['hi']:+.{nd}f}]"


def to_md(S: dict, title: str = "FROZEN-1 scoring") -> str:
    L = [f"# {title}", "", f"Bootstrap: scene-clustered, B = {S['B']}, seed 0 per statistic (docs/CONFIRM_PREREG.md 3.5). Arms: {', '.join(S['arms'])}.", ""]
    L += ["## Absolute estimates (3.6)", "",
          "| arm | scenes | items | median APE % | median signed % (found) | missed % (items) | APE<=10 % | p90 APE | per-scan vol APE | RNRI exact | RNRI price | name acc found (price) | per-plate kcal APE | per-plate kcal signed | extras / scene | extra vol share % | crashed |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in S["arms"]:
        x = S["absolute"][a]
        L.append(f"| {a} | {x['n_scenes']} | {x['n_items']} | {_ci(x['median_ape'])} | {_ci(x['median_signed_found'])} | {100 * x['missed_share_items']:.1f} | {100 * x['share_ape_le_10']:.0f} | {x['p90_ape']:.1f} | "
                 f"{_ci(x['per_scan_volume_ape'])} | {100 * x['rnri_exact'][0]:.1f} | {100 * x['rnri_price'][0]:.1f} [{100 * x['rnri_price'][1]:.1f}, {100 * x['rnri_price'][2]:.1f}] | {100 * x['name_acc_found_price'][0]:.1f} | "
                 f"{_ci(x['per_plate_kcal_ape'])} | {_ci(x['per_plate_kcal_signed'])} | {x['extras_per_scene']:.2f} | {100 * x['extra_volume_share_mean']:.1f} | {x['crashed_scenes']} |")
    L += ["", "## 2 x 2 (+ NAM8) against BASE: paired differences (arm minus BASE), scene-clustered 95 % CI", "",
          "| arm | capture | segmentation + naming | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |", "|---|---|---|---|---|---|---|---|"]
    for arm, cid, cap_, seg_ in (("BASE", None, "stock", "shipped"), ("CAP", "C2", "T2", "shipped"), ("SEG", "C3", "stock", "P8a + A1 + A5"), ("FROZEN1", "C1", "T2", "P8a + A1 + A5"), ("NAM8", None, "T2", "P8a + A1 + 8B names")):
        if arm == "BASE":
            x = S["absolute"].get("BASE")
            if x:
                L.append(f"| BASE | {cap_} | {seg_} | {_ci(x['median_ape'])} (abs.) | {_ci(x['median_signed_all'])} (abs.) | {100 * x['rnri_exact'][0]:.1f} (abs.) | {100 * x['rnri_price'][0]:.1f} (abs.) | {_ci(x['per_plate_kcal_ape'])} (abs.) |")
            continue
        c = S["contrasts"].get(cid or "C9")
        if c:
            pp = lambda d: "n/a" if d["point"] != d["point"] else f"{100 * d['point']:+.1f} [{100 * d['lo']:+.1f}, {100 * d['hi']:+.1f}]"      # noqa: E731
            L.append(f"| {arm} | {cap_} | {seg_} | {_d(c['median_ape'])} | {_d(c['median_signed_all'])} | {pp(c['rnri_exact'])} | {pp(c['rnri_price'])} | {_d(c['per_plate_kcal_ape'])} |")
    L += ["", "## Paired contrasts (arm of the claim minus comparator; negative APE = better; RNRI in rate points)", "",
          "| id | contrast | n items / scenes | median APE (points) | RNRI exact (pp) | RNRI price (pp) | per-scan volume APE | per-plate kcal APE | missed share (pp) | extras / scene |", "|---|---|---|---|---|---|---|---|---|---|"]
    for cid, (b, a) in CONTRASTS.items():
        if cid in S["contrasts"]:
            c = S["contrasts"][cid]
            pp = lambda d: "n/a" if d["point"] != d["point"] else f"{100 * d['point']:+.1f} [{100 * d['lo']:+.1f}, {100 * d['hi']:+.1f}]"      # noqa: E731
            L.append(f"| {cid} | {b} - {a} | {c['median_ape']['n']} / {c['median_ape'].get('n_scenes', '')} | {_d(c['median_ape'])} | {pp(c['rnri_exact'])} | {pp(c['rnri_price'])} | {_d(c['per_scan_volume_ape'])} | "
                     f"{_d(c['per_plate_kcal_ape'])} | {pp(c['missed_share_scene_mean'])} | {_d(c['extras_per_scene'], 2)} |")
    if "C8" in S["contrasts"]:
        L.append(f"| C8 | (FROZEN1 - SEG) - (CAP - BASE) | {S['contrasts']['C8']['median_ape']['n']} | {_d(S['contrasts']['C8']['median_ape'])} | | | | | | |")
    H = S["hypotheses"]
    L += ["", "## Hypotheses and labels (sections 4, 7)", "", f"N scenes = {H['n_scenes']}" + (" (UNDERPOWERED: N < 100)" if H["n_scenes"] < 100 else ""), "", "| id | label | estimate [95 % CI] | p (Holm-adjusted) |", "|---|---|---|---|"]
    for h in ("H1", "H2", "H3a", "H3b", "H4", "H5"):
        if h in H:
            x = H[h]
            if "point" in x and h in ("H3a", "H4"):
                est = f"{100 * x['point']:+.1f} [{100 * x['lo']:+.1f}, {100 * x['hi']:+.1f}] pp"
            else:
                est = _d(x) if "point" in x else (f"upper {x['upper']:+.2f}" if "upper" in x else "")
            L.append(f"| {h} | {x['label']} | {est} | {('%.3f (%.3f)' % (x['p'], x['p_holm'])) if 'p_holm' in x else ''} |")
    fam = []
    for h in ("H1", "H2", "H3a", "H4"):
        fc = H.get(h, {}).get("family_clustered")
        if fc:
            sc_ = 100 if h in ("H3a", "H4") else 1
            fam.append(f"{h} {sc_ * fc['point']:+.1f} [{sc_ * fc['lo']:+.1f}, {sc_ * fc['hi']:+.1f}]")
    if H.get("H3b", {}).get("upper_family_clustered") is not None:
        fam.append(f"H3b upper {H['H3b']['upper_family_clustered']:+.2f}")
    if fam:
        L += ["", "Family-clustered sensitivity intervals (appendix B (b); exploratory, they decide no label): " + "; ".join(fam)]
    L += ["", "Harm flags (7.3; criteria numbers that hold): " + "; ".join(f"{a}: {v['flags'] or 'none'}" for a, v in H.get("harm", {}).items()), "", f"Ships (7.4): **{H.get('ships')}**", ""]
    if S.get("sensitivity"):
        L += ["## Sensitivity rows (section 5; exploratory)", "", "| row | n | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |", "|---|---|---|---|---|"]
        for k, v in S["sensitivity"].items():
            if "n_items" in v and "paired" in v:
                L.append(f"| {k} | {v['n_items']} | {_ci(v['BASE_median_ape'])} | {_ci(v['FROZEN1_median_ape'])} | {_d(v['paired'])} |")
            elif "BASE" in v:
                L.append(f"| {k} | {v['n_scenes']} scenes | {_ci(v['BASE'])} | {_ci(v['FROZEN1'])} | {_d(v['paired'])} |")
    L += ["", "## Prereg mismatches", ""] + [f"* {m}" for m in S["mismatches"]]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------ hashing, gates, CLI
def hash_run_tree(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted((Path(root) / "runs").rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode())
            h.update(C.sha256_file(p).encode())
    return h.hexdigest()


REAL_T2 = {("20261017_212836_scan", "kiwi"): 98.8, ("20261017_212836_scan", "sweet potato"): 258.0, ("20261017_213105_scan", "kiwi"): 90.0, ("20261017_213105_scan", "sweet potato"): 248.7}
GATE_REF = {"GTM_T0": {"n": 66, "signed": 10.6, "ape": 13.6, "src": "results/surfbias/dev/budget.md plate row, rung B"},
            "GTM_T2": {"n": 66, "signed": 2.0, "ape": 11.3, "src": "results/lowring/dev/summary.md T2 / B (plates)"}}
GATE_LOWRING_TAG = {"GTM_T0": "T0", "GTM_T2": "T2"}


def gate_g1(root: Path) -> dict:
    """Stored real SAM 3 masks + oracle names (arm STM_R, run_meal defaults, all frames) against the raw volumes of docs/REAL_CHECK.md table T2, tolerance 0.5 mL."""
    got = {}
    d = root / "runs" / "STM_R"
    for f in sorted(d.rglob("*.json")) if d.exists() else []:
        if f.name.endswith(".lift.json"):
            continue
        j = json.loads(f.read_text())
        for it in j.get("items", []):
            got[(j.get("scene"), it["name"])] = float(it.get("volume_pipeline_ml", it["volume_ml"]))
    rows = [{"scan": k[0], "item": k[1], "ref_ml": v, "got_ml": got.get(k), "diff_ml": (None if got.get(k) is None else got[k] - v)} for k, v in REAL_T2.items()]
    return {"rows": rows, "tolerance_ml": 0.5, "pass": all(r["got_ml"] is not None and abs(r["diff_ml"]) <= 0.5 for r in rows)}


def gate_gt(items: list[dict], arm: str, lowring_out: Path | None) -> dict:
    """GT-mask arm vs the plate row it must reproduce: n items, median signed and median APE over ALL scored items (missed = -100 / 100, none expected with GT masks) to the one decimal printed in the
    reference, and the per-item volumes against the stored lowring rows (V = gt_ml + total_ml, max abs difference in mL)."""
    rows = [r for r in items if r["arm"] == arm]
    ref = GATE_REF[arm]
    out = {"arm": arm, "ref": ref, "n": len(rows)}
    if not rows:
        return {**out, "pass": False, "note": "no rows"}
    ape = np.array([float(r["ape"]) for r in rows])
    sgn = np.array([float(r["signed"]) for r in rows])
    out.update(median_signed=float(np.median(sgn)), median_ape=float(np.median(ape)), found=int(sum(int(r["found"]) for r in rows)))
    ok = len(rows) == ref["n"] and round(out["median_signed"], 1) == ref["signed"] and round(out["median_ape"], 1) == ref["ape"]
    if lowring_out is not None:
        tag = GATE_LOWRING_TAG[arm]
        diffs = []
        for sc in sorted({r["scene"] for r in rows}):
            f = Path(lowring_out) / tag / "B" / tag / f"{sc}.json"
            if not f.exists():
                continue
            lj = {int(i["id"]): i for i in json.loads(f.read_text()).get("items", [])}
            for r in rows:
                if r["scene"] == sc and int(r["gid"]) in lj:
                    diffs.append(float(r["V_hat"]) - (float(lj[int(r["gid"])]["gt_ml"]) + float(lj[int(r["gid"])]["total_ml"])))
        if diffs:
            out.update(items_compared=len(diffs), max_abs_item_diff_ml=float(np.max(np.abs(diffs))), median_abs_item_diff_ml=float(np.median(np.abs(diffs))))
    out["pass"] = bool(ok)
    return out


def real_table(root: Path, truth_json: Path, arms=("BASE", "FROZEN1")) -> tuple[str, dict]:
    """Real scans (report only; no GT points exist): the predicted items of each arm next to data/demo_truth.json.  Items are paired with the truth items by VOLUME RANK (smallest predicted volume
    with the smallest true volume, ...), never by name; surplus predicted items are listed as extras.  Kcal reference = the nutrition table's kcal per 100 g of the TRUE name x the weighed mass
    (docs/REAL_CHECK.md 3(g)); names are compared by `cropname_core.match_level` (exact / price)."""
    from foodscan.nutrition import local_per100g
    truth = json.loads(Path(truth_json).read_text())
    out_rows, md = [], ["| scan | arm | pred name | true name | name exact / price | volume mL (true) | err % | mass g (true) | err % | kcal (ref) | err % | kind | status |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for scan in sorted(k for k in truth if k != "note"):
        tr = sorted(truth[scan].items(), key=lambda kv: kv[1]["volume_ml"])
        tkcal = {n: (local_per100g(n) or {}).get("kcal", float("nan")) * t["mass_g"] / 100.0 for n, t in tr}
        for arm in arms:
            fs = list((Path(root) / "runs" / arm).rglob(f"{scan}.json"))
            if not fs:
                md.append(f"| {scan} | {arm} | (no run) | | | | | | | | | | missing |")
                continue
            j = json.loads(fs[0].read_text())
            its = sorted([i for i in j.get("items", [])], key=lambda i: float(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0.0))
            for k, it in enumerate(its):
                v, m, kc = float(it.get("volume_pipeline_ml", it.get("volume_ml")) or 0.0), it.get("mass_g"), it.get("kcal")
                if k < len(tr):
                    tn, t = tr[k]
                    lv = CC.match_level(it.get("name"), tn)
                    row = {"scan": scan, "arm": arm, "pred": it.get("name"), "true": tn, "exact": lv["exact"], "price": lv["price"], "vol": v, "vol_true": t["volume_ml"], "mass": m, "mass_true": t["mass_g"],
                           "kcal": kc, "kcal_ref": tkcal[tn]}
                    pe = lambda a, b: "n/a" if a is None or b != b else f"{100 * (a / b - 1):+.1f}"      # noqa: E731
                    md.append(f"| {scan[:15]} | {arm} | {it.get('name')} | {tn} | {int(lv['exact'])} / {int(lv['price'])} | {v:.1f} ({t['volume_ml']}) | {pe(v, t['volume_ml'])} | "
                              f"{(m or 0):.1f} ({t['mass_g']}) | {pe(m, t['mass_g'])} | {(kc or 0):.1f} ({tkcal[tn]:.1f}) | {pe(kc, tkcal[tn])} | {it.get('kind')} | {j.get('status')} |")
                else:
                    row = {"scan": scan, "arm": arm, "pred": it.get("name"), "true": None, "vol": v, "mass": m, "kcal": kc}
                    md.append(f"| {scan[:15]} | {arm} | {it.get('name')} (extra) | - | | {v:.1f} | | {(m or 0):.1f} | | {(kc or 0):.1f} | | {it.get('kind')} | {j.get('status')} |")
                out_rows.append(row)
            tot = (j.get("totals") or {}).get("kcal")
            md.append(f"| {scan[:15]} | {arm} | TOTAL kcal | | | | | | | {(tot or 0):.1f} ({sum(tkcal.values()):.1f}) | {('%+.1f' % (100 * (tot / sum(tkcal.values()) - 1))) if tot else 'n/a'} | | |")
    return "\n".join(md) + "\n", {"rows": out_rows}


def seal_problems(seal_path: Path, root: Path, meta_path: Path | None, lists: dict, variant: str | None, root_name: str | None = None) -> list[str]:
    """Why the scorer must refuse (empty = the run is the sealed one): files hash differently from the seal, metadata missing / different, the root's lists are not the sealed lists."""
    from eval import frozen_seal as FSEAL
    seal = json.loads(Path(seal_path).read_text())
    probs = list(FSEAL.file_problems(seal, C.ROOT))
    if meta_path is None:
        probs.append("--meta is required with --seal")
    elif FSEAL.sha256_file(meta_path) != seal["meta_sha256"]:
        probs.append("META.json does not hash to the sealed meta_sha256")
    name = root_name or ("main" if variant in (None, "iphone_v2") else variant)
    h = seal["lists"].get(name)
    if h is None:
        probs.append(f"the seal has no list for root {name!r}")
    else:
        for cap in ("T0", "T2"):
            f = Path(root) / "lists" / f"{cap}.txt"
            if FSEAL.sha256_file(f) != h[cap]:
                probs.append(f"{f} does not hash to the sealed list {name}/{cap}")
    ids = set(lists["T0"])
    if name == "main" and ids != set(seal["scene_ids"]):
        probs.append("the scenes of the main root are not the sealed scene list")
    if name == "e2only":
        if not ids <= set(seal.get("e2only_ids", [])):
            probs.append("the e2only root holds scenes that are not in the sealed e2only list")
    elif name != "main" and not ids <= set(seal["scene_ids"]):
        probs.append("a variant root holds scenes that are not in the sealed list")
    return probs


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["all", "rows", "stats", "gates", "hash-rows", "dev-meta", "real-table", "variants", "s9"])
    ap.add_argument("--s9", type=Path, default=None, help="s9: scoring dir of the BASE-only run on the scenes absent for a T2 failure (--main = the main scoring dir)")
    ap.add_argument("--seal", type=Path, default=None, help="all / rows: SEAL.json of the sealed run: re-verify it, require --meta and every arm, write rows.sha256 first (docs/CONFIRM_PREREG.md 3.7 item 5, 8.2 steps 4-5)")
    ap.add_argument("--root-name", default=None, help="all / rows with --seal: which sealed list this root is (main | v3b_nom | v3b_high | e2only); default derived from --variant")
    ap.add_argument("--variant", default=None, help="all / rows: sensor tag written to every row (iphone_v2 | v3b_nom | v3b_high); default: the metadata's own value")
    ap.add_argument("--main", type=Path, default=None, help="variants: scoring dir of the main root")
    ap.add_argument("--variants", default=None, help="variants: name=dir,name=dir")
    ap.add_argument("--truth", type=Path, default=None, help="real-table: data/demo_truth.json")
    ap.add_argument("--root", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--rows", type=Path, help="stats: directory with rows_items.csv and rows_scenes.csv")
    ap.add_argument("--arms", default=None)
    ap.add_argument("--meta", type=Path, default=None)
    ap.add_argument("--boot", type=int, default=B_DEFAULT)
    ap.add_argument("--verify-rows", type=Path, default=None, help="rows.sha256 written at sealing: the run tree must hash to it")
    ap.add_argument("--lowring-items", type=Path, default=None)
    ap.add_argument("--lowring-out", type=Path, default=None, help="gates: the lowring volume outputs ($S/lowring/out) to compare per-item volumes with")
    ap.add_argument("--title", default="FROZEN-1 scoring")
    a = ap.parse_args(argv)
    if a.cmd == "dev-meta":
        a.out.write_text(json.dumps(dev_meta(a.lowring_items), indent=1))
        return
    if a.cmd == "real-table":
        md, js = real_table(a.root, a.truth, tuple((a.arms or "BASE,FROZEN1").split(",")))
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "real_table.md").write_text(md)
        (a.out / "real_table.json").write_text(json.dumps(js, indent=1, default=float))
        print(md)
        return
    if a.cmd == "hash-rows":
        print(hash_run_tree(a.root))
        return
    if a.cmd == "s9":
        R9 = s9_report(a.main, a.s9, a.boot)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "s9.json").write_text(json.dumps(R9, indent=1, default=float))
        L = ["# S9: selection check for the T2 requirement (docs/CONFIRM_PREREG.md section 5; exploratory)", "", "| set | scenes | items | BASE median APE |", "|---|---|---|---|"]
        for k in ("included", "excluded_t2_failed"):
            L.append(f"| {k} | {R9[k]['n_scenes']} | {R9[k]['n_items']} | {_ci(R9[k]['median_ape'])} |")
        L += ["", f"excluded minus included: {_d(R9['difference_excluded_minus_included'])}"]
        (a.out / "s9.md").write_text("\n".join(L) + "\n")
        print("\n".join(L))
        return
    if a.cmd == "variants":
        vd = {kv.split("=")[0]: Path(kv.split("=")[1]) for kv in a.variants.split(",")}
        V = variants_report(a.main, vd, a.boot)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "variants.json").write_text(json.dumps(V, indent=1, default=float))
        L = ["# S1 / S2: sensor variants (docs/CONFIRM_PREREG.md section 5; exploratory)", "", "| variant | scenes | basis | items | BASE median APE | FROZEN1 median APE | paired FROZEN1 - BASE |", "|---|---|---|---|---|---|---|"]
        for name, v in V.items():
            for tag in ("variant", "iphone_v2_same_scenes"):
                x = v[tag]
                L.append(f"| {name} | {v['n_scenes']} | {tag} | {x['n_items']} | {_ci(x['BASE_median_ape'])} | {_ci(x['FROZEN1_median_ape'])} | {_d(x['paired'])} |")
        (a.out / "variants.md").write_text("\n".join(L) + "\n")
        print("\n".join(L))
        return
    if a.cmd == "gates":
        g = {"g1": gate_g1(a.root / "real") if (a.root / "real").exists() else gate_g1(a.root)}
        dev = a.root / "dev" if (a.root / "dev" / "lists").exists() else a.root
        lists = {c: read_list(dev / "lists" / f"{c}.txt") for c in ("T0", "T2")}
        meta = json.loads(a.meta.read_text()) if a.meta else {}
        arms = [x for x in ("GTM_T0", "GTM_T2") if (dev / "runs" / x).exists()]
        work = Path(tempfile.mkdtemp(prefix="frzgate_"))
        try:
            items, scenes, crash = build_rows(dev, arms, lists, meta, work)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        for name, arm in (("g2", "GTM_T0"), ("g3", "GTM_T2")):
            g[name] = gate_gt(items, arm, a.lowring_out)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "gates.json").write_text(json.dumps(g, indent=1, default=float))
        write_csv(a.out / "gate_items.csv", ITEM_FIELDS, items)
        print(json.dumps(g, indent=1, default=float))
        return
    if a.cmd in ("all", "rows"):
        lists = {c: read_list(a.root / "lists" / f"{c}.txt") for c in ("T0", "T2")}
        meta = json.loads(a.meta.read_text()) if a.meta else {}
        want = a.arms.split(",") if a.arms else [*C.ARMS, *C.DIAG_ARMS]
        if a.seal is not None:                                           # the sealed run: refuse unless the seal, the metadata, the lists and the arm set are the sealed ones
            probs = seal_problems(a.seal, a.root, a.meta, lists, a.variant, a.root_name)
            probs += [f"arm {x}: no runs directory (a whole arm absent is an infrastructure failure to be re-run and logged, not a scoring choice)" for x in want if not (a.root / "runs" / x).exists()]
            if probs:
                sys.exit("REFUSED (nothing scored, nothing printed): " + "; ".join(probs))
            (a.out).mkdir(parents=True, exist_ok=True)
            (a.out / "rows.sha256").write_text(hash_run_tree(a.root) + "  runs/\n")      # 8.2 step 4, before the first row is read
        if a.verify_rows is not None and hash_run_tree(a.root) != a.verify_rows.read_text().split()[0]:
            sys.exit("REFUSED: the run tree does not hash to the sealed rows.sha256")
        arms = [x for x in want if (a.root / "runs" / x).exists()]
        if len(arms) < len(want):
            print("WARNING: arms without a runs directory are not scored:", sorted(set(want) - set(arms)), flush=True)

        work = Path(tempfile.mkdtemp(prefix="frzscore_"))
        try:
            items, scenes, crash = build_rows(a.root, arms, lists, meta, work, variant=a.variant)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        write_csv(a.out / "rows_items.csv", ITEM_FIELDS, items)
        write_csv(a.out / "rows_scenes.csv", SCENE_FIELDS, scenes)
        write_csv(a.out / "crash_rows.csv", ["arm", "scene", "status", "failure_reason", "log"], crash)
        print(f"rows: {len(items)} item rows, {len(scenes)} scene rows, {len(crash)} crash rows -> {a.out}")
        if a.cmd == "rows":
            return
        rows_dir = a.out
    else:
        rows_dir = a.rows
    items, scenes = read_csv(rows_dir / "rows_items.csv"), read_csv(rows_dir / "rows_scenes.csv")
    S = stats_from_rows(items, scenes, a.boot)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "summary.json").write_text(json.dumps(S, indent=1, default=float))
    (a.out / "summary.md").write_text(to_md(S, a.title))
    print((a.out / "summary.md").read_text())


if __name__ == "__main__":
    main()
