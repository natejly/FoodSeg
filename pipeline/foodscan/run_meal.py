"""End-to-end: scan directory -> per-item name, volume, mass, kcal, macros.

    python -m foodscan.run_meal SCAN_DIR [--container data/containers/bowl_A.npz]
                                [--masks SCAN_DIR/masks] [--names "a,b,c"] [--no-nutrition] [--mass-rule envelope|legacy]
                                [--poses refined] [--depth depth_hr] [--out result.json]

Stages (each is a module you can run alone):
  1. fuse            TSDF mesh + point cloud                       fuse.py
  2. support         table plane, or registered container template  volume.py / container.py
  3. names           --names, or masks/instances.json, or a VLM      naming.py
  4. masks -> 3D     per-point label votes                          labels.py  (needs masks/ from segment.py)
                     writes SCAN_DIR/lift.npz (lift_label/share/nvotes/agree, see labels.py);
                     --seg3d-ckpt CKPT would refine it with pipeline.seg3d.eval.refine
                     --segment runs segment.py first (default --seg-mode image --linker covote)
                     fallback without masks: the cluster(s) nearest the orbit's look-at point
  5. volume          mesh-prism per item, relative to the support   volume.py / container.py
  6. mass+nutrition envelope volume x bulk density (--mass-rule envelope, default; leaf/topping: solid x
                     material or thin-layer) or legacy densities.csv -> FNDDS nutrients   density_table.py, nutrition.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

from .container import ContainerTemplate
from .fuse import fuse
from .labels import (CLUTTER, CONTAINER, DEFAULT_LINKED_WEIGHTING, estimate_normals, lift_for_meal, make_keep_apart, merge_contiguous,
                     split_by_label)
from .loader import Scan
from .density_table import estimate_mass
from .segment import RELAX_THRESH
from .volume import (Plane, auto_carve, carve_item_volume, carve_shell_corrected_ml, carve_shell_model_ml, carve_plan, cluster_objects, crop_mesh_by_label, crop_mesh_to_points, depth_views,
                     fit_support_plane_info, item_volume_result, label_mesh_vertices, make_owner, mesh_prism_volume,
                     points_above_plane)

ARKIT_UP = np.array([0.0, 1.0, 0.0])
MERGE_ITEMS = True    # labels.merge_contiguous after the lift (off only to reproduce the pre-merge results)


def look_at(scan: Scan) -> np.ndarray:
    """Least-squares point closest to every camera's optical axis (the orbit centre)."""
    A, b = np.zeros((3, 3)), np.zeros(3)
    for f in scan.good_frames():
        c, d = f.T_cw[:3, 3], f.T_cw[:3, 2]   # OpenCV: +Z forward
        P = np.eye(3) - np.outer(d, d)
        A += P
        b += P @ c
    return np.linalg.solve(A, b)


# Built-in pose-refine kwargs used when refine is on and none are given (results/error_budget/REAL_AND_DEFAULTS.md: masks, raw points, object rule).
POSE_REFINE_DEFAULT_KW = {"use_masks": True, "raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"}


def _resolve_defaults(carve_legacy: bool, pose_refine: bool | None, support_local: bool | None, pose_refine_kw: dict | None):
    """(pose_refine, support_local, pose_refine_kw): default ON; carve_legacy implies both off; an explicit bool overrides."""
    pose_refine = (not carve_legacy) if pose_refine is None else pose_refine
    support_local = (not carve_legacy) if support_local is None else support_local
    return pose_refine, support_local, (dict(pose_refine_kw) if pose_refine_kw else dict(POSE_REFINE_DEFAULT_KW))


def resolve_dish_surface(carve_legacy: bool, dish_surface: str | None) -> str:
    """Default 'flat'; carve_legacy implies 'off'; an explicit value (including 'off') overrides."""
    return dish_surface if dish_surface is not None else "off" if carve_legacy else "flat"


# Depth-view policy (fuse stride, confidence gate), chosen from what the scan provides instead of fixed constants.
# Stride 2 halves the fusion cost and is harmless only when consecutive frames are near-duplicates: phone scans have 100-300 frames, median step
# 0.2-1.5 deg about the look-at point (the 9 real scans of this project); 24-26 view orbits (synth, MF3D, NV-3D) step 12-17 deg, where dropping every
# second view costs a lot (synth v3 with a dish model: median APE 53 -> 34, results in the patch notes). STEP_MAX_DEG sits between the populations (3 deg;
# any value in 1.6..12 gives the same decisions on every scan we have).
# The confidence gate stays at CONF_HIGH (it is free on ARKit scans: > 98 % of returns are conf 2) unless it would leave less than CONF_MIN_KEEP of the
# depth returns, i.e. the map says almost nothing is 'high': then the highest level that keeps CONF_MIN_KEEP is used (a scan that today fuses
# an almost empty depth map). Measured on synth v3 (graded 52-57 % conf-2 maps): conf >= 1 vs 2 at stride 1 is a wash (34.7 vs 34.3 median APE), so
# no gate relaxation is applied there.
STEP_MAX_DEG, CONF_MIN_KEEP = 3.0, 0.25


def view_policy(scan: Scan, max_depth: float = 0.8, n_probe: int = 8) -> dict:
    """{stride, min_conf, step_deg, frac_conf_ge2, frac_conf_ge1, n_good}: fuse stride and confidence gate that suit this scan."""
    good = scan.good_frames()
    c = np.array([f.T_cw[:3, 3] for f in good]) if good else np.zeros((0, 3))
    step = None
    if len(good) >= 3:
        r = c - look_at(scan)
        r /= np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-9)
        step = float(np.median(np.degrees(np.arccos(np.clip((r[1:] * r[:-1]).sum(1), -1.0, 1.0)))))
    n_ge = np.zeros(3, int)
    for f in [good[i] for i in np.linspace(0, len(good) - 1, min(n_probe, len(good))).astype(int)] if good else []:
        conf = f.confidence()
        if conf is None:
            n_ge[:] += 1
            continue
        d = f.depth()
        v = (d > 0) & np.isfinite(d) & (d <= max_depth)
        n_ge += [int((v & (conf >= t)).sum()) for t in (0, 1, 2)]
    fr = n_ge / max(n_ge[0], 1) if n_ge[0] else None
    conf = 2 if fr is None or fr[2] >= CONF_MIN_KEEP else 1 if fr[1] >= CONF_MIN_KEEP else 0
    return {"stride": 2 if step is not None and step < STEP_MAX_DEG else 1, "min_conf": conf, "step_deg": step,
            "frac_conf_ge2": None if fr is None else float(fr[2]), "frac_conf_ge1": None if fr is None else float(fr[1]), "n_good": len(good)}


