"""Run the shipped geometry stage (foodscan.run_meal, GT masks, oracle names, learned correction OFF) and score every item's carved volume against exact truth, component by component.

    python -m eval.surfbias_run --list LIST --out ROOT --rungs B,P,NP[,PJ,NPJ] [--tag T] [--arm stock|a_p70|oracle_s|oracle] [--kw JSON] [--caps] [--shard i --nshards n] [--limit N]

Nothing in foodscan is edited.  `foodscan.run_meal.carve_item_volume` is wrapped (a module-level name looked up at call time) to capture, per item, the carve grid
(survivors, candidates, support height field, plane basis); `foodscan.dish_surface.dish_surface` is wrapped (as in eval.dishfit_run) to capture the fused cloud for the frame
registration.  Rungs as eval.volseg_run: B shipped sensing, P GT poses, NP GT poses + noise-free depth; a trailing J adds synthetic per-frame pose jitter on top of the GT poses
(PJ, NPJ; `--jitter-lat-mm`, `--jitter-rot-deg`, `--jitter-vert-mm`: the measured residual of the shipped refinement, docs/POSE_DEPTH_REFINE.md section 2).
Frame of the truth: B uses the rigid trimmed ICP of the fused food + dish cloud onto the GT surface samples (eval.dishfit_gt.register: 1-2 mm residual, which the B budget inherits);
P / NP / PJ / NPJ use the identity (the cloud is built from GT poses, so it is in the GT frame; the ICP is run too and its offset is logged as `reg_icp_*`).
Output ROOT/<tag>/<rung>/<set>/<scene>.json  {scene, rung, reg, items: [budget rows + descriptors], run: <run_meal summary>}  (+ .caps.npz with --caps).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):    # bit-reproducibility condition (docs/SURFACE_BIAS.md section 8): ONE BLAS / OpenMP thread; effective only if set before numpy is imported
    os.environ.setdefault(_v, "1")

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

CAP_MARGIN = 20
JITTER = {"lat_mm": 1.3, "rot_deg": 0.4, "vert_mm": 0.2}


def _capture(item_pts, plane, floor, info, item_id, v_ml, views=None) -> dict | None:
    """Plain-array capture of one carve call (see eval.surfbias_budget.item_budget)."""
    g = info.get("grid")
    if g is None:
        return None
    keep, cand, occ, ii, jj, nh, uv0, vox = g
    nu, nv = occ.shape
    u, v = plane.basis()
    fb = None
    if floor is not None:
        I, J = np.meshgrid(np.arange(-CAP_MARGIN, nu + CAP_MARGIN), np.arange(-CAP_MARGIN, nv + CAP_MARGIN), indexing="ij")
        q = np.stack([uv0[0] + (I.ravel() + 0.5) * vox, uv0[1] + (J.ravel() + 0.5) * vox], 1)
        fb = np.asarray(floor(q), float).reshape(I.shape)
    cam = {}
    if views:      # camera azimuth / elevation (deg) about the item's footprint centre: inference-time view-coverage features
        cams = np.array([T[:3, 3] for _, T, _ in views])
        c0 = plane.project_2d(item_pts).mean(0)
        cu, cv = cams @ u - c0[0], cams @ v - c0[1]
        hh = plane.height(cams) - float(plane.height(item_pts).mean())
        cam = {"cam_az": np.degrees(np.arctan2(cv, cu)), "cam_el": np.degrees(np.arctan2(hh, np.hypot(cu, cv)))}
    return {**cam, "id": int(item_id), "ii": ii.astype(np.int32), "jj": jj.astype(np.int32), "nh": int(nh), "uv0": np.asarray(uv0, float), "vox": float(vox),
            "keep": keep.astype(bool), "cand": cand.astype(bool), "u": u, "v": v, "n": np.asarray(plane.normal, float), "d": float(plane.d),
            "floor_big": fb, "m": CAP_MARGIN, "shape": (int(nu), int(nv)), "v_ml": float(v_ml), "n_pts": int(len(item_pts)),
            "carve_min_votes": int(info.get("min_votes", 0))}


def _plane_capture(ipts, ref, vol_ml, v_ml, vox: float = 0.002) -> dict | None:
    """Capture of a plane-closing item (the carve gate said no): the cell-max cap prism on the carve grid with every candidate kept."""
    from foodscan.volume import _fill_nan_inside_footprint, _plan_occupancy
    plane = getattr(ref, "plane", ref)
    occ, uv0 = _plan_occupancy(ipts, plane, vox)
    ii, jj = np.nonzero(occ)
    h = ref.relative_height(ipts) if hasattr(ref, "relative_height") else plane.height(ipts)
    c = np.floor((plane.project_2d(ipts) - uv0) / vox).astype(int)
    top = np.full(occ.shape, np.nan)
    np.fmax.at(top, (c[:, 0], c[:, 1]), h)
    top = _fill_nan_inside_footprint(top)
    top = np.where(np.isnan(top), np.nanmedian(top), top)
    hs = (np.arange(int(np.ceil(float(h.max()) / vox))) + 0.5) * vox
    cand = hs[None, :] <= top[ii, jj][:, None]
    if not cand.any():
        return None
    u, v = plane.basis()
    nu, nv = occ.shape
    fb = None
    if hasattr(ref, "height_at"):
        I, J = np.meshgrid(np.arange(-CAP_MARGIN, nu + CAP_MARGIN), np.arange(-CAP_MARGIN, nv + CAP_MARGIN), indexing="ij")
        a, b = uv0[0] + (I.ravel() + 0.5) * vox, uv0[1] + (J.ravel() + 0.5) * vox
        fb = np.asarray(ref.height_at(a[:, None] * u + b[:, None] * v), float).reshape(I.shape)
    return {"id": -1, "ii": ii.astype(np.int32), "jj": jj.astype(np.int32), "nh": int(len(hs)), "uv0": np.asarray(uv0, float), "vox": float(vox),
            "keep": np.ones(int(cand.sum()), bool), "cand": cand, "u": u, "v": v, "n": np.asarray(plane.normal, float), "d": float(plane.d),
            "floor_big": fb, "m": CAP_MARGIN, "shape": (int(nu), int(nv)), "v_ml": float(v_ml), "n_pts": int(len(ipts)), "carve_min_votes": 0,
            "vol_ml": float(vol_ml)}


def save_caps(path: Path, caps: list[dict]) -> None:
    flat = {}
    for c in caps:
        for k, val in c.items():
            if val is None:
                continue
            flat[f"{c['id']}__{k}"] = np.asarray(val)
    np.savez_compressed(path, **flat)


def load_caps(path: Path) -> list[dict]:
    z = np.load(path)
    ids = sorted({int(k.split("__")[0]) for k in z.files})
    out = []
    for i in ids:
        c = {k.split("__", 1)[1]: z[k] for k in z.files if k.startswith(f"{i}__")}
        c["floor_big"] = c.get("floor_big")
        for k in ("nh", "m", "id", "carve_min_votes", "n_pts"):
            c[k] = int(c[k])
        c["shape"] = tuple(int(x) for x in c["shape"])
        c["vox"], c["d"], c["v_ml"] = float(c["vox"]), float(c["d"]), float(c["v_ml"])
        out.append(c)
    return out


def install_capture(rec: dict):
    """Wrap carve_item_volume and dish_surface; returns the restore function."""
    import foodscan.dish_surface as DSU
    import foodscan.run_meal as RM
    orig_c, orig_d, orig_r = RM.carve_item_volume, DSU.dish_surface, RM.item_volume_result
    rec["caps"] = []
    rec["plane_caps"] = []

    def carve(item_pts, plane, views, owner=None, item_id=None, **kw):
        v, info = orig_c(item_pts, plane, views, owner, item_id, **kw)
        c = _capture(item_pts, plane, kw.get("floor"), info, item_id if item_id is not None else -1, v, views)
        if c is not None:
            rec["caps"].append(c)
        return v, info

    def dish(pts, labels, plane, *a, **k):
        rec.setdefault("cloud", (np.asarray(pts, np.float32), np.asarray(labels), plane))
        return orig_d(pts, labels, plane, *a, **k)

    def ivr(volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        out = orig_r(volume_envelope_ml, item_pts, ref, name, kind, carved_ml)
        if carved_ml is None and volume_envelope_ml > 0:
            try:
                c = _plane_capture(item_pts, ref, volume_envelope_ml, out["volume_ml"])
            except Exception:                                                                   # noqa: BLE001
                c = None
            if c is not None:
                c["key"] = (round(float(volume_envelope_ml), 6), int(len(item_pts)))
                rec["plane_caps"].append(c)
        return out

    RM.carve_item_volume, DSU.dish_surface, RM.item_volume_result = carve, dish, ivr

    def restore():
        RM.carve_item_volume, DSU.dish_surface, RM.item_volume_result = orig_c, orig_d, orig_r
    return restore


def install_pin(mode: str, pin_json: Path):
    """Harness-side override (post hoc diagnostic, never an edit of foodscan): the carve margin ('margin') or margin AND the noise estimate sigma ('margin_sigma', the shell term is derived from it) are
    replaced by the values the gate measured in another run of the same scene (`pin_json`, a surfbias_run output: run.carve.margin_mm / sigma_mm).  The gate decision itself is left as the run made it."""
    import foodscan.run_meal as RM
    ref = json.loads(Path(pin_json).read_text())["run"]["carve"]
    orig = RM.carve_plan

    def carve_plan(*a, **k):
        use, margin, info = orig(*a, **k)
        margin = float(ref["margin_mm"]) / 1000.0
        info = dict(info, margin_mm=margin * 1000.0, pinned=mode, unpinned_sigma_mm=info.get("sigma_mm"))
        if mode == "margin_sigma":
            info["sigma_mm"] = float(ref["sigma_mm"])
        return use, margin, info

    RM.carve_plan = carve_plan
    return lambda: setattr(RM, "carve_plan", orig)


def smooth_pose_noise(n: int, rng, lat_mm: float, vert_mm: float, rot_deg: float, win: int = 5):
    """Temporally smooth per-frame pose error (ARKit axes, y up): white noise moving-averaged over `win` frames, then rescaled so that the rms of the lateral (x, z) translation norm is `lat_mm`,
    of the vertical translation `vert_mm`, and of the rotation-vector norm `rot_deg`.  Returns (dt (n, 3) m, rotvec (n, 3) rad)."""
    from scipy.ndimage import uniform_filter1d
    w = uniform_filter1d(rng.standard_normal((n, 6)), win, axis=0, mode="nearest")
    lat = np.sqrt(np.mean(w[:, 0] ** 2 + w[:, 2] ** 2))
    dt = np.stack([w[:, 0] / lat * lat_mm * 1e-3, w[:, 1] / np.sqrt(np.mean(w[:, 1] ** 2)) * vert_mm * 1e-3, w[:, 2] / lat * lat_mm * 1e-3], 1)
    rv = w[:, 3:6] / np.sqrt(np.mean(np.sum(w[:, 3:6] ** 2, 1))) * np.radians(rot_deg)
    return dt, rv


def install_rungs(jit: dict, smooth: dict | None = None, refit_dir: Path | None = None):
    """volseg_run.setup / rung_spec understand N and P only: strip the S (smooth pose error) and J (i.i.d. jitter) flags and apply them to the GT poses written by setup (S first, then J)."""
    from scipy.spatial.transform import Rotation as Rot

    from eval import volseg_run as V
    if getattr(V, "_surfbias_patched", False):
        return
    o_setup, o_spec = V.setup, V.rung_spec

    def setup(sd, cl, rung):
        o_setup(sd, cl, rung.replace("J", "").replace("S", "").replace("A", ""))
        if "J" not in rung and "S" not in rung and "A" not in rung:
            return
        rows = [json.loads(ln) for ln in (cl / "frames.jsonl").read_text().splitlines() if ln.strip()]
        if "A" in rung:      # PA: the shipped-refinement poses R0 (stored refit of the SAME sensor) rigidly aligned to the GT frame: the per-frame residual of the shipped pipeline without its global frame error
            from eval import posefix_poseerr as PE
            z = np.load(Path(refit_dir) / f"{sd.name}.npz", allow_pickle=False)
            Gp = np.array([r["transform"] for r in rows], float)
            E = np.array([json.loads(ln)["transform"] for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()], float)
            P0 = np.asarray(z["refined"], float) if json.loads(str(z["info"])).get("mode") == "refine" and len(z["refined"]) == len(rows) else E
            Rr, tt = PE.umeyama(P0[:, :3, 3], Gp[:, :3, 3])
            M = np.eye(4)
            M[:3, :3], M[:3, 3] = Rr, tt
            for r, T in zip(rows, P0):
                r["transform"] = (M @ T).tolist()
        seed = int(json.loads((sd / "gt.json").read_text())["scene_id"].lstrip("s") or 0)
        if "S" in rung:
            sm = smooth or {"lat_mm": 1.9, "vert_mm": 0.285, "rot_deg": 0.64, "win": 5}
            dt, rv = smooth_pose_noise(len(rows), np.random.default_rng([seed, 777]), sm["lat_mm"], sm["vert_mm"], sm["rot_deg"], int(sm.get("win", 5)))
            for r, d, v in zip(rows, dt, rv):
                T = np.array(r["transform"], float)
                T[:3, :3] = Rot.from_rotvec(v).as_matrix() @ T[:3, :3]
                T[:3, 3] += d
                r["transform"] = T.tolist()
        rng = np.random.default_rng([seed, 4242])
        out = []
        for r in rows:
            if "J" not in rung:
                out.append(r)
                continue
            T = np.array(r["transform"], float)
            rv = np.radians(jit["rot_deg"] / np.sqrt(3)) * rng.standard_normal(3)
            T[:3, :3] = Rot.from_rotvec(rv).as_matrix() @ T[:3, :3]
            s_lat = jit["lat_mm"] * 1e-3 / np.sqrt(2)
            T[:3, 3] += np.array([s_lat * rng.standard_normal(), jit["vert_mm"] * 1e-3 * rng.standard_normal(), s_lat * rng.standard_normal()])   # ARKit: y up
            r["transform"] = T.tolist()
            out.append(r)
        with open(cl / "frames.jsonl", "w") as f:
            for r in out:
                f.write(json.dumps(r) + "\n")

    V.setup, V.rung_spec = setup, (lambda name: o_spec(name.replace("J", "").replace("S", "").replace("A", "")))
    V._surfbias_patched = True


def pipeline_volume(it: dict) -> tuple[float, str]:
    """(volume, field name) the budget is scored on for BOTH paths: the geometry stage's own volume, i.e. `volume_pipeline_ml` when a learned correction replaced `volume_ml` (run_meal.apply_learned keeps the
    uncorrected value there), else `volume_ml`.  Correction-off semantics by construction, whatever `learned_correction` the run was given."""
    if it.get("volume_pipeline_ml") is not None:
        return float(it["volume_pipeline_ml"]), "volume_pipeline_ml"
    return float(it["volume_ml"]), "volume_ml"


def score_scene(sd: Path, rung: str, res: dict, rec: dict) -> dict:
    """Budget rows of every kept single-GT item of a finished run."""
    from eval import dishfit_gt as G
    from eval import surfbias_budget as B
    from eval import surfbias_truth as T
    out: dict = {"items": [], "skipped": []}
    z = np.load(sd / "gt/points.npz")
    gj = json.loads((sd / "gt.json").read_text())
    A = np.array(gj["world_to_arkit"])
    gxyz, glab = z["xyz"].astype(float), z["label"].astype(int)
    und = np.load(sd / "gt/underside.npz") if (sd / "gt/underside.npz").exists() else {}
    cloud = rec.get("cloud")
    ident = (np.eye(3), np.zeros(3))
    reg, mode = ident, "identity"
    if cloud is not None:
        pts, labels, plane0 = cloud
        try:
            R, t, resid = G.register(pts.astype(float), plane0, sd)
            out["reg_icp_t_mm"] = float(1e3 * np.linalg.norm(t))
            out["reg_icp_rot_deg"] = float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
            out["reg_icp_resid_mm"] = float(resid)
            if "P" not in rung:
                reg, mode = (R, t), "icp"
        except Exception as e:                                                                 # noqa: BLE001
            out["reg_error"] = repr(e)
    out["reg_mode"] = mode
    to_gt = lambda X: np.asarray(X, float) @ reg[0].T + reg[1]                                  # noqa: E731
    from_gt = lambda X: (np.asarray(X, float) - reg[1]) @ reg[0]                                # noqa: E731
    gm = res["gt_match"]
    gts = {int(g["id"]): g for g in gm["gt_items"] if g["scored"]}
    gitems = {int(it["id"]): it for it in gj["items"]}
    truths: dict = {}

    def truth_of(i):
        if i not in truths:
            p = gxyz[glab == i]
            truths[i] = T.ItemTruth(p, float(gitems[i]["volume_ml"]), T.world_to_arkit(und[f"hidden_{i}"], A) if f"hidden_{i}" in und else None,
                                    T.world_to_arkit(und[f"contact_{i}"], A) if f"contact_{i}" in und else None)
        return truths[i]
    carve_info = (res.get("support") or {}).get("carve") or res.get("carve") or {}
    dishes: dict = {}
    caps = {c["id"]: c for c in rec.get("caps", [])}
    for it in res["items"]:
        i = int(it["id"])
        own = [g for g in gm["items"].get(str(i), {}).get("gt_ids", []) if g in gts]
        plane_path = i not in caps
        cap = caps.get(i)
        if plane_path:
            key = (round(float(it.get("volume_envelope_ml") or 0.0), 6), int(it.get("n_points") or 0))
            cap = next((c for c in rec.get("plane_caps", []) if c["key"] == key), None)
        if len(own) != 1 or cap is None:
            out["skipped"].append({"id": i, "why": f"n_gt={len(own)}" if len(own) != 1 else "no capture"})
            continue
        gid = own[0]
        tr = truth_of(gid)
        key = round(cap["d"], 7)
        if key not in dishes:
            from foodscan.volume import Plane
            dishes[key] = G.GtDish(sd, Plane(cap["n"], cap["d"]), reg)
        dish = dishes[key]
        others = [(g, gxyz[glab == g]) for g in gts if g != gid]
        v_pipe, v_field = pipeline_volume(it)
        if plane_path:   # no carve: survivors = the cap prism; the mesh prism and the underside correction are separate scalars
            cap_ml = float(cap["keep"].sum() * cap["vox"] ** 3 * 1e6)
            sc = {"carve_raw_ml": cap_ml, "carve_model_ml": None, "hidden_ml": cap["vol_ml"] - v_pipe, "mesh_minus_cap_ml": cap["vol_ml"] - cap_ml,
                  "v_final_ml": v_pipe, "gt_ml": float(gts[gid]["volume_ml"])}
        else:
            sc = {"carve_raw_ml": it.get("carve_raw_ml"), "carve_model_ml": it.get("carve_model_ml"), "hidden_ml": it.get("hidden_ml"),
                  "v_final_ml": v_pipe, "gt_ml": float(gts[gid]["volume_ml"])}
        row = B.item_budget(cap, tr, others, gid, to_gt, from_gt, dish, sc)
        P = from_gt(tr.pts)
        hh = P @ cap["n"] + cap["d"] - dish(np.stack([P @ cap["u"], P @ cap["v"]], 1))
        from scipy.spatial import ConvexHull
        try:
            hull = float(ConvexHull(tr.pts).volume * 1e6)
        except Exception:                                                                       # noqa: BLE001
            hull = float("nan")
        row.update(path="plane" if plane_path else "carve", scored_volume_field=v_field, learned_applied=bool(it.get("learned_applied")), name=it.get("name"), kind=gj["container"].get("kind"), true_height_mm=float(1e3 * hh.max()), true_height_p95_mm=float(1e3 * np.percentile(hh, 95)),
                   hf=it.get("hull_feat"), food_kind=it.get("kind"), iface_cm2=it.get("carve_interface_cm2"), sigma_mm=carve_info.get("sigma_mm"), margin_mm=carve_info.get("margin_mm"), hull_ml=hull, convexity=float(gts[gid]["volume_ml"] / hull) if hull == hull and hull > 0 else None, truth_cal=tr.cal,
                   touch=float(gm["items"][str(i)].get("touch", 0.0)), n_cam_votes=cap["carve_min_votes"], mask_support=(it.get("support_local") or {}),
                   shell_hidden_check=None if it.get("carve_raw_ml") is None else float(it["carve_raw_ml"] - row["survivors_ml"]))
        out["items"].append(row)
    return out


def run_scene(sd: Path, sset: str, rung: str, out_root: Path, tag: str, kw: dict, keep_caps: bool, jit: dict, arm: str = "stock", pin: str | None = None, pin_root: Path | None = None,
              smooth: dict | None = None, refit_dir: Path | None = None) -> dict:
    from eval import volseg_run as V
    install_rungs(jit, smooth, refit_dir)
    rec: dict = {}
    restore = install_capture(rec)
    restore_arm = None
    restore_pin = install_pin(pin, Path(pin_root) / sset / f"{sd.name}.json") if pin else None
    kw = dict(kw)
    try:
        if arm != "stock":      # dish-surface arm of eval.dishfit_arms through run_meal's python-only dish_fn hook; the wrapper records the fused cloud (dish_surface is not called then)
            import tempfile

            from eval.dishfit_run import make_hook
            fn, restore_arm = make_hook(arm, sd, Path(tempfile.mkdtemp()) / "d.npz", {})
            if fn is not None:
                def fn2(pts, labels, plane, _fn=fn):
                    rec.setdefault("cloud", (np.asarray(pts, np.float32), np.asarray(labels), plane))
                    return _fn(pts, labels, plane)
                kw["dish_fn"] = fn2
        res = V.run_one(sd, sset, rung, "gt", None, out_root, tag, kw, None, None, "sam", 3.0)
    finally:
        restore()
        if restore_arm:
            restore_arm()
        if restore_pin:
            restore_pin()
    t0 = time.time()
    sc = score_scene(sd, rung, res, rec)
    carve = (res.get("support") or {}).get("carve") or res.get("carve") or {}
    summary = {"seconds": res.get("seconds"), "score_seconds": round(time.time() - t0, 1), "pipeline_version": res.get("pipeline_version"),
               "items_run": [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_pipeline_ml", "carve_raw_ml", "carve_model_ml", "hidden_ml", "footprint_cm2",
                                                      "height_mm", "n_points")} for it in res["items"]],
               "carve": carve, "support": {k: v for k, v in (res.get("support") or {}).items() if k in ("mode", "tilt_deg", "gravity_fallback", "dish_surface")}}
    if keep_caps and rec.get("caps"):
        p = out_root / tag / rung / sset / f"{sd.name}.caps.npz"
        p.parent.mkdir(parents=True, exist_ok=True)
        save_caps(p, rec["caps"])
    return {"scene": sd.name, "set": sset, "rung": rung, "tag": tag, "arm": arm, "kw": {k: v for k, v in kw.items() if k != "dish_fn"}, **sc, "run": summary}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--tag", default="stock")
    ap.add_argument("--arm", default="stock", help="dish arm of eval.dishfit_arms (stock = shipped; a_p70, oracle_s, oracle, ...)")
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--pin", default=None, choices=["margin", "margin_sigma"], help="post hoc diagnostic: pin the carve margin (and sigma) to the values of --pin-root")
    ap.add_argument("--pin-root", type=Path, default=None, help="<out>/<tag>/<rung> directory of the run whose margin is pinned (holds <set>/<scene>.json)")
    ap.add_argument("--caps", action="store_true")
    ap.add_argument("--jitter-lat-mm", type=float, default=JITTER["lat_mm"])
    ap.add_argument("--jitter-rot-deg", type=float, default=JITTER["rot_deg"])
    ap.add_argument("--jitter-vert-mm", type=float, default=JITTER["vert_mm"])
    ap.add_argument("--smooth-lat-mm", type=float, default=1.9, help="rungs with an S: rms lateral translation of the temporally smooth pose error")
    ap.add_argument("--smooth-vert-mm", type=float, default=0.285)
    ap.add_argument("--smooth-rot-deg", type=float, default=0.64)
    ap.add_argument("--smooth-win", type=int, default=5)
    ap.add_argument("--refit-dir", type=Path, default=None, help="rungs with an A (PA): directory of the stored shipped-refinement poses of this sensor (<scene>.npz, eval.posefix_poseerr refit format)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    kw = json.loads(a.kw)
    jit = {"lat_mm": a.jitter_lat_mm, "rot_deg": a.jitter_rot_deg, "vert_mm": a.jitter_vert_mm}
    smooth = {"lat_mm": a.smooth_lat_mm, "vert_mm": a.smooth_vert_mm, "rot_deg": a.smooth_rot_deg, "win": a.smooth_win}
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        for rung in a.rungs.split(","):
            f = a.out / a.tag / rung / sset / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                res = run_scene(sd, sset, rung, a.out, a.tag, kw, a.caps, jit, a.arm, a.pin, a.pin_root, smooth, a.refit_dir)
            except Exception as e:                                                             # noqa: BLE001
                res = {"scene": sd.name, "set": sset, "rung": rung, "tag": a.tag, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(res, default=float))
            os.replace(tmp, f)
            print(sset, sd.name, a.tag, rung, "ERROR " + res["error"] if "error" in res else f"ok items={len(res['items'])} skipped={len(res['skipped'])}", flush=True)


if __name__ == "__main__":
    main()
