"""corrfit stage 1: the adopted volume stage (learned correction OFF) on nightgen scenes with GT instance masks and oracle names -> one per-item feature file per scene.

    python -m eval.corrfit_run [SCENE ...] --out DIR [--list FILE] [--manifest M] [--split-json J] [--scans-root R]
        [--poses pipeline|gt] [--depth pipeline|clean] [--dish adopted|<eval.dishfit_arms.make_arm name>] [--claim] [--deadline-min N] [--retry-errors]

Reuses `eval.volseg_run.run_one` (masks=gt: GT instance masks, item id = GT id, merge none; names = the oracle names of gt/masks/instances.json; learned correction OFF, so
`volume_ml` is the uncorrected pipeline volume) and `synth_learn.rm_features.item_table` / `synth_learn.rm_match.match_scene(identity=True)`; no scorer of its own.
Rung (docs/VOLUME_ORACLE_LABELS.md): poses pipeline + depth pipeline = B (shipped sensing), poses gt = P (GT poses, pose refinement off), depth clean = N (noise-free depth, carve
forced), both = NP.  --dish adopted = the stock dish surface; any other value is a `dishfit_arms.make_arm` name handed over through run_meal's python-only dish_fn hook.

Output OUT/<tag>/<scene>.json, tag = p<poses>_d<depth>_<dish>:  {scene meta, "rows": [per-item rows], "scene_row": {...}}.  Item row:
  scene split recipe item_id name rm_kind category family mesh mesh_split shape_kind dish true_vol_ml geom_vol_ml y y_unclipped n_gt gt_ids gt_names touch asset container scored n_kept gate
  f {119 frozen stack_sam_v2 item features, F_COLS order}, x {every other numeric item_table column}.
Item -> instance matching: `gt_match.items[id]` of rm_match.match_scene(identity=True): with GT masks the lift label IS the GT id; a kept item owns the scored GT items whose (merge-mapped)
label it carries, true_vol_ml = sum of their GT volumes (n_gt = how many, gt_ids / gt_names list them).  n_gt = 0 -> orphan (y = NaN).  category / family / shape_kind come from the
mesh of the first owned GT item through the nightgen manifest items (id -> mesh) and SPLIT.json meshes.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
import traceback
from pathlib import Path

import numpy as np

CLIP = 3.0                                   # rm_model.CLIP (the stack's training target is clipped to +-3)
FLOOR_ML = 1.0                               # rm_features.FLOOR_ML
GATE_MIN_ITEMS = 2                           # volmodel_data.GATE_MIN_ITEMS
V2_PREFIXES = ("s95", "s96", "s97")          # recipe v2 (simv2) scenes; s91 / s92 / s93 = recipe v1
P_ROOT = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36"
S_ROOT = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
DEF_MANIFEST = f"{P_ROOT}/nightgen/manifest.jsonl"
DEF_SPLIT = f"{P_ROOT}/nightgen/SPLIT.json"
DEF_SCANS = f"{S_ROOT}/nightgen/gen/scans"

# the 119 item columns of results/plated_volume/frozen/stack_sam_v2.pkl (models["item"].cols, in order); test_corrfit_run checks them against the pickle
F_COLS = (
    'mask_score', 'label_margin', 'agree_fraction', 'n_points', 'crop_faces', 'crop_label_faces', 'sl_dish_dz_mm', 'volume_envelope_ml', 'volume_ml',
    'envelope_ratio', 'volume_solid_est_ml', 'footprint_cm2', 'height_mm', 'height_max_mm', 'volume_carved_ml', 'mass_volume_ml', 'carve_raw_ml',
    'carve_interface_cm2', 'hf_V_ml', 'hf_fU_tot', 'hf_fU_b1', 'hf_fU_b2', 'hf_fU_b3', 'hf_G_ml', 'hf_fG', 'hf_au_frac', 'hf_area_cm2',
    'hf_au_side_cm2', 'hf_au_up_cm2', 'hf_au_dn_cm2', 'hf_fU_low', 'hf_elev_lo', 'hf_elev_hi', 'hf_height_cm', 'hf_footprint_cm2', 'hf_aspect',
    'hf_contact_ratio', 'hf_fullness', 'hf_convexity', 'hf_size_cm', 'hf_s_over_v_cm', 'carve_model_ml', 'hidden_ml', 'fill_ratio', 's_n_dropped',
    's_n_items', 's_carve_used', 's_carve_sigma_mm', 's_carve_margin_mm', 's_view_step_deg', 's_view_frac_conf_ge2', 's_view_frac_conf_ge1',
    's_plane_gravity_fallback', 's_plane_tilt_deg', 's_plane_level_w', 's_plane_n_inliers', 's_rf_hold_rms0_mm', 's_rf_hold_rms1_mm',
    's_rf_hold_obj_rms0_mm', 's_rf_hold_obj_rms1_mm', 's_rf_gain_all', 's_rf_gain_obj', 's_rf_n_obj_hold', 's_rf_move_mm_med', 's_rf_move_mm_max',
    's_rf_rot_deg_max', 's_rf_gauge_rot_deg', 's_rf_gauge_shift_mm', 's_rf_move_rel_mm_med', 's_rf_move_rel_mm_max', 's_rf_rot_rel_deg_max',
    's_rf_sigma_hat_mm', 's_rf_accepted', 's_ds_deg', 's_ds_scale_mm', 's_ds_n_kept', 's_ds_n_band', 's_ds_h_med_mm', 's_ds_ok', 's_ds_rev',
    's_ds_fallback', 's_lift_agree_fraction', 's_mev_support_local', 'x_lift_pts', 'x_nv_mean', 'x_nv_ge3_frac', 'x_contact_frac', 'x_n_nbr',
    'x_nbr_vol_ml', 'x_nbr_height_max_mm', 'x_h_minus_nbr_mm', 'x_ctr_dist_mm', 'x_ext_mm', 'x_scene_vol_ml', 'x_vol_share', 'x_vol_rank',
    'x_n_same_name', 'd_hidden_frac', 'd_carve_over_env', 'd_fill', 'd_mean_h_mm', 'd_peak_ratio', 'log_v_pipe', 'kind_pieces', 'kind_pile',
    'kind_single', 'kind_solid', 'kind_puree', 'kind_liquid', 'kind_topping', 'kind_leaf', 's_ds_rim_h_mm', 's_ds_rim_r_mm', 's_ds_q',
    's_ds_floor_mm', 's_ds_n_wall', 's_ds_n_rim', 's_ds_circle_mad_mm', 's_ds_food_edge_r_mm'
)


# ------------------------------------------------------------------ metadata
def recipe_of(scene: str, row: dict | None = None) -> str:
    if row and row.get("recipe"):
        return str(row["recipe"])
    return "v2" if scene.startswith(V2_PREFIXES) else "v1"


def load_manifest(path) -> dict:
    """{scene: last accepted manifest row} (a retried scene has several rows; the accepted one wins)."""
    out: dict = {}
    for ln in Path(path).read_text().splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if r.get("status") == "accepted":
            out[r["scene"]] = r
    return out


def load_split(path) -> dict:
    """{mesh id: {category, family, shape_kind, split}}; family = first category of the merged-family list the category belongs to (else the category)."""
    j = json.loads(Path(path).read_text())
    fam = {}
    for grp in j.get("families", []):
        for c in grp:
            fam[c] = grp[0]
    return {m["id"]: {"category": m["category"], "family": fam.get(m["category"], m["category"]), "shape_kind": m.get("shape_kind", ""), "split": m.get("split", "")}
            for m in j.get("meshes", [])}


def rung_of(poses: str, depth: str) -> str:
    assert poses in ("pipeline", "gt") and depth in ("pipeline", "clean"), (poses, depth)
    r = ("N" if depth == "clean" else "") + ("P" if poses == "gt" else "")
    return r or "B"


def tag_of(poses: str, depth: str, dish: str, masks: str = "gt") -> str:
    return f"p{poses}_d{depth}_{dish}" + ("" if masks == "gt" else f"_m{masks}")


def _nan_none(v):
    if isinstance(v, (float, np.floating)) and not math.isfinite(float(v)):
        return None
    if isinstance(v, (np.floating, np.integer)):
        return v.item()
    return v


def _jd(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    return str(o)


# ------------------------------------------------------------------ pure table builder (testable without the pipeline)
def build_rows(result: dict, scene: str, meta: dict, split_tab: dict) -> tuple[list[dict], dict]:
    """result = run_meal-style dict with items, extras (int-able keys) and gt_match; meta = {split, recipe, dish, mesh_of: {gt id: mesh}} -> (item rows, scene row)."""
    from synth_learn import rm_features as F
    extras = {int(k): v for k, v in (result.get("extras") or {}).items()}
    gm = result.get("gt_match") or {"items": {}, "gt_items": [], "unmatched": [], "scored_total_ml": float("nan")}
    gmi = {int(k): v for k, v in (gm.get("items") or {}).items()}
    tab = F.item_table(result, extras, scene=scene)
    rows: list[dict] = []
    n_kept = int(len(tab))
    extra_cols = [c for c in tab.columns if c not in F_COLS and c not in ("scene", "item_id", "name", "kind") and tab[c].dtype.kind in "fiub"]
    for _, r in tab.iterrows():
        iid = int(r["item_id"])
        m = gmi.get(iid, {})
        n_gt = int(m.get("n_gt", 0))
        true = float(m.get("target_ml", 0.0)) if n_gt >= 1 else float("nan")
        geom = float(r["v_pipe"])
        scored = bool(n_gt >= 1 and true > FLOOR_ML)
        y_un = math.log(true) - math.log(max(geom, FLOOR_ML)) if scored else float("nan")
        gt_ids = [int(g) for g in m.get("gt_ids", [])]
        mesh = meta.get("mesh_of", {}).get(gt_ids[0]) if gt_ids else None
        sp = split_tab.get(mesh, {}) if mesh else {}
        rows.append({
            "scene": scene, "split": meta.get("split", ""), "recipe": meta.get("recipe", ""), "item_id": iid, "name": str(r["name"]), "rm_kind": str(r["kind"]),
            "category": sp.get("category", ""), "family": sp.get("family", ""), "mesh": mesh or "", "mesh_split": sp.get("split", ""), "shape_kind": sp.get("shape_kind", ""),
            "dish": meta.get("dish") or gm.get("container") or "", "true_vol_ml": true, "geom_vol_ml": geom, "y": float(np.clip(y_un, -CLIP, CLIP)) if scored else float("nan"),
            "y_unclipped": y_un, "n_gt": n_gt, "gt_ids": gt_ids, "gt_names": list(m.get("gt_names", [])), "touch": float(m.get("touch", float("nan"))),
            "asset": str(m.get("asset", "")), "container": gm.get("container") or meta.get("dish") or "", "scored": scored, "n_kept": n_kept, "gate": bool(n_kept >= GATE_MIN_ITEMS),
            "f": {c: _nan_none(float(r[c])) if c in tab.columns and r[c] == r[c] else None for c in F_COLS},
            "x": {c: _nan_none(float(r[c])) for c in extra_cols if r[c] == r[c]},
        })
    unm = list(gm.get("unmatched", []))
    srow = {"scene": scene, "split": meta.get("split", ""), "recipe": meta.get("recipe", ""), "dish": meta.get("dish") or gm.get("container") or "", "layout": meta.get("layout", ""),
            "stratum": meta.get("stratum", ""), "n_items_kept": n_kept, "n_scored_rows": sum(1 for x in rows if x["scored"]), "n_gt_items": len(gm.get("gt_items", [])),
            "n_gt_scored": sum(1 for g in gm.get("gt_items", []) if g.get("scored")), "n_unmatched": len(unm), "unmatched_gt_ids": unm,
            "gt_total_ml": float(gm.get("scored_total_ml", float("nan"))), "geom_total_ml": float(sum(x["geom_vol_ml"] for x in rows)),
            "true_owned_ml": float(sum(x["true_vol_ml"] for x in rows if x["scored"])), "n_orphans": sum(1 for x in rows if x["n_gt"] == 0),
            "n_dropped": len(result.get("dropped_items") or []), "n_missing_feats": int(sum(1 for c in F_COLS if c not in tab.columns)),
            "seconds": result.get("seconds"), "pipeline_version": result.get("pipeline_version"), "frames": result.get("frames")}
    return rows, srow


# ------------------------------------------------------------------ one scene
def resolve_scan(scene: str, mrow: dict | None, scans_root) -> Path:
    if mrow:
        p = ((mrow.get("paths") or {}).get("lidar"))
        if p and Path(p).exists():
            return Path(p)
    return Path(scans_root) / scene


def scene_meta(scene: str, mrow: dict | None) -> dict:
    mrow = mrow or {}
    return {"split": mrow.get("split", ""), "recipe": recipe_of(scene, mrow), "dish": (mrow.get("container") or {}).get("kind", ""), "layout": mrow.get("layout", ""),
            "stratum": mrow.get("stratum", ""), "mesh_of": {int(i["id"]): i.get("mesh", "") for i in mrow.get("items", [])}}


def fingerprint_ok(pv) -> bool:
    from synth_learn import rm_features as F
    return bool(pv) and (pv == F.PLATED_STACK_V2_FP or pv in F.FINGERPRINT_ALIASES.get(F.PLATED_STACK_V2_FP, {}))


def run_scene(scene: str, out_dir, manifest: dict, split_tab: dict, scans_root, poses: str = "pipeline", depth: str = "pipeline", dish: str = "adopted", scan_dir=None, masks: str = "gt", dump=None, sset=None) -> dict:
    """Run one scene, write OUT/<tag>/<scene>.json (also on failure: {'error': ...}); returns the written dict."""
    out_dir = Path(out_dir)
    tag = tag_of(poses, depth, dish, masks)
    f = out_dir / tag / f"{scene}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    mrow = manifest.get(scene)
    meta = scene_meta(scene, mrow)
    if scan_dir:
        meta["split"] = "ext"
    sd = Path(scan_dir) if scan_dir else resolve_scan(scene, mrow, scans_root)
    res: dict
    try:
        if masks == "gt" and (not (sd / "gt/masks/instances.json").exists() or not any((sd / "gt/masks").glob("*.png"))):
            raise FileNotFoundError(f"no GT masks under {sd}/gt/masks")
        from eval.volseg_run import run_one
        rec: dict = {}
        kw: dict = {}
        if dish != "adopted":
            from eval.dishfit_arms import make_arm
            kw["dish_fn"] = make_arm(dish, rec)
        (out_dir / "_work" / tag / rung_of(poses, depth) / (sset or meta["split"] or "nightgen")).mkdir(parents=True, exist_ok=True)
        r = run_one(sd, sset or meta["split"] or "nightgen", rung_of(poses, depth), masks, Path(dump) if dump else None, out_dir / "_work", tag, kw, None, None, "sam", 3.0)
        r.pop("kw", None)
        rows, srow = build_rows(r, scene, meta, split_tab)
        srow.update(poses=poses, depth=depth, dish_arm=dish, rung=rung_of(poses, depth), scan_dir=str(sd), fingerprint_ok=fingerprint_ok(r.get("pipeline_version")),
                    dish_info=rec.get("arm_info"), dish_surface_status=((r.get("support") or {}).get("dish_surface") or {}).get("status"))
        res = {"scene": scene, "tag": tag, "scene_row": srow, "rows": rows}
    except Exception as e:                                                                    # noqa: BLE001
        res = {"scene": scene, "tag": tag, "error": repr(e), "tb": traceback.format_exc()[-1500:], "scene_row": {"scene": scene, **{k: v for k, v in meta.items() if k != "mesh_of"}}}
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, default=_jd))
    os.replace(tmp, f)
    return res


def done(out_dir, tag: str, scene: str, retry_errors: bool = False) -> bool:
    f = Path(out_dir) / tag / f"{scene}.json"
    if not f.exists():
        return False
    return retry_errors is False or "error" not in json.loads(f.read_text())


def claim(out_dir, tag: str, scene: str) -> bool:
    """Atomic work-stealing claim (mkdir); False when another worker holds it."""
    try:
        (Path(out_dir) / "claims" / tag / scene).mkdir(parents=True)
        return True
    except FileExistsError:
        return False


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--list", type=Path, help="file with one scene id per line (first column if tab separated)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--manifest", default=DEF_MANIFEST)
    ap.add_argument("--split-json", default=DEF_SPLIT)
    ap.add_argument("--scans-root", default=DEF_SCANS)
    ap.add_argument("--poses", default="pipeline", choices=["pipeline", "gt"])
    ap.add_argument("--depth", default="pipeline", choices=["pipeline", "clean"])
    ap.add_argument("--dish", default="adopted")
    ap.add_argument("--paths", action="store_true", help="--list is '<set>\\t<scan dir>' (external scenes, e.g. segbench DEV/TEST): not required to be in the manifest, split='ext'")
    ap.add_argument("--masks", default="gt", choices=["gt", "sam"], help="sam: replay SAM dump (needs --dump <root>/<set>/<scene>.npz and --paths with '<set>\\t<scan dir>' lines); tag gets _msam")
    ap.add_argument("--dump", default=None)
    ap.add_argument("--claim", action="store_true", help="work stealing between array tasks (mkdir claim per scene)")
    ap.add_argument("--retry-errors", action="store_true", help="re-run scenes whose existing output is an error")
    ap.add_argument("--deadline-min", type=float, default=None)
    ap.add_argument("--shuffle-seed", type=int, default=None)
    a = ap.parse_args(argv)
    scenes = list(a.scenes)
    ext: dict = {}
    ssets: dict = {}
    if a.list and a.paths:
        for ln in a.list.read_text().splitlines():
            if ln.strip():
                p = ln.split("\t")[-1].strip()
                ext[Path(p).name] = p
                ssets[Path(p).name] = ln.split("\t")[0].strip()
        scenes += list(ext)
    elif a.list:
        scenes += [ln.split("\t")[0].strip() for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.shuffle_seed is not None:
        np.random.default_rng(a.shuffle_seed).shuffle(scenes)
    manifest, split_tab = load_manifest(a.manifest), load_split(a.split_json)
    tag, t0 = tag_of(a.poses, a.depth, a.dish, a.masks), time.time()
    for sc in scenes:
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached, stopping", flush=True)
            break
        if sc not in manifest and sc not in ext:
            print(sc, "not an accepted scene in the manifest: skipped", flush=True)
            continue
        if done(a.out, tag, sc, a.retry_errors):
            continue
        if a.claim and not claim(a.out, tag, sc):
            continue
        t = time.time()
        res = run_scene(sc, a.out, manifest, split_tab, a.scans_root, a.poses, a.depth, a.dish, ext.get(sc), a.masks, a.dump, ssets.get(sc))
        print(sc, tag, "ERROR " + res["error"] if "error" in res else f"ok {time.time() - t:.0f}s rows={len(res['rows'])} scored={res['scene_row']['n_scored_rows']}", flush=True)


if __name__ == "__main__":
    main()