def _run(scan_dir: Path, container: Path | None = None, masks_dir: Path | None = None,
        names: list[str] | None = None, nutrition: bool = True, poses: str | None = None,
        depth: str = "depth", voxel: float = 0.0015, up_hint: np.ndarray | None = ARKIT_UP,
        seg3d_ckpt: Path | None = None, repair_ids: bool = True, smooth_radius: float = 0.0,
        crop_radius: float = 0.003, min_label_faces: int = 50, min_item_points: int = 50,
        mass_rule: str = "envelope", weighting: str | None = None,
        segment: bool = False, seg_mode: str = "image", linker: str = "covote",
        boundary_refine: bool = False, vlm_names: bool = False, require_names: bool = False,
        relax_sam: bool = False, volume: str = "auto",
        carve_margin_k: float | None = None, carve_margin_floor_mm: float | None = None,
        carve_margin_mm: float | None = None, pose_correct: bool = False,
        carve_shell_mm: float | None = None, carve_margin_cap_mm: float | None = None,
        carve_shell_taper_mm: float = 0.0, pose_refine: bool | None = None, pose_refine_kw: dict | None = None,
        carve_view_stride: int | None = None, carve_gate_centre: str = "food", carve_shell_model: bool | None = None,
        carve_shell_model_scale: float = 1.0, amodal_fill: str | Path | None = None,
        carve_hidden_model: str | None = None, carve_legacy: bool = False,
        support_local: bool | None = None, halo_fix: bool = False, mask_carve: bool = False, support_local_fit: str = "plane",
        fuse_stride: int | None = None, fuse_min_conf: int | None = None,
        dish_surface: str | None = None, dish_surface_model: str = "auto", sauce_layer_mm: float | None = None,
        partition: str = "columns", merge: str = "name", merge_co_min: float | None = None,
        sam_replay: Path | None = None, mask_split: dict | None = None,
        dish_subtract: bool = False, dish_hint: dict | None = None, dish_fn=None,
        generic_prompt: str | None = None, plated_gate=None) -> dict:
    # Carve stack default (results/error_budget/VERIFY.md): every view + derived shell model + hidden-volume 'frac'. carve_legacy=True is the
    # old default (stride 2, constant CARVE_SHELL_MM shell, no hidden model); an explicitly passed value always overrides either default
    # (carve_hidden_model="none" = no hidden model on the new stack).
    dish_surface = resolve_dish_surface(carve_legacy, dish_surface)
    if dish_surface not in ("off", "flat", "surface"):
        raise ValueError(f"dish_surface must be 'off', 'flat' or 'surface', got {dish_surface!r}")
    if merge not in ("name", "instance", "none", "samename", "generic", "instance+generic"):
        raise ValueError(f"merge must be 'name' or 'instance', got {merge!r}")
    if partition not in ("columns", "nearest"):
        raise ValueError(f"partition must be 'columns' or 'nearest', got {partition!r}")
    if partition == "nearest" and amodal_fill:
        raise ValueError("partition='nearest' and amodal_fill are mutually exclusive (both assign the hidden space of touching items)")
    carve_view_stride = carve_view_stride if carve_view_stride is not None else 2 if carve_legacy else 1
    carve_shell_model = carve_shell_model if carve_shell_model is not None else not carve_legacy
    carve_hidden_model = None if carve_hidden_model == "none" else carve_hidden_model if carve_hidden_model else None if carve_legacy or not carve_shell_model else "frac"
    # Pose refinement + support-local are default ON (off under carve_legacy, or when passed False). Explicit-request flag keeps the
    # default case quiet when a run cannot use them (no masks, plane volume, container).
    sl_explicit = bool(support_local)
    pose_refine, support_local, pose_refine_kw = _resolve_defaults(carve_legacy, pose_refine, support_local, pose_refine_kw)
    if carve_shell_model and (carve_shell_mm is not None or carve_shell_taper_mm):
        raise ValueError("carve_shell_mm / carve_shell_taper_mm are constant-shell options: pass carve_legacy=True (or carve_shell_model=False)")
    if mass_rule not in ("envelope", "legacy"):
        raise ValueError(f"mass_rule must be 'envelope' or 'legacy', got {mass_rule!r}")
    scan = Scan(scan_dir, poses=poses, depth=depth)
    pose_info = {"mode": "off"}
    if pose_correct and volume != "plane" and not container and len(scan.frames) >= 8:   # before fuse, labels and carve
        from .pose_correct import pose_correct as _pose_correct
        P, pose_info = _pose_correct(scan, up_hint=up_hint if up_hint is not None else ARKIT_UP)
        for f in scan.frames:
            f.T_cw = P[f.index]
    if pose_refine and volume != "plane" and not container and len(scan.frames) >= 8:   # opt-in multi-view depth refinement, self-checked
        from .pose_refine import pose_refine as _pose_refine
        rkw = dict(pose_refine_kw or {})
        mask_note = None
        if rkw.pop("use_masks", False):      # silhouette term / object-region self-check: food masks (pose_refine.food_masks), needs the masks before fusion
            from .pose_refine import food_masks
            rkw["masks"] = food_masks(masks_dir or scan_dir / "masks", scan.frames)
            if not rkw["masks"]:             # maskless scan: depth-only refine (silhouette term off, depth accept rule)
                rkw.pop("masks"); rkw.update(w_sil=0.0, rule="depth"); rkw.pop("w_obj", None)
                mask_note = "no masks: refined without the silhouette term / object rule"
        P, rinfo = _pose_refine(scan, up_hint=up_hint if up_hint is not None else ARKIT_UP, **rkw)
        for f in scan.frames:
            f.T_cw = P[f.index]
        if mask_note:
            rinfo = dict(rinfo, mask_note=mask_note)
        pose_info = dict(pose_info, refine=rinfo)       # pose_info["mode"] (the shell rule's switch) is left as the feature step set it
    vp = view_policy(scan)      # fuse stride / confidence gate from the scan itself; explicit fuse_stride / fuse_min_conf override
    f_stride = fuse_stride if fuse_stride is not None else 2 if carve_legacy else vp["stride"]     # carve_legacy reproduces the old fixed stride 2 / conf 2
    f_conf = fuse_min_conf if fuse_min_conf is not None else 2 if carve_legacy else vp["min_conf"]
    mesh, pcd = fuse(scan, voxel=voxel, stride=f_stride, min_conf=f_conf)
    pts = np.asarray(pcd.points)
    plane, plane_info = fit_support_plane_info(pts, up_hint=up_hint)
    if plane_info.get("gravity_fallback"):
        print(f"[run_meal] warning: fitted support plane is {plane_info['tilt_deg']:.1f} deg off gravity; "
              "using the gravity-aligned plane through the lowest band")

    # --- opt-in mask evidence (foodscan.mask_evidence): item-local support, depth-halo repair, silhouette carving. Plane support only.
    if support_local_fit not in ("plane", "const"):
        raise ValueError(f"support_local_fit must be 'plane' or 'const', got {support_local_fit!r}")
    mev = {}
    mev_skip = None
    ring = outside = None
    if (support_local or halo_fix or mask_carve) and (volume == "plane" or container):
        if sl_explicit or halo_fix or mask_carve:
            print("[run_meal] warning: mask evidence needs --volume carve|auto without a container; flags ignored")
        mev_skip = "plane volume or container"
    elif support_local or halo_fix or mask_carve:
        from . import mask_evidence as ME
        mdir0 = masks_dir or (scan_dir / "masks")
        if mdir0.exists() and any(mdir0.glob("*.png")):
            from .segment import load_masks as _load_masks
            masks0, _ = _load_masks(scan_dir, mdir0)
            mviews = ME.frame_views(scan.good_frames(), masks0, min_conf=f_conf)
            mev = {"support_local": support_local, "halo_fix": halo_fix, "mask_carve": mask_carve, "n_mask_views": len(mviews)}
            if support_local:
                ring = ME.ring_points(mviews, plane)
                mev["n_ring_px"] = int(len(ring["h"]))
            if halo_fix:
                mev["halo_px_edited"] = ME.halo_fix(scan.good_frames(), masks0, plane, ME.halo_field(ring) if support_local else None)
                mesh, pcd = fuse(scan, voxel=voxel, stride=f_stride, min_conf=f_conf)      # re-fuse the repaired depth; the plane stays the one fitted above
                pts = np.asarray(pcd.points)
        else:
            if sl_explicit or halo_fix or mask_carve:
                print("[run_meal] warning: mask evidence needs masks; flags ignored")
            mev_skip = "no masks"

    # --- support surface --------------------------------------------------
    support = None
    if container:
        tmpl = ContainerTemplate.load(container)
        T = tmpl.register(pts, plane)
        reg_info = {"container": tmpl.name, "icp_fitness": tmpl.last_fitness, "icp_rmse_mm": tmpl.last_rmse * 1000,
                    "covered_fraction": getattr(tmpl, "covered_fraction", None),
                    "container_fit_ok": tmpl.last_ok}
        if tmpl.last_ok:
            support = tmpl.support(T, plane)
            above = support.points_above(pts, min_height=0.002)
        else:
            print(f"[run_meal] warning: container registration failed its gate (fitness {tmpl.last_fitness:.2f}, "
                  f"rmse {tmpl.last_rmse * 1000:.1f} mm); falling back to the fitted plane support")
            reg_info["warning"] = "container fit failed; plane support used"
            above = points_above_plane(pts, plane, min_height=0.003)
    else:
        above = points_above_plane(pts, plane, min_height=0.003)
        reg_info = {"container": "plane"}
    reg_info["pose_correct"] = pose_info
    reg_info["views"] = {**vp, "fuse_stride": f_stride, "fuse_min_conf": f_conf}
    if mev:
        reg_info["mask_evidence"] = mev
    elif mev_skip:
        reg_info["mask_evidence"] = {"support_local": False, "skipped": mev_skip}
    reg_info["plane"] = {k: v for k, v in plane_info.items() if k != "n_inliers"} | {"n_inliers": int(plane_info["n_inliers"])}

    if vlm_names and not names:    # specific VLM names (OPENAI_BASE_URL vLLM server) become the SAM 3 prompts: tight crops around
        from .naming import food_crops, name_scan, pick_frames   # the 3D food footprint (the food is ~6 % of a frame), majority over views
        try:
            names = [i["name"] for i in name_scan(food_crops(pick_frames(scan, 3), points_above_plane(pts, plane, min_height=0.01)), vote=True)]
        except Exception as e:     # vLLM down: openai / httpx connection and API errors
            if not require_names:
                raise
            from .naming import NamingFailed
            raise NamingFailed(f"VLM naming failed: {type(e).__name__}: {e}") from e
        print("VLM names:", names)
        if require_names:          # stop before SAM 3 prompts "food" and runs the whole pipeline on nothing
            from .naming import NamingFailed, specific_names
            if not specific_names(names):
                raise NamingFailed(f"the VLM gave no specific food names ({names})")
        if plated_gate is not None:   # foodscan.main's gate: names -> overrides of the later stages ({} = keep the arguments); plated_gate.overrides is read back by run() / the miss fallback
            ov = plated_gate(names) or {}
            merge, generic_prompt = ov.get("merge", merge), ov.get("generic_prompt", generic_prompt)

    vertex_labels = None      # set once labels exist; None -> bbox crop (no labels available)

    # volume='carve' (opt-in): per-item space carving from the scan's depth frames, reported next to the plane-closed
    # envelope and fed to the mass rule via mass_volume_ml (volume.carved_mass_volume). Plane support only.
    if volume not in ("plane", "carve", "auto"):
        raise ValueError(f"volume must be 'plane', 'carve' or 'auto', got {volume!r}")
    if volume == "carve" and support is not None:
        print("[run_meal] warning: --volume carve needs the plane support; this container run keeps plane closing")
    if carve_gate_centre not in ("all", "food"):
        raise ValueError(f"carve_gate_centre must be 'all' or 'food', got {carve_gate_centre!r}")
    if carve_hidden_model and (carve_hidden_model not in ("dump", "geom", "frac", "reg") or not carve_shell_model):
        raise ValueError("carve_hidden_model must be dump|geom|frac|reg and needs carve_shell_model (it corrects the derived-shell volume)")
    carve_views, carve_margin_m = (depth_views(scan, stride=carve_view_stride, min_conf=f_conf) if volume != "plane" and support is None else None), 0.002
    carve_all = None          # every view, kept for the food-centred re-gate
    if carve_views is not None:   # margin = c x the scan's own depth noise; 'auto' falls back to plane closing (top1, few views)
        use, carve_margin_m, reg_info["carve"] = carve_plan(volume, carve_views, plane, above.mean(0) if len(above) else pts.mean(0),
                                                            carve_margin_k, carve_margin_floor_mm, carve_margin_mm, carve_margin_cap_mm)
        carve_all, carve_views = carve_views, (carve_views if use else None)
        if mask_carve and mev:    # silhouette evidence, parallel to the carve views (same frames, same stride)
            outside = ME.outside_maps(scan.good_frames(carve_view_stride), masks0)
    owner = None              # make_owner(cloud, labels) once labels exist

    def regate(food_pts: np.ndarray) -> None:
        """carve_gate_centre='food' (auto only): the azimuth gate is centred on the food points, not on every point above the
        table (plate, clutter, room: 10 cm off the food on real scan 20261017_212836, which moved the gap across the limit)."""
        nonlocal carve_views
        if carve_gate_centre != "food" or carve_all is None or volume != "auto" or not len(food_pts):
            return
        sig = reg_info["carve"]["sigma_mm"]
        use, why = auto_carve(carve_all, None if sig is None else sig / 1000, food_pts.mean(0), plane,
                              **({"sigma_range": (0.0003, float("inf"))} if carve_margin_cap_mm is not None else {}))
        reg_info["carve"].update(used=use, why=why, gate_centre="food")
        carve_views = carve_all if use else None

    carve_diag: list[dict] = []

    def carved(item_pts: np.ndarray, item_id: int | None = None, plane: Plane = plane, floor=None) -> float | None:   # plane: the item's support (global unless support_local)
        if carve_views is None:
            return None
        v, cinfo = carve_item_volume(item_pts, plane, carve_views, owner, item_id, margin=carve_margin_m, interface=carve_shell_model or bool(carve_hidden_model),
                                     outside=outside, floor=floor)
        carve_diag.append({"carve_raw_ml": float(v), "carve_interface_cm2": cinfo.get("interface", {}).get("area_m2", 0.0) * 1e4})
        if carve_shell_model:     # opt-in: derived continuous hull-offset correction instead of the constant shell + 4.5 mm switch
            sg = reg_info["carve"]["sigma_mm"]
            out = carve_shell_model_ml(v, cinfo.get("interface"), carve_views, None if sg is None else sg / 1000, carve_margin_m,
                                       cinfo["min_votes"], carve_shell_model_scale)
            if carve_hidden_model:    # opt-in hull-excess estimate (foodscan.hull_excess); 'dump' only records the features
                from .hull_excess import excess_ml, hull_features
                hf = hull_features(cinfo["grid"], plane, carve_views, cinfo["min_votes"]) if "grid" in cinfo else {"ok": 0}
                carve_diag[-1].update(hull_feat=hf, carve_model_ml=float(out))
                if carve_hidden_model != "dump":
                    x = excess_ml(carve_hidden_model, hf, out, carve_view_stride == 1)
                    carve_diag[-1]["hidden_ml"] = x
                    out -= x
            return out
        return carve_shell_corrected_ml(v, carve_margin_m * 1e3, carve_shell_mm if carve_shell_mm is not None   # explicit override, else corrected poses: no shell
                                        else 0.0 if pose_info["mode"] == "feature" else None, carve_shell_taper_mm)

    def item_volume(item_pts: np.ndarray, item_id: int | None = None, plane: Plane = plane, sup=None) -> tuple[float, dict]:
        if vertex_labels is not None and item_id is not None:
            sub, crop = crop_mesh_by_label(mesh, vertex_labels, item_id, item_pts, min_faces=min_label_faces)
        else:
            sub = crop_mesh_to_points(mesh, item_pts)
            crop = {"crop": "bbox", "n_faces": len(sub.triangles), "label_faces": None}
        vol = (sup or support).mesh_prism_volume(sub) if (sup or support) else mesh_prism_volume(sub, plane)
        return vol, crop

    # --- items --------------------------------------------------------------
    dish_lab = None                         # lift labels incl. 253 / 254 (SAM clutter / plate-bowl points) for the opt-in dish model
    items, dropped, pinfo = [], [], []     # pinfo: per kept item (id, points, ref, support height) for the opt-in scene partition
    masks_dir = masks_dir or (scan_dir / "masks")
    if segment:    # SAM 3 (GPU) -> masks/; image mode links per-frame instances on this fused cloud
        from .sam_replay import ReplayBackend
        from .segment import make_linker, segment_scan
        seg_normals = np.asarray(pcd.normals) if pcd.has_normals() else estimate_normals(pts)
        pre_split = None
        if mask_split is not None:    # opt-in 2D split of masks spanning several items before linking/lifting (foodscan.mask_split)
            from . import mask_split as ms
            so = ms.SplitOpts(**mask_split)
            pre_split = lambda sd, m, n, f: ms.split_raw(sd, m, n, f, so)    # noqa: E731
        segment_scan(scan_dir, names or [], mode=seg_mode, out_dir=masks_dir, pre_split=pre_split,
                     **({"food_thresh": RELAX_THRESH, "name_thresh": RELAX_THRESH} if relax_sam else {}),
                     **({"predictor": ReplayBackend(sam_replay)} if sam_replay else {"generic_prompt": generic_prompt}),
                     linker=make_linker(scan_dir, pts, seg_normals, method=linker) if seg_mode == "image" else None)
    if masks_dir.exists() and any(masks_dir.glob("*.png")):
        from .segment import load_masks
        masks, meta = load_masks(scan_dir, masks_dir)    # the given dir (was masks_dir.parent: a custom masks_dir silently lifted scan_dir/masks instead)
        # normals: the TSDF cloud has none, and without them the grazing gate and cos weighting are off
        normals = np.asarray(pcd.normals) if pcd.has_normals() else estimate_normals(pts)
        if weighting is None:      # co-vote-linked masks (image mode default) take the quality weight (lift_sweep)
            try:
                link = json.loads((masks_dir / "concepts.json").read_text()).get("link") or {}
            except (OSError, ValueError):
                link = {}
            weighting = DEFAULT_LINKED_WEIGHTING if link.get("linker") == "covote" else "cos"
        lift = lift_for_meal(scan, masks, pts, normals=normals, meta=meta, repair=repair_ids,
                             smooth_radius=smooth_radius, weighting=weighting, save_to=scan_dir / "lift.npz")
        labels = lift.lift_label.copy()
        dish_lab = lift.lift_label
        margin = lift.lift_share
        if boundary_refine:    # point-level graph-cut boundary refinement of the lift (default off; see boundary_refine.py)
            from .boundary_refine import refine_cloud
            rgb = np.asarray(pcd.colors) if pcd.has_colors() else np.full((len(pts), 3), 0.5)
            labels, br = refine_cloud(pts, rgb, normals, plane.normal, labels, votes=lift.votes, ids=lift.ids,
                                      share=lift.lift_share)
            reg_info["boundary_refine"] = br
        reg_info["lift"] = {"weighting": weighting, "merged_ids": lift.merge_map, "frames": lift.stats["n_frames"],
                            "agree_fraction": float(lift.lift_agree[lift.lift_nvotes > 0].mean())
                            if (lift.lift_nvotes > 0).any() else None}
        if seg3d_ckpt is not None:
            try:
                import inspect

                try:
                    from pipeline.seg3d.eval import refine   # run from the repo root
                except ModuleNotFoundError:
                    from seg3d.eval import refine            # run from pipeline/ (python -m foodscan.run_meal)
                kw = {"ckpt": seg3d_ckpt} if "ckpt" in inspect.signature(refine).parameters else {}
                refined = np.asarray(refine(str(scan_dir / "lift.npz"), pts, **kw))
                if refined.shape != (len(pts),):
                    raise ValueError(f"refine returned shape {refined.shape}, expected ({len(pts)},)")
                labels = refined.astype(np.int32)
                reg_info["seg3d"] = str(seg3d_ckpt)
            except (ImportError, ValueError) as e:
                print(f"[run_meal] --seg3d-ckpt given but refine is unavailable/unusable ({e}); "
                      "using the lift decision")
        # 253 (clutter) / 254 (container) are classes for the refiner, never food items
        labels[(labels == CLUTTER) | (labels == CONTAINER)] = 0
        if MERGE_ITEMS and merge != "none":   # contiguous same-name fragments -> one item; generic "food" touching a named item takes its name
            gen = lambda v: "food" if v.get("name_source") == "vlm_single" else v["name"]   # a renamed generic still merges as generic
            mlog, ka = [], None
            if merge.startswith("instance"):   # opt-in (labels.pair_evidence): a touching same-name pair stays two items when no frame's mask covers both
                ka = make_keep_apart(scan, masks, pts, labels, lift.merge_map, log=mlog,
                                     **({"co_min": merge_co_min} if merge_co_min is not None else {}))
            labels, merged_names, merge_map = merge_contiguous(pts, labels, {k: gen(v) for k, v in meta.items()}, keep_apart=ka, apart_generic=merge == "instance+generic",
                                                              **{"samename": {"generic_contact": 9.0}, "generic": {"contact": 9.0}}.get(merge, {}))   # opt-in ablations: one merge rule only
            meta = {**meta, **{k: {**meta.get(k, {}), "name": n} for k, n in merged_names.items() if n != "food"}}
            reg_info["merge"] = {"merged": {int(k): int(v) for k, v in merge_map.items()}, "items": len(merged_names)}
            if merge.startswith("instance"):
                reg_info["merge"].update(mode="instance", pairs=mlog)
        vertex_labels = label_mesh_vertices(mesh, pts, labels, radius=crop_radius)
        split = split_by_label(pts, labels)
        if carve_gate_centre == "food" and carve_all is not None:
            fp = [(support.points_above(p, min_height=0.001) if support else points_above_plane(p, plane, min_height=0.001)) for p in split.values()]
            fp = [p for p in fp if len(p) >= min_item_points]
            regate(np.concatenate(fp) if fp else np.zeros((0, 3)))
        owner = make_owner(pts, labels) if carve_views is not None else None
        dsf = dsup = None  # opt-in dish support surface (foodscan.dish_surface): one fitted height field under every item; plane support only
        dcurved = False    # a bowl (surface of revolution, dish_surface.revolution_surface) is always used as the curved surface, in 'flat' mode too
        if dish_fn is not None and support is None:      # python-only oracle hook (eval.dish_study GT-dish arm): dish_fn(pts, labels, plane) -> (f(uv) height field, info)
            dsf, dinfo = dish_fn(pts, labels, plane)
            reg_info["dish_surface"] = {"mode": "oracle", **dinfo}
            dcurved = dsf is not None
        elif dish_subtract and support is None:          # opt-in explicit dish model (foodscan.dish_subtract): SAM plate/bowl points -> full dish -> curved floor under every item
            from .dish_subtract import fit_dish
            dpts = pts[dish_lab == CONTAINER] if dish_lab is not None else None
            dsf, dinfo = fit_dish(pts, labels, plane, dish_pts=dpts, hint=dish_hint)
            reg_info["dish_surface"] = {"mode": "subtract", **dinfo}
            dcurved = dsf is not None and bool(dinfo.get("curved"))
        elif dish_surface != "off" and support is None:
            from .dish_surface import dish_surface as _dish_surface
            dsf, dinfo = _dish_surface(pts, labels, plane, dish_surface_model)
            reg_info["dish_surface"] = {"mode": dish_surface, **dinfo}
            dcurved = dsf is not None and bool(dinfo.get("curved"))
        if dsf is not None:
            if dish_surface == "surface" or dcurved:
                from .dish_surface import surface_support
                dsup = surface_support(dsf, pts, labels, plane)
        ring_lab = ME.assign_ring(ring, make_owner(pts, labels)) if ring is not None else None
        for lid, ipts in split.items():
            # keep only the part of the item that is food (above the support)
            if support:
                ipts = support.points_above(ipts, min_height=0.001)
            else:
                ipts = points_above_plane(ipts, plane, min_height=0.001)
            iplane, sinfo, isup, ifloor = plane, None, None, None
            if ring is not None and dsf is None and len(ipts) >= min_item_points:    # item-local flat support: the table plane raised by the ring-estimated lift
                dz, sinfo = ME.item_support(ring, ring_lab == lid, ipts, plane, support_local_fit)
                if dz > 0:
                    iplane = Plane(plane.normal, plane.d - dz)
                    ipts = points_above_plane(ipts, iplane, min_height=0.001)
            if dsf is not None and len(ipts) >= min_item_points:   # one fitted dish surface under every item (the per-item ring is only the fallback when it is None)
                dzs = float(np.median(dsf(plane.project_2d(ipts))))
                sinfo = {**(sinfo or {}), "dish_dz_mm": 1e3 * dzs}
                if dzs > 0.001 and (dish_surface == "surface" or dcurved):      # the curved surface itself: prism, footprint and carve floor all use it
                    isup, ifloor = dsup, dsf
                    ipts = isup.points_above(ipts, min_height=0.001)
                elif dzs > 0.001:                                  # 'flat': the surface's median height under the item, as a flat plane
                    iplane = Plane(plane.normal, plane.d - dzs)
                    ipts = points_above_plane(ipts, iplane, min_height=0.001)
            if len(ipts) < min_item_points:
                dropped.append({"id": lid, "name": meta.get(lid, {}).get("name", f"item_{lid}"),
                                "n_points": int(len(ipts))})
                continue
            vol, crop = item_volume(ipts, lid, iplane, isup)
            if partition == "nearest":
                pinfo.append((lid, ipts, isup or support or iplane, ifloor if ifloor is not None else float(plane.d - iplane.d)))
            items.append({"id": lid, "name": meta.get(lid, {}).get("name", f"item_{lid}"),
                          "mask_score": meta.get(lid, {}).get("mean_score"),
                          **({"name_candidates": meta[lid]["name_candidates"]} if meta.get(lid, {}).get("name_candidates") else {}),
                          "label_margin": float(margin[labels == lid].mean()),
                          "agree_fraction": float(lift.lift_agree[labels == lid].mean()),
                          "n_points": int(len(ipts)), "crop": crop["crop"],
                          "crop_faces": crop["n_faces"], "crop_label_faces": crop["label_faces"],
                          **({"support_local": sinfo} if sinfo is not None else {}),
                          **item_volume_result(vol, ipts, isup or support or iplane,
                                               meta.get(lid, {}).get("name", f"item_{lid}"),
                                               meta.get(lid, {}).get("kind"), carved_ml=carved(ipts, lid, iplane, ifloor))})
        if partition == "nearest":   # opt-in scene-level partition of the hidden space of touching items (foodscan.partition); before the sauce layer
            if carve_views is None:
                reg_info["partition"] = {"mode": "nearest", "applied": False, "why": "no carving (plane volume or gate)"}
            else:
                from .partition import apply_nearest

                def _shell(v, iface, mv):    # the per-item shell correction of `carved` (observed boundary only), without the hidden-volume term
                    sg = reg_info["carve"]["sigma_mm"]
                    if carve_shell_model:
                        return carve_shell_model_ml(v, iface, carve_views, None if sg is None else sg / 1000, carve_margin_m, mv, carve_shell_model_scale)
                    return carve_shell_corrected_ml(v, carve_margin_m * 1e3, carve_shell_mm if carve_shell_mm is not None
                                                    else 0.0 if pose_info["mode"] == "feature" else None, carve_shell_taper_mm)
                reg_info["partition"] = apply_nearest(items, pinfo, plane, carve_views, carve_margin_m, _shell, outside, carve_diag)
        if sauce_layer_mm and items:   # opt-in: a topping-kind item (sauce, gravy, dressing: density_table.infer_kind of its name) is a thin layer over whatever it covers,
            for it in items:           # so its volume is at most footprint x thickness (the column down to the dish would count the covered neighbour as sauce); mass is not touched
                if it.get("kind") == "topping" and it.get("footprint_cm2"):
                    thin = float(it["footprint_cm2"]) * sauce_layer_mm / 10.0
                    if thin < it["volume_ml"]:
                        it["volume_ml_before_sauce"], it["volume_ml"] = it["volume_ml"], thin
        if amodal_fill and items:   # opt-in learned hidden-volume add (foodscan.amodal_fill); the dish-height channel needs the lift's background labels
            from .amodal_fill import apply_amodal_fill
            lab_am = labels.copy(); bg = lift.lift_label >= 252; lab_am[bg] = lift.lift_label[bg]
            reg_info["amodal_fill"] = apply_amodal_fill(items, pts, lab_am, plane, amodal_fill)
        if dropped:
            print(f"[run_meal] warning: dropped {len(dropped)} item(s) under {min_item_points} points: "
                  + ", ".join(f"{d['name']} ({d['n_points']})" for d in dropped))
    else:
        # The whole room within max_depth is fused, so keep only what the user orbited:
        # one item without names, else len(names) clusters, nearest the look-at point first.
        X = plane.project_2d(look_at(scan)[None])[0]
        clusters = sorted(cluster_objects(above),
                          key=lambda c: np.linalg.norm(plane.project_2d(c).mean(0) - X))
        names = names or ["item_1"]
        regate(np.concatenate(clusters[:len(names)]) if clusters[:len(names)] else np.zeros((0, 3)))
        for i, ipts in enumerate(clusters[:len(names)]):
            vol, crop = item_volume(ipts)
            items.append({"id": i + 1, "name": names[i], "n_points": int(len(ipts)),
                          "crop": crop["crop"], "crop_faces": crop["n_faces"], "crop_label_faces": None,
                          **item_volume_result(vol, ipts, support or plane, names[i], carved_ml=carved(ipts))})

    if carve_diag and len(carve_diag) == len(items):
        for it, dg in zip(items, carve_diag):
            it.update(dg)
            if (dg.get("hull_feat") or {}).get("ok") and "fullness" in dg["hull_feat"]:
                it["fill_ratio"] = dg["hull_feat"]["fullness"]      # packing cue for the mass stage: carved volume / (footprint x height); read-only, no volume depends on it
    for it in items:
        if it["volume_ml"] <= 0:  # mostly downward-facing triangles: overhang/clutter, not food on the support
            it["warning"] = "non-positive volume"

    # --- mass + nutrition -----------------------------------------------------
    # mass_rule 'envelope': mass from volume_envelope_ml x bulk density (leaf / topping: solid estimate x
    # material density, or the thin-layer rule), see density_table.estimate_mass; per-item rule, densities,
    # sources and mass_confidence are recorded. 'legacy': the old Nutrition.estimate(volume_ml) path.
    if mass_rule == "envelope":
        for it in items:
            m = estimate_mass(it["name"], it["kind"], it.get("mass_volume_ml", it["volume_envelope_ml"]),
                              it["footprint_cm2"], it["height_mm"])
            it.update({k: v for k, v in m.items() if k not in ("kind", "kind_source", "envelope_ratio",
                                                                "volume_solid_est_ml")})
            it["density_g_per_ml"] = m["density_used_g_ml"]
            if it["volume_envelope_ml"] <= 0:
                it["mass_confidence"] = 0.0
    # Nutrition: offline local table first (compute nodes have no internet), then FDC online only if
    # `nutrition` is on. Unknown food -> null values + warning, never a silent 0. --no-nutrition = skip FDC only.
    # ponytail: legacy mass rule no longer sets mass_g here (was Nutrition.estimate); demo uses envelope.
    from .nutrition import Nutrition, generic_per100g, local_per100g
    nut = Nutrition(api_key=os.environ.get("FDC_API_KEY", "DEMO_KEY")) if nutrition and items else None
    for it in items:
        per100 = local_per100g(it["name"]) if it["name"] != "food" else generic_per100g()   # unnamed: flagged median fallback
        fdc = None
        if per100 is None and nut is not None and it["name"] != "food":
            try:
                food = nut.lookup(it["name"])
                per100 = {"kcal": food.kcal_per_100g, "protein_g": food.protein_per_100g, "carb_g": food.carb_per_100g,
                          "fat_g": food.fat_per_100g, "source": f"fdc:{food.fdc_id} {food.description}"}
                fdc = (food.fdc_id, food.description)
            except Exception as e:  # noqa: BLE001
                it["nutrition_error"] = str(e)
        if per100 is None:
            it.update({"kcal": None, "protein_g": None, "carb_g": None, "fat_g": None, "nutrition_source": None})
            it["nutrition_warning"] = f"no nutrition data for '{it['name']}' (not in nutrition_local.csv; FDC offline/disabled)"
            print("WARNING:", it["nutrition_warning"], file=sys.stderr)
            continue
        f = (it.get("mass_g") or 0.0) / 100.0
        it.update({"kcal": per100["kcal"] * f, "protein_g": per100["protein_g"] * f, "carb_g": per100["carb_g"] * f,
                   "fat_g": per100["fat_g"] * f, "nutrition_source": per100["source"],
                   "nutrition_per_100g": {k: per100[k] for k in ("kcal", "protein_g", "carb_g", "fat_g")}})
        if per100["source"] == "generic_fallback":
            it["nutrition_confidence"] = "low"
        if fdc:
            it.update({"fdc_id": fdc[0], "fdc_description": fdc[1]})

    for it in items:   # volume <= 0: the mask missed the top of the object; a detection failure, never a 0 g / 0 kcal answer
        if it["volume_envelope_ml"] <= 0:
            it.update(detection_failed=True, mass_g=None, kcal=None, protein_g=None, carb_g=None, fat_g=None)
    totals = {k: float(sum((it.get(k) or 0.0) for it in items)) for k in ("volume_ml", "volume_envelope_ml", "volume_solid_est_ml", "mass_g", "kcal", "protein_g", "carb_g", "fat_g")}
    return {"scan": scan_dir.name, "mass_rule": mass_rule, "frames": len(scan.good_frames()), "pose_source": scan.pose_source, "support": reg_info,
            "plane_normal": plane.normal.tolist(), "container_fit_ok": reg_info.get("container_fit_ok"),
            "dropped_items": dropped, "items": items, "totals": totals, "prompt_names": list(names or []),
            "status": sam_miss({"items": items}) or "ok", "relaxed_sam": relax_sam}


