"""gsrecon: optimisation-based reconstruction methods as arms of the posefix harness, and the fast geometry-only evaluation.

    python -m eval.gsr_arms geom --list LIST --out DIR --method diffvox [--cfg JSON] [--init exported|shipped] [--nframes N] [--shard i --nshards n] [--no-plane]
        per scene: optimise, then pose error vs GT (raw / rigid), global up error, Sim(3) scale + up drift vs the initial poses, depth error vs gt/depth_clean (overall, food edge, plate interior),
        the support plane the pipeline would fit on the fused cloud (tilt, height offset at the dish centre), runtime and GPU memory -> DIR/<scene>.json (+ poses npz)
    volume runs go through the harness:  python -m eval.posefix_harness run --arm gsr_dv_p|gsr_dv_pr|gsr_dv_pd|gsr_dv_pdr ...  with GSR_CFG (JSON of Cfg overrides), GSR_INIT, GSR_NFRAMES in the environment.

Arm ids (method `dv` = gsr_diffvox):  _p  refined poses, raw LiDAR depth, shipped refinement OFF;   _pr  refined poses, shipped refinement ON on top;
                                      _pd refined poses + rendered (hybrid) depth, refinement OFF;   _pdr both, refinement ON.
Initial poses: `exported` (ARKit, what the app records) or `shipped` (the shipped refinement's stored output; DEV scenes only).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np

from eval import gsr_common as C
import sys

from eval import posefix_harness as _H

# `python -m eval.posefix_harness run` executes the harness as __main__: its CLI reads THAT module's ARMS (same fix as posefix_arm_level).
_main = sys.modules.get("__main__")
H = _main if (_main is not None and hasattr(_main, "ARMS") and hasattr(_main, "register")) else _H

OPT_ENV = ("GSR_CFG", "GSR_INIT", "GSR_NFRAMES", "GSR_METHOD")


def env_opts() -> dict:
    return {"cfg": json.loads(os.environ.get("GSR_CFG", "{}") or "{}"), "init": os.environ.get("GSR_INIT", "exported"),
            "nframes": int(os.environ["GSR_NFRAMES"]) if os.environ.get("GSR_NFRAMES") else None, "method": os.environ.get("GSR_METHOD", "diffvox")}


def build_cfg(overrides: dict):
    from eval import gsr_diffvox as D
    cfg = D.Cfg()
    for k, v in overrides.items():
        assert hasattr(cfg, k), k
        setattr(cfg, k, tuple(tuple(x) for x in v) if k == "levels" else v)
    return cfg


class _Stop(Exception):
    pass


def refit_gt(sd: Path, root: Path) -> dict:
    """The shipped pose refinement exactly as run_meal calls it (rung B, GT masks, merge none), captured and stopped before fusion (posefix_poseerr.refit_one with GT masks instead of a SAM replay):
    refined poses (ARKit c2w, frames.jsonl order; the exported ones when the self-check refused) + info."""
    from eval import volseg_run as VR
    from foodscan.run_meal import run
    import foodscan.pose_refine as PR
    cl = Path(root) / "work" / "refit" / sd.name
    VR.setup(sd, cl, "B")
    box: dict = {}
    orig = PR.pose_refine

    def cap(scan, **kw):
        t = time.time()
        out, info = orig(scan, **kw)
        box.update(out=out, info=info, secs=time.time() - t, idx=[f.index for f in scan.frames])
        raise _Stop

    PR.pose_refine = cap
    try:
        run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", merge="none", volume="auto")
    except _Stop:
        pass
    finally:
        PR.pose_refine = orig
    import shutil
    shutil.rmtree(cl, ignore_errors=True)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    E = np.array([r["transform"] for r in rows], float)
    if "out" not in box:
        return {"refined": E, "info": {"mode": "none"}, "secs": 0.0}
    inv = np.linalg.inv(H.ARKIT_TO_CV)
    ref = np.array([box["out"][i] @ inv for i in box["idx"]])
    ok = box["info"].get("mode") == "refine" and len(ref) == len(E)
    return {"refined": ref if ok else E, "info": box["info"], "secs": box["secs"]}


def cmd_refit(a) -> None:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for sset, sd in H.read_list(Path(a.list), a.shard, a.nshards):
        f = out / f"{sd.name}.npz"
        if f.exists():
            continue
        try:
            r = refit_gt(sd, out)
            np.savez_compressed(f, refined=r["refined"], info=np.array(json.dumps(r["info"], default=float)), secs=r["secs"])
            print(sd.name, "refit", r["info"].get("mode"), f"{r['secs']:.0f}s", flush=True)
        except Exception as e:                                                           # noqa: BLE001
            print(sd.name, "ERROR", repr(e), traceback.format_exc()[-800:], flush=True)


def init_poses(scan_dir, kind: str) -> np.ndarray:
    if kind.startswith("cache:"):
        z = np.load(Path(kind[6:]) / f"{Path(scan_dir).name}.npz")
        return np.array(z["refined"], float)
    if kind == "exported":
        return np.array([json.loads(ln)["transform"] for ln in Path(scan_dir, "frames.jsonl").read_text().splitlines() if ln.strip()], float)
    if kind == "shipped":
        return H.shipped_refined_poses(scan_dir)
    raise ValueError(kind)


def optimise(scan_dir, opts: dict, device: str = "cuda") -> dict:
    """Run the chosen method on a scan dir (all frames, or `nframes` evenly spaced for the optimisation; the other frames keep their initial poses).  -> result dict of gsr_diffvox.run plus
    `P_all` (poses for every frame, frames.jsonl order), `depth_all` (index -> dense depth, only for the optimised frames), `sc`."""
    from eval import gsr_diffvox as D
    P0 = init_poses(scan_dir, opts.get("init", "exported"))
    sc = C.load_scene(scan_dir, poses=P0, n_frames=opts.get("nframes"))
    if opts.get("method", "diffvox") == "gs2d":
        from eval import gsr_gs2d as G
        cfg2 = G.Cfg2()
        for k, v in opts.get("cfg", {}).items():
            assert hasattr(cfg2, k), k
            setattr(cfg2, k, v)
        res = G.run(sc, cfg2, device=device, log=lambda r: None)
    else:
        cfg = build_cfg(opts.get("cfg", {}))
        res = D.run(sc, cfg, device=device, log=lambda r: None)
    rows = [json.loads(ln) for ln in Path(scan_dir, "frames.jsonl").read_text().splitlines() if ln.strip()]
    res["P_all"] = C.poses_full(rows, sc.index, res["poses"], P0)
    res["P_init"] = P0
    res["sc"] = sc
    res["rows"] = rows
    return res


# ------------------------------------------------------------------ depth metrics by region
def region_masks(src: Path, index: int, dsize: tuple) -> dict:
    """Food / food edge / plate-interior / table masks at the depth grid from the GT masks of the source scan (nearest-neighbour downsample of the RGB-size masks)."""
    from PIL import Image
    w, h = dsize

    def rd(sub):
        p = src / "gt" / sub / f"{index:06d}.png"
        if not p.exists():
            return None
        return np.asarray(Image.open(p).resize((w, h), Image.NEAREST))
    food = rd("masks")
    cont = rd("container")
    from scipy.ndimage import binary_dilation, binary_erosion
    food = (food > 0) if food is not None else np.zeros((h, w), bool)
    cont = (cont > 0) if cont is not None else np.zeros((h, w), bool)
    edge = binary_dilation(food, iterations=2) & ~binary_erosion(food, iterations=2)
    plate = cont & ~binary_dilation(food, iterations=3)
    plate = binary_erosion(plate, iterations=2)
    return {"food": food, "edge": edge, "plate": plate, "all": np.ones((h, w), bool)}


def depth_region_errors(src: Path, sc, depth, min_conf: int = 1) -> dict:
    """Median |error| and signed bias (mm) of `depth` (n,h,w, optimised frames) vs gt/depth_clean on pixels valid in both, overall / food / food edge / plate interior; medians over frames."""
    acc = {}
    for k, i in enumerate(sc.index):
        h, w = depth[k].shape
        clean = np.fromfile(src / "gt/depth_clean" / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
        ok0 = np.isfinite(depth[k]) & (depth[k] > 0) & np.isfinite(clean) & (clean > 0) & (sc.conf[k] >= min_conf)
        for name, m in region_masks(src, i, (w, h)).items():
            ok = ok0 & m
            if ok.sum() < 20:
                continue
            e = (depth[k][ok].astype(np.float64) - clean[ok]) * 1e3
            a = acc.setdefault(name, ([], []))
            a[0].append(float(np.median(np.abs(e))))
            a[1].append(float(np.median(e)))
    return {k: {"med_abs_mm": float(np.median(v[0])), "bias_mm": float(np.median(v[1])), "n_frames": len(v[0])} for k, v in acc.items()}


# ------------------------------------------------------------------ geometry-only evaluation
def eval_scene(scan_dir: Path, out: Path, opts: dict, do_plane: bool = True) -> dict:
    import torch
    scene = Path(scan_dir).name
    src = H.source_of(scan_dir)
    G = C.gt_poses(scan_dir)
    t0 = time.time()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    res = optimise(scan_dir, opts)
    sc, P_all, P0 = res["sc"], res["P_all"], res["P_init"]
    sel = [k for k, r in enumerate(res["rows"]) if int(r["index"]) in set(sc.index)]
    r = {"scene": scene, "opts": opts, "n_frames_used": len(sel), "seconds": res["seconds"], "gpu_mb": res["gpu_mb"], "box": res["box"], "hist_last": res["hist"][-1] if res["hist"] else None}
    r["pose_init"] = C.pose_error(P0[sel], G[sel])
    r["pose_final"] = C.pose_error(P_all[sel], G[sel])
    r["pose_final_unanchored"] = C.pose_error(res["poses_raw"], G[sel])
    r["up_err_init_deg"] = C.global_up_error_deg(P0[sel], G[sel])
    r["up_err_final_deg"] = C.global_up_error_deg(P_all[sel], G[sel])
    r["drift_vs_init"] = C.frame_drift(P_all[sel], P0[sel])
    r["drift_vs_gt_init"] = C.frame_drift(P0[sel], G[sel])
    r["drift_vs_gt_final"] = C.frame_drift(P_all[sel], G[sel])
    r["drift_unanchored_vs_init"] = C.frame_drift(res["poses_raw"], P0[sel])
    r["depth_raw"] = depth_region_errors(src, sc, sc.depth)
    r["depth_rendered"] = depth_region_errors(src, sc, res["depth"])
    r["render_ok_frac"] = float(np.mean(res["render_ok"]))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{scene}.npz", P_all=P_all, P_init=P0, poses_raw=res["poses_raw"], depth=res["depth"].astype(np.float32), index=np.array(sc.index))
    if do_plane:
        work = out / "work" / scene
        for tag, P, dep in (("init", P0, None), ("final_rawdepth", P_all, None), ("final_rendered", P_all, res["depth"])):
            try:
                v = H.make_variant(scan_dir, work / tag / scene, poses=P if tag != "init" else None,
                                   depth_dir=C.write_depth_dir(work / tag / "d", res["rows"], {int(rr["index"]): (dep[sc.index.index(int(rr["index"]))] if int(rr["index"]) in sc.index else np.fromfile(Path(scan_dir) / "depth" / f"{int(rr['index']):06d}.f32", "<f4").reshape(sc.depth_size[::-1])) for rr in res["rows"]}) if dep is not None else None)
                r.setdefault("plane", {})[tag] = C.plane_metrics(v, P if tag != "init" else P0)
            except Exception as e:                                                       # noqa: BLE001
                r.setdefault("plane", {})[tag] = {"error": repr(e), "tb": traceback.format_exc()[-600:]}
        import shutil
        shutil.rmtree(work, ignore_errors=True)
    r["total_seconds"] = time.time() - t0
    (out / f"{scene}.json").write_text(json.dumps(r, default=float))
    return r


def cmd_posecheck(a) -> None:
    """Recompute the pose metrics of cached geom outputs against the correct GT (dense subset variants): init vs final, up error, scale vs GT."""
    out = {}
    for sset, sd in H.read_list(Path(a.list)):
        f = Path(a.geom) / f"{sd.name}.npz"
        if not f.exists():
            continue
        z = np.load(f)
        G = C.gt_poses(sd)
        P0, P1 = z["P_init"], z["P_all"]
        out[sd.name] = {"init": C.pose_error(P0, G), "final": C.pose_error(P1, G), "up_init": C.global_up_error_deg(P0, G), "up_final": C.global_up_error_deg(P1, G),
                        "scale_gt_init": C.frame_drift(P0, G)["scale_pct"], "scale_gt_final": C.frame_drift(P1, G)["scale_pct"], "exported": C.pose_error(init_poses(sd, "exported"), G)}
        print(sd.name, "exported %.2f/%.3f  init %.2f/%.3f -> final %.2f/%.3f (mm/deg rigid)" % (out[sd.name]["exported"]["rigid_t_med"], out[sd.name]["exported"]["rigid_r_med"], out[sd.name]["init"]["rigid_t_med"], out[sd.name]["init"]["rigid_r_med"],
              out[sd.name]["final"]["rigid_t_med"], out[sd.name]["final"]["rigid_r_med"]), flush=True)
    Path(a.out).write_text(json.dumps(out, default=float))


def cmd_real(a) -> None:
    """Real scans (no GT): optimise from the recorded ARKit poses and report what moved (pose deltas, scale / up drift of the optimised frame, rendered vs raw depth, loss history)."""
    import torch
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    opts = {"cfg": json.loads(a.cfg), "init": "exported", "nframes": a.nframes, "method": a.method}
    for sd in [Path(x) for x in a.scans]:
        t0 = time.time()
        res = optimise(sd, opts)
        sc, P0 = res["sc"], res["P_init"]
        sel = [k for k, r in enumerate(res["rows"]) if int(r["index"]) in set(sc.index)]
        P1, Praw = res["P_all"][sel], res["poses_raw"]
        dt = np.linalg.norm(P1[:, :3, 3] - P0[sel][:, :3, 3], axis=1) * 1e3
        from eval import posefix_poseerr as PE
        dr = PE.rot_angle_deg(P1[:, :3, :3], P0[sel][:, :3, :3])
        dif = np.abs(res["depth"] - sc.depth)[(sc.depth > 0) & (sc.conf >= 1)] * 1e3
        r = {"scan": sd.name, "n_frames": len(sel), "opts": opts, "seconds": res["seconds"], "gpu_mb": res["gpu_mb"], "delta_t_mm": {"median": float(np.median(dt)), "max": float(dt.max())},
             "delta_r_deg": {"median": float(np.median(dr)), "max": float(dr.max())}, "drift_unanchored": C.frame_drift(Praw, P0[sel]), "render_ok_frac": float(np.mean(res["render_ok"])),
             "rendered_minus_raw_depth_mm": {"median_abs": float(np.median(dif)), "p90_abs": float(np.percentile(dif, 90))}, "hist": res["hist"][::3] + res["hist"][-1:]}
        (out / f"{sd.name}.json").write_text(json.dumps(r, default=float))
        np.savez_compressed(out / f"{sd.name}.npz", P_all=res["P_all"], P_init=P0, depth=res["depth"], index=np.array(sc.index))
        print(sd.name, f"ok {time.time() - t0:.0f}s dT med {r['delta_t_mm']['median']:.2f} mm dR med {r['delta_r_deg']['median']:.3f} deg  scale {r['drift_unanchored']['scale_pct']:+.3f}% updrift {r['drift_unanchored']['up_drift_deg']:.2f}", flush=True)


def cmd_geom(a) -> None:
    out = Path(a.out)
    opts = {"cfg": json.loads(a.cfg), "init": a.init, "nframes": a.nframes, "method": a.method}
    (out).mkdir(parents=True, exist_ok=True)
    (out / "opts.json").write_text(json.dumps(opts))
    for sset, sd in H.read_list(Path(a.list), a.shard, a.nshards):
        if a.only and sd.name not in a.only.split(","):
            continue
        if (out / f"{sd.name}.json").exists() and not a.force:
            continue
        t = time.time()
        try:
            r = eval_scene(sd, out, opts, do_plane=not a.no_plane)
            pf, pi = r["pose_final"], r["pose_init"]
            print(sd.name, f"ok {time.time() - t:.0f}s rigid t {pi['rigid_t_med']:.2f}->{pf['rigid_t_med']:.2f} mm r {pi['rigid_r_med']:.3f}->{pf['rigid_r_med']:.3f} deg  up {r['up_err_init_deg']:.2f}->{r['up_err_final_deg']:.2f} "
                  f"scale {r['drift_unanchored_vs_init']['scale_pct']:+.3f}%", flush=True)
        except Exception as e:                                                           # noqa: BLE001
            print(sd.name, "ERROR", repr(e), traceback.format_exc()[-1200:], flush=True)


# ------------------------------------------------------------------ harness arms
def _make_arm(use_depth: bool, refine: bool):
    def arm(scan_dir: Path, work: Path, ctx: dict) -> H.ArmOut:
        opts = env_opts()
        res = optimise(scan_dir, opts)
        sc, P_all, rows = res["sc"], res["P_all"], res["rows"]
        depth_dir = None
        if use_depth:
            full = {}
            for rr in rows:
                i = int(rr["index"])
                full[i] = res["depth"][sc.index.index(i)] if i in sc.index else np.fromfile(Path(scan_dir) / "depth" / f"{i:06d}.f32", "<f4").reshape(sc.depth_size[::-1])
            depth_dir = C.write_depth_dir(Path(work).parent / "gsr_depth", rows, full)
        v = H.make_variant(scan_dir, work, poses=P_all, depth_dir=depth_dir, meta={"gsr": {"opts": opts, "seconds": res["seconds"]}})
        G = H.scene_poses(scan_dir)["G"]
        info = {"seconds": res["seconds"], "gpu_mb": res["gpu_mb"], "opts": opts, "drift_unanchored_vs_init": C.frame_drift(res["poses_raw"], res["P_init"][[k for k, r_ in enumerate(rows) if int(r_["index"]) in set(sc.index)]]),
                "up_err_final_deg": C.global_up_error_deg(P_all, G), "up_err_init_deg": C.global_up_error_deg(res["P_init"], G), "render_ok_frac": float(np.mean(res["render_ok"]))}
        return H.ArmOut(v, pose_refine=refine, info=info)
    return arm


for _name, _d, _r in (("gsr_dv_p", False, False), ("gsr_dv_pr", False, True), ("gsr_dv_pd", True, False), ("gsr_dv_pdr", True, True)):
    H.register(_name)(_make_arm(_d, _r))


if os.environ.get("GSR_MASKS") == "gt":                                # GT instance masks instead of the SAM replay (dense tdsim scenes have no SAM dump)
    from eval import volseg_run as _VR
    _run_one = _VR.run_one

    def _run_one_gt(sd, sset, rung, masks, dump, root, tag, kw_extra, ckpt, seg_dir, joint_base, joint_mm):
        return _run_one(sd, sset, rung, "gt", None, root, tag, kw_extra, ckpt, None, "gt", joint_mm)
    _VR.run_one = _run_one_gt


# ------------------------------------------------------------------ arms that read a cached optimisation (GPU stage = `geom`, CPU stage = volume run in parallel)
def _make_cache_arm(use_depth: bool, refine: bool, level: bool):
    def arm(scan_dir: Path, work: Path, ctx: dict) -> H.ArmOut:
        cache = Path(os.environ["GSR_CACHE"])
        z = np.load(cache / f"{Path(scan_dir).name}.npz")
        rows = [json.loads(ln) for ln in Path(scan_dir, "frames.jsonl").read_text().splitlines() if ln.strip()]
        P_all, index = np.array(z["P_all"], float), [int(i) for i in z["index"]]
        depth_dir = None
        if use_depth:
            full = {}
            for rr in rows:
                i = int(rr["index"])
                full[i] = z["depth"][index.index(i)] if i in index else np.fromfile(Path(scan_dir) / "depth" / f"{i:06d}.f32", "<f4").reshape(int(rr["depthHeight"]), int(rr["depthWidth"]))
            depth_dir = C.write_depth_dir(Path(work).parent / "gsr_depth", rows, full)
        info = {"cache": str(cache)}
        v = H.make_variant(scan_dir, work, poses=P_all, depth_dir=depth_dir, meta={"gsr_cache": str(cache), "level": level})
        if level:
            from eval import posefix_arm_level as L
            pts = L.fused_cloud(v, P_all)
            est = L.estimate_up(pts, "g1")
            P1, M, linfo = L.level_poses(P_all, est)
            info["level"] = linfo
            if not linfo["refused"]:
                v = H.make_variant(scan_dir, work, poses=P1, depth_dir=depth_dir, meta={"gsr_cache": str(cache), "level": True})
            P_all = P1
        G = H.scene_poses(scan_dir)["G"]
        info.update(up_err_final_deg=C.global_up_error_deg(P_all, G), pose=C.pose_error(P_all, G))
        return H.ArmOut(v, pose_refine=refine, info=info)
    return arm


for _p, _d, _r in (("p", False, False), ("pr", False, True), ("pd", True, False), ("pdr", True, True)):
    for _l in (False, True):
        H.register(f"gsrc_{_p}{'_l' if _l else ''}")(_make_cache_arm(_d, _r, _l))


def _arm_decomp(kind: str):
    """Decomposition arms (what the volume stage reacts to): `gtpd` = GT poses + the cached rendered depth; `pc` = the cached poses + the noise-free depth gt/depth_clean."""
    def arm(scan_dir: Path, work: Path, ctx: dict) -> H.ArmOut:
        cache = Path(os.environ["GSR_CACHE"])
        z = np.load(cache / f"{Path(scan_dir).name}.npz")
        rows = [json.loads(ln) for ln in Path(scan_dir, "frames.jsonl").read_text().splitlines() if ln.strip()]
        index = [int(i) for i in z["index"]]
        src = H.source_of(scan_dir)
        if kind == "gtpd":
            full = {int(r["index"]): z["depth"][index.index(int(r["index"]))] for r in rows}
            v = H.make_variant(scan_dir, work, poses=H.scene_poses(scan_dir)["G"], depth_dir=C.write_depth_dir(Path(work).parent / "gsr_depth", rows, full))
        else:
            full = {int(r["index"]): np.fromfile(src / "gt/depth_clean" / f"{int(r['index']):06d}.f32", "<f4").reshape(int(r["depthHeight"]), int(r["depthWidth"])) for r in rows}
            v = H.make_variant(scan_dir, work, poses=np.array(z["P_all"], float), depth_dir=C.write_depth_dir(Path(work).parent / "gsr_depth", rows, full))
        return H.ArmOut(v, pose_refine=False, info={"kind": kind})
    return arm


H.register("gsrc_gtpd")(_arm_decomp("gtpd"))
H.register("gsrc_pc")(_arm_decomp("pc"))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("geom")
    g.add_argument("--list", required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--method", default="diffvox")
    g.add_argument("--cfg", default="{}")
    g.add_argument("--init", default="exported")
    g.add_argument("--nframes", type=int, default=None)
    g.add_argument("--shard", type=int, default=0)
    g.add_argument("--nshards", type=int, default=1)
    g.add_argument("--no-plane", action="store_true")
    g.add_argument("--only", default="")
    g.add_argument("--force", action="store_true")
    q = sub.add_parser("real")
    q.add_argument("--scans", nargs="+", required=True)
    q.add_argument("--out", required=True)
    q.add_argument("--nframes", type=int, default=24)
    q.add_argument("--cfg", default="{}")
    q.add_argument("--method", default="diffvox")
    pc = sub.add_parser("posecheck")
    pc.add_argument("--list", required=True)
    pc.add_argument("--geom", required=True)
    pc.add_argument("--out", required=True)
    r = sub.add_parser("refit")
    r.add_argument("--list", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    {"geom": cmd_geom, "refit": cmd_refit, "real": cmd_real, "posecheck": cmd_posecheck}[a.cmd](a)


if __name__ == "__main__":
    main()
