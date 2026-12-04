"""GT-free A1 (docs/HEATMAP_CONSENSUS.md Part A): the heatmap evidence field of a SAM 3 dump and the count-constrained assignment of a NAME SET to the kept instances.

The study code (`eval.heat_field.run_scene`, `eval.heat_name.load_scene`) takes the names / counts from a GT manifest and the kept items from a run JSON with `gt_match`; this module feeds the SAME
functions (`heat_field.load_cloud`, `evidence`, `Dump`, `heat_core.EvidenceAcc`, `heat_name.evidence_matrix`, `heat_name.solve`) from what the automatic chain has: the name list and its counts come from
the namer (A5), the instances from the lift of the run.  Nothing here reads gt/.  The region carves of `run_scene` (H2 / H3 / H6 inputs) are not needed by A1 and are skipped; the posterior and the
assignment depend only on the keys written below (xyz, roi_idx, nviews, ev, prompts, names, counts, rgb), exactly as in `heat_field.run_scene`.

    A1 = assign_names(sd, dump_path, items, lift_path, names, counts, cfg=frozen A1)  ->  ({item id: [(name, fraction)] | None}, info)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eval import frozen_config as C

ARKIT_UP = np.array([0.0, 1.0, 0.0])


def build_field(sd: Path, dump_path: Path, lift_path: Path, names: list[str], counts: list[int], cache: Path, cfg: dict | None = None) -> tuple[dict, np.ndarray, dict]:
    """(Z, lab_roi, info): the heat.npz-equivalent dict of one scene and the lift label of every ROI point.  `names` are normalised (frozen_config.norm_name) and are prompts of the dump."""
    from eval import heat_core as H
    from eval import heat_field as HF
    cfg = {**C.HEAT_CFG, **(cfg or {})}
    scan, pts, nrm, rgb, vp = HF.load_cloud(sd, cache, bool(cfg["pose_refine"]))
    lz = np.load(lift_path, allow_pickle=True)
    dev = float(np.abs(lz["xyz"].astype(np.float64) - pts).max()) if len(lz["xyz"]) == len(pts) else float("inf")
    info = {"n_pts": int(len(pts)), "cloud_lift_len": int(len(lz["xyz"])), "cloud_max_dev_m": dev}
    if np.isfinite(dev) and dev < 1e-3:
        lab0 = lz["lift_label"].astype(np.int32)
    else:                                                                       # cloud differs: carry the lift labels over by nearest neighbour (as heat_field.run_scene)
        from scipy.spatial import cKDTree
        d, j = cKDTree(lz["xyz"].astype(np.float64)).query(pts)
        lab0 = np.where(d < 0.003, lz["lift_label"][j], 0).astype(np.int32)
        info["lab0_map"] = "nn"
    from foodscan.volume import fit_support_plane_info
    plane, _ = fit_support_plane_info(pts, up_hint=ARKIT_UP)
    fg0 = (lab0 > 0) & (lab0 < 252)
    uv_all = plane.project_2d(pts)
    centre = np.median(uv_all[fg0], 0) if fg0.any() else np.median(uv_all, 0)
    hh = plane.height(pts)
    roi = (np.linalg.norm(uv_all - centre, axis=1) < cfg["roi_r"]) & (hh > cfg["h_lo"]) & (hh < cfg["h_hi"])
    roi_idx = np.nonzero(roi)[0]
    dump = HF.Dump(Path(dump_path))
    acc = HF.evidence(scan, pts[roi_idx], nrm[roi_idx], dump, sd, cfg)
    ev = acc.mean()
    Z = {"xyz": pts[roi_idx].astype(np.float32), "roi_idx": roi_idx.astype(np.int64), "rgb": rgb[roi_idx], "nviews": acc.nv, "ev": ev.astype(np.float16),
         "prompts": list(dump.prompts), "names": list(names), "counts": [int(c) for c in counts]}
    info.update(n_roi=int(len(roi_idx)), prompts_missing=[n for n in names if n not in dump.pi])
    _ = H  # (heat_core is what HF.evidence / the posterior use; imported for the reader)
    return Z, lab0[roi_idx], info


def make_scene(Z: dict, lab_roi: np.ndarray, items: list[dict], scene: str) -> "object":
    """heat_name.SceneData without any GT: the kept items of the run (id, pipeline volume, envelope for the mass rule, footprint, height, own name) and the lift labels of the ROI points."""
    from eval import heat_name as HN
    sd = HN.SceneData()
    sd.scene, sd.key, sd.Z = scene, f"frozen:{scene}", Z
    sd.names = [HN.norm(n) for n in Z["names"]]
    sd.counts = [int(c) for c in Z["counts"]]
    for it in items:
        i = int(it["id"])
        v = it.get("volume_pipeline_ml") if it.get("volume_pipeline_ml") is not None else it.get("volume_ml")
        if v is None:
            continue
        sd.items[i] = {"vol": float(v), "env": float(it.get("mass_volume_ml", it.get("volume_envelope_ml") or 0.0)), "foot": it.get("footprint_cm2"), "height": it.get("height_mm"),
                       "name_own": HN.norm(it.get("name")), "idx": np.nonzero(lab_roi == i)[0], "mass_pipeline": it.get("mass_g")}
    sd.fg = (lab_roi > 0) & (lab_roi < 252)
    sd.lab_roi = lab_roi
    return sd


def assign_names(sd: Path, dump_path: Path, items: list[dict], lift_path: Path, names: list[str], counts: list[int], cache: Path, cfg: dict | None = None) -> tuple[dict, dict]:
    """The frozen A1 on one scene.  items = the kept items of the run (dicts with at least id, volume_ml); -> ({item id: [(name, fraction)] | None}, info with the evidence matrix)."""
    from eval import heat_name as HN
    cfg = {**C.load_a1_cfg(), **(cfg or {})}
    Z, lab_roi, info = build_field(Path(sd), dump_path, lift_path, names, counts, cache)
    scene = make_scene(Z, lab_roi, items, Path(sd).name)
    if not scene.items or not names:
        return {}, {**info, "note": "no kept items or no names"}
    S, st = HN.evidence_matrix(scene, cfg)
    assign, diag = HN.solve(scene, S, st, cfg)
    info.update(diag=diag, ids=[int(i) for i in st["ids"]], names=list(scene.names), counts=list(scene.counts), S=np.asarray(S).round(4).tolist(), cfg=cfg)
    return assign, info


def first_name(assign_entry) -> str | None:
    """The (single) name of an assignment entry; A1's bimodal split (f_bi) is off in the frozen configuration, so an entry is [(name, 1.0)] or None."""
    if not assign_entry:
        return None
    return max(assign_entry, key=lambda t: t[1])[0]


def dumps_json(info: dict) -> str:
    return json.dumps(info, default=float)