def sam_miss(res: dict) -> str | None:
    """Why a segmented run has no usable item, else None. 'no food': nothing survived; 'no usable volume': every item has
    volume <= 0 or an implausible fill (envelope < 10 % of footprint x height: the mask covers a sliver of the object)."""
    if not res["items"]:
        return "no food"
    if not any(i["volume_envelope_ml"] > 0 and i["volume_envelope_ml"] >= 0.1 * i["footprint_cm2"] * i["height_mm"] / 10
               for i in res["items"]):
        return "no usable volume"
    return None


def apply_learned(res: dict, ckpt, scan_dir: Path) -> dict:
    """Opt-in last stage (--learned-correction CKPT): the run_meal-trained gradient-boosted volume correction (synth_learn, results/error_budget/RUNMEAL_LEARNED.md
    and results/plated_volume/FROZEN_STACK.md). Scans with >= 2 kept items only (single-item scans are bit-identical); needs SCAN_DIR/lift.npz (written by this run).
    Per corrected item volume_ml := the learned volume (the pipeline value stays in volume_pipeline_ml); mass, kcal, protein, carb, fat scale with the
    volume ratio (mass = envelope volume x density is linear in the volume); totals are re-summed. res["learned"] carries the checkpoint, the intervals and the dish total.
    Refuses (VersionMismatch) when the checkpoint was trained against a different run_meal geometry (synth_learn.rm_features.pipeline_fingerprint)."""
    from synth_learn.apply import apply_result
    out = apply_result(res, str(ckpt), scan_dir=str(scan_dir))
    for it in out["items"]:
        if not it.get("learned_applied"):
            continue
        v0, v1 = float(it["volume_ml"]), float(it["volume_learned_ml"])
        it["volume_pipeline_ml"], it["volume_ml"] = v0, v1
        r = v1 / v0 if v0 > 0 else 1.0
        for k in ("mass_g", "kcal", "protein_g", "carb_g", "fat_g"):
            if it.get(k) is not None:
                it[k] = it[k] * r
    out["totals"] = {**out.get("totals", {}), **{k: float(sum((it.get(k) or 0.0) for it in out["items"])) for k in ("volume_ml", "mass_g", "kcal", "protein_g", "carb_g", "fat_g")}}
    return out


def run(scan_dir: Path, *args, learned_correction=None, **kw) -> dict:
    """_run plus the SAM 3 miss fallback (and, with learned_correction=CKPT, the opt-in last stage apply_learned): with segment=True, a run without a usable item is repeated once with relaxed
    SAM 3 thresholds (segment.RELAX_THRESH; MF3D renders score 0.1-0.3 on 'food', below the 0.3 gate) and the VLM names found the
    first time. Still failing: the result stays, status says why, and no item carries a 0 g answer."""
    res = _run(scan_dir, *args, **kw)
    res = _run_miss_fallback(res, scan_dir, args, kw)
    learned_correction = getattr(kw.get("plated_gate"), "overrides", {}).get("learned_correction", learned_correction)   # set by the gate once the names are known
    return apply_learned(res, learned_correction, Path(scan_dir)) if learned_correction else res


def _run_miss_fallback(res: dict, scan_dir: Path, args: tuple, kw: dict) -> dict:
    if kw.get("segment") and sam_miss(res):
        print(f"[run_meal] SAM 3 gave no usable food ({sam_miss(res)}); retrying with relaxed thresholds {RELAX_THRESH}")
        ov = {k: v for k, v in getattr(kw.get("plated_gate"), "overrides", {}).items() if k != "learned_correction"}   # the first pass's gate decision carries over
        kw2 = {**kw, **ov, "relax_sam": True, "names": res["prompt_names"] or None, "vlm_names": False, "plated_gate": None}
        res2 = _run(scan_dir, *args, **kw2)
        res2["first_pass_status"] = res["status"]
        if not sam_miss(res2) or res["items"] == []:
            return res2
        res["first_pass_status"], res["relaxed_status"] = res["status"], res2["status"]
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir")
    ap.add_argument("--container", default=None, help="template .npz from ContainerTemplate.save")
    ap.add_argument("--masks", default=None, help="masks dir (default SCAN_DIR/masks)")
    ap.add_argument("--names", default=None, help="comma-separated names when running without masks")
    ap.add_argument("--seg3d-ckpt", default=None,
                    help="3D refiner checkpoint; calls pipeline.seg3d.eval.refine(lift.npz, cloud) if that module exists")
    ap.add_argument("--segment", action="store_true",
                    help="run SAM 3 segmentation first (GPU; --names are the prompts) instead of reading existing masks/")
    ap.add_argument("--seg-mode", default="image", choices=["image", "video"],
                    help="with --segment: image (default; per-frame SAM 3 + 3D linking) or video (tracker)")
    ap.add_argument("--linker", default="covote", choices=["covote", "repair", "covote+names", "repair+names"],
                    help="image mode id linking: covote (default, co-vote clustering + cos+qual lift weights) "
                         "or repair (labels.repair_ids, cos weights)")
    ap.add_argument("--weighting", default=None,
                    help="lift vote weighting (default: cos+qual when the masks were co-vote linked, else cos)")
    ap.add_argument("--boundary-refine", action="store_true",
                    help="after the lift, refine labels near instance boundaries with a colour/normal/height-aware graph cut "
                         "(foodscan.boundary_refine; default off: the 40-scan validation did not meet the default-on rule, see results/boundary_refine/summary.md)")
    ap.add_argument("--vlm-names", action="store_true", help="with --segment and no --names: name the items with the VLM (naming.name_scan)")
    ap.add_argument("--no-id-repair", action="store_true", help="skip cross-view mask-id merging")
    ap.add_argument("--smooth-radius", type=float, default=0.0, help="neighbour vote smoothing radius in m (0 = off; 0.004 typical)")
    ap.add_argument("--no-nutrition", action="store_true")
    ap.add_argument("--mass-rule", default="envelope", choices=["envelope", "legacy"],
                    help="envelope (default): mass = envelope volume x bulk density, leaf/topping via solid "
                         "estimate x material density or the thin-layer rule; legacy: volume x densities.csv "
                         "(needs nutrition, i.e. no --no-nutrition, to produce a mass)")
    ap.add_argument("--volume", default="auto", choices=["plane", "carve", "auto"],
                    help="plane (default): plane closing of the fused mesh (volume_envelope_ml); carve: also space-carve each "
                         "item from the depth frames (volume_carved_ml, plane support only) and use it for volume_ml and the mass; "
                         "auto: carve when the views orbit the meal and the depth-noise estimate is sane, else plane")
    ap.add_argument("--carve-margin-k", type=float, default=None, help="carve margin = max(floor, K x sigma_hat); default volume.CARVE_MARGIN_K")
    ap.add_argument("--carve-margin-floor-mm", type=float, default=None, help="margin floor in mm; default volume.CARVE_MARGIN_FLOOR")
    ap.add_argument("--carve-margin-mm", type=float, default=None, help="fixed margin in mm, overrides K x sigma_hat")
    ap.add_argument("--pose-correct", action="store_true",
                    help="software pose drift correction (table-plane + SIFT bundle adjustment, foodscan.pose_correct) before fusion, "
                         "for --volume auto|carve without a container. applied only if >= 1000 SIFT matches (then carve shell correction is 0), else poses unchanged. Default OFF")
    ap.add_argument("--pose-refine", action="store_const", const=True, default=None, dest="pose_refine",
                    help="texture-free multi-view depth pose refinement with a held-out self-check (foodscan.pose_refine); default ON "
                         "(OFF under --carve-legacy); this flag forces it on")
    ap.add_argument("--no-pose-refine", action="store_const", const=False, dest="pose_refine", help="turn pose refinement off (the later of --pose-refine / --no-pose-refine wins)")
    ap.add_argument("--pose-refine-kw", default="{}", help="JSON kwargs for pose_refine (tuning); default = POSE_REFINE_DEFAULT_KW (masks, raw, object rule)")
    ap.add_argument("--carve-shell-mm", type=float, default=None,
                    help="carve shell correction in mm for every pose mode; default: 0 if the pose correction was applied, else volume.CARVE_SHELL_MM")
    ap.add_argument("--carve-margin-cap-mm", type=float, default=None,
                    help="opt-in: cap the carve margin at this value and drop the auto gate's upper sigma limit (default off)")
    ap.add_argument("--carve-legacy", action="store_true",
                    help="the pre-2026-11 carve default: every 2nd view, constant carve shell (volume.CARVE_SHELL_MM), no hidden-volume model, pose refinement and support-local off. "
                         "Default stack: all views + --carve-shell-model + --carve-hidden-model frac (an explicit flag still overrides)")
    ap.add_argument("--carve-all-views", action="store_true", help="carve with every valid frame (stride 1; the default unless --carve-legacy)")
    ap.add_argument("--carve-gate-centre", default="food", choices=["all", "food"],
                    help="--volume auto azimuth gate centre: food (default; the labelled food points) or all (the old behaviour: mean of every point above the "
                         "table, which sits 10 cm off the food on real scan 20261017_212836). Identical volumes on MF3D / NV-3D (results/error_budget/CARVE_FIXES.md)")
    ap.add_argument("--carve-shell-model", action="store_true", default=None,
                    help="(default on unless --carve-legacy) replace the constant carve shell and its 4.5 mm switch by the derived hull-offset model (volume.carve_shell_model_ml)")
    ap.add_argument("--carve-shell-model-scale", type=float, default=1.0, help="multiplier on the model's correction (default 1 = no free constant)")
    ap.add_argument("--carve-shell-taper-mm", type=float, default=0.0,
                    help="opt-in: shell weight falls linearly over the 4.5 mm margin limit +- this width instead of a hard switch (default 0 = off)")
    ap.add_argument("--carve-hidden-model", default=None, choices=["dump", "geom", "frac", "reg", "none"],
                    help="(default frac unless --carve-legacy; none = off; needs the shell model): subtract an estimate of the visual hull's unobservable excess (foodscan/hull_excess.py); dump = record features only")
    ap.add_argument("--no-support-local", action="store_const", const=False, dest="support_local", help="turn support-local off (the later of --support-local / --no-support-local wins; beats --mask-evidence's support-local)")
    ap.add_argument("--support-local", action="store_const", const=True, default=None, dest="support_local",
                    help="default ON (OFF under --carve-legacy; this flag forces it on): per-item flat support height from the non-food depth ring just outside the food masks (plate floor / towel lift above the table plane; foodscan.mask_evidence)")
    ap.add_argument("--support-local-fit", default="plane", choices=["plane", "const"], help="ring estimator: tilt-tolerant plane evaluated at the item centroid (default) or the median")
    ap.add_argument("--halo-fix", action="store_true", help="opt-in: depth pixels <= 2 native px outside the food masks that read > 3 mm above the support are set to the support depth before fusion (local support with --support-local, else the table plane)")
    ap.add_argument("--mask-carve", action="store_true", help="opt-in silhouette carving: voxels projecting > 3 native px outside the food-mask union (unoccluded) are empty")
    ap.add_argument("--mask-evidence", action="store_true", help="shorthand for --support-local --halo-fix --mask-carve")
    ap.add_argument("--dish-surface", default=None, choices=["off", "flat", "surface"],
                    help="default flat (off under --carve-legacy): template-free dish support fitted to the non-food points near the food (foodscan/dish_surface.py); "
                         "flat = its median height under each item as a flat plane (supersedes the ring support when valid), surface = the curved surface itself (prism, footprint, carve floor). "
                         "Falls back to the ring item support when the fit is None; off = ring-only")
    ap.add_argument("--dish-subtract", action="store_true",
                    help="opt-in explicit dish model (foodscan/dish_subtract.py): the SAM plate/bowl points (needs --segment or masks with 254) give a full plate/bowl model used as the curved floor; "
                         "no dish points = the stock dish surface. results/dish/DISH_RESULTS.md")
    ap.add_argument("--dish-hint", default=None, metavar="KIND[:DIAMETER_CM]", help="with --dish-subtract: the user's plate/bowl type and rim diameter, e.g. bowl:16")
    ap.add_argument("--sauce-layer-mm", type=float, default=None, metavar="T",
                    help="opt-in: topping-kind items (sauces, gravy, dressings) get volume_ml = min(estimate, footprint x T mm); 8.2 was fitted on 40 synthetic v3-train sauces (not validated on real sauces)")
    ap.add_argument("--fuse-stride", type=int, default=None, help="fusion frame stride (default: view policy from the scan; 2 under --carve-legacy)")
    ap.add_argument("--fuse-min-conf", type=int, default=None, help="fusion depth-confidence gate (default: view policy; 2 under --carve-legacy)")
    ap.add_argument("--partition", default="columns", choices=["columns", "nearest"],
                    help="how the hidden space of touching items is assigned: columns (default; each item is carved alone) or nearest (opt-in, foodscan/partition.py: "
                         "groups of items in contact share one carve grid, every unobserved voxel goes to the item with the nearest visible surface point; "
                         "mutually exclusive with --amodal-fill)")
    ap.add_argument("--merge", default="name", choices=["name", "instance", "none", "samename", "generic", "instance+generic"],
                    help="touching same-name fragments: name (default; always one item) or instance (opt-in, labels.pair_evidence: kept apart when no frame's 2D mask covers both)")
    ap.add_argument("--merge-co-min", type=float, default=None,
                    help="with --merge instance: share of the frames seeing a pair in which one mask covers both, below which the pair is kept apart (default labels.MERGE_CO_MIN; 0 = log only)")
    ap.add_argument("--sam-replay", default=None, metavar="DUMP.npz",
                    help="with --segment (image mode): serve cached SAM 3 detections (eval.samlift_dump) instead of running SAM 3")
    ap.add_argument("--mask-split", default=None, metavar="JSON",
                    help="opt-in (with --segment image mode): split each SAM mask into per-item parts before linking (foodscan.mask_split.SplitOpts kwargs as JSON, '{}' = defaults)")
    ap.add_argument("--amodal-fill", default=None, metavar="CKPT",
                    help="opt-in: add learned hidden columns for items touching a neighbour (foodscan.amodal_fill, frozen U-Net checkpoint, needs torch; leaf/topping kinds skipped; default off)")
    ap.add_argument("--poses", default=None, choices=[None, "arkit", "odometry", "refined", "anchor"])
    ap.add_argument("--depth", default="depth", choices=["depth", "depth_hr"])
    ap.add_argument("--voxel", type=float, default=0.0015)
    ap.add_argument("--up", default="y", choices=["y", "z"],
                    help="world up axis: y for ARKit gravity-aligned scans (default), z for the synthetic scans. "
                         "Never rely on the plane fitter's own guess: bowls have more points below the table than above.")
    ap.add_argument("--generic-prompt", default=None, metavar="PHRASE",
                    help="with --segment (image mode, live SAM 3): ask SAM 3 for PHRASE instead of the generic 'food' concept; 'single food item' = seg-upgrade arm C1 (use with --merge none)")
    ap.add_argument("--learned-correction", default=None, metavar="CKPT",
                    help="opt-in last stage: the run_meal-trained learned volume correction (synth_learn checkpoint .pkl); scans with >= 2 items only, volume_ml is replaced "
                         "(volume_pipeline_ml keeps the pipeline value), mass / nutrition scale with it; see results/plated_volume/FROZEN_STACK.md")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    res = run(Path(args.scan_dir), container=Path(args.container) if args.container else None,
              masks_dir=Path(args.masks) if args.masks else None,
              names=[s.strip() for s in args.names.split(",")] if args.names else None,
              nutrition=not args.no_nutrition, poses=args.poses, depth=args.depth, voxel=args.voxel,
              up_hint=ARKIT_UP if args.up == "y" else np.array([0.0, 0.0, 1.0]),
              seg3d_ckpt=Path(args.seg3d_ckpt) if args.seg3d_ckpt else None,
              repair_ids=not args.no_id_repair, smooth_radius=args.smooth_radius,
              mass_rule=args.mass_rule, weighting=args.weighting, boundary_refine=args.boundary_refine, vlm_names=args.vlm_names,
              segment=args.segment, seg_mode=args.seg_mode, linker=args.linker, volume=args.volume,
              carve_margin_k=args.carve_margin_k, carve_margin_floor_mm=args.carve_margin_floor_mm, carve_margin_mm=args.carve_margin_mm,
              pose_correct=args.pose_correct, carve_shell_mm=args.carve_shell_mm,
              carve_margin_cap_mm=args.carve_margin_cap_mm, carve_shell_taper_mm=args.carve_shell_taper_mm,
              carve_view_stride=1 if args.carve_all_views else None, carve_legacy=args.carve_legacy, carve_gate_centre=args.carve_gate_centre,
              carve_shell_model=args.carve_shell_model, carve_shell_model_scale=args.carve_shell_model_scale,
              pose_refine=args.pose_refine, pose_refine_kw=json.loads(args.pose_refine_kw), amodal_fill=args.amodal_fill,
              carve_hidden_model=args.carve_hidden_model, support_local=args.support_local if args.support_local is not None else (True if args.mask_evidence else None),
              halo_fix=args.halo_fix or args.mask_evidence, mask_carve=args.mask_carve or args.mask_evidence,
              support_local_fit=args.support_local_fit, dish_surface=args.dish_surface, dish_subtract=args.dish_subtract,
              dish_hint=({"kind": args.dish_hint.split(":")[0], **({"diameter_m": float(args.dish_hint.split(":")[1]) / 100} if ":" in args.dish_hint else {})} if args.dish_hint else None),
              fuse_stride=args.fuse_stride, fuse_min_conf=args.fuse_min_conf, sauce_layer_mm=args.sauce_layer_mm,
              partition=args.partition, merge=args.merge, merge_co_min=args.merge_co_min,
              sam_replay=Path(args.sam_replay) if args.sam_replay else None,
              mask_split=json.loads(args.mask_split) if args.mask_split is not None else None,
              generic_prompt=args.generic_prompt, learned_correction=Path(args.learned_correction) if args.learned_correction else None)
    text = json.dumps(res, indent=1)
    print(text)
    if args.out:
        Path(args.out).write_text(text)


if __name__ == "__main__":
    main()
