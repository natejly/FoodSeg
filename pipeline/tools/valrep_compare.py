"""VAL repeat captures: the validation numbers of docs/VAL_REPEAT.md section 2 (two scenes first).  Numbers only, no picture is made.

For a repeat (scene, rep) it measures, against the existing T2 capture (capture 1) and the stock capture:
  * path        start-azimuth offset, camera-centre / viewing-direction difference after undoing that offset (= the difference of the hand-held jitter), nearest-camera distance between the two paths, the scan-wide
                path descriptors that must NOT change (ring elevation / distance / arc / duration), and the same numbers for the stock-vs-T2 pair (identical orbit frames) as the reference of "not a copy"
  * drift       the exported-pose drift realisations (translation mm, rotation deg per frame) of repeat vs T2, repeat vs stock, T2 vs stock (identical on the shared 24 frames: the reference), rep2 vs rep3
  * noise       marginal depth-noise statistics of both captures; and a CONTROL on the repeat's own kept raw frames, finalized again with another realisation (`control`: same camera path, same clean depth): the
                noisy-depth error of the two realisations is partly shared (the persistent bias parameters are held) and partly independent (the fresh per-frame part), measured pixel by pixel and compared with the same
                measurement on the stock / T2 pair of the existing capture (same device, independent per-frame noise draws on the shared frames)
  * persistent  the sensor-fixed pattern (mean per-pixel error over the frames) and the world-frame bias field (mean error binned in world coordinates) of repeat vs T2 across the two DIFFERENT camera paths, against a
                negative control (the same raw frames finalized with another `field_seed`): the held persistent bias must correlate, a different field must not
  * scene       the composed spec equals the existing T2 spec beyond the camera path; the labelled ground-truth surface samples are identical; the ground-truth samples projected through each capture's TRUE poses
                carry the label of the instance mask in both captures (agreement rates), i.e. the masks of both captures describe the same 3-D scene
    python -m tools.valrep_compare control --root $S/valrep --sid s992200 --rep 2 --out $S/valrep/valcheck
    python -m tools.valrep_compare analyze --root $S/valrep --sid s992200 --rep 2 [--rep 3] --check $S/valrep/valcheck --out DIR
    python -m tools.valrep_compare report  --dir DIR --out results/valrep
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

STOCK_ROOT_DEFAULT = None


def read_json(p) -> dict:
    return json.loads(Path(p).read_text())


def rows_of(scan) -> list[dict]:
    return [json.loads(ln) for ln in (Path(scan) / "frames.jsonl").read_text().splitlines() if ln.strip()]


def fp(scan, i: int, kind: str) -> Path:
    n = f"{i:06d}"
    return {"depth": Path(scan) / "depth" / f"{n}.f32", "conf": Path(scan) / "conf" / f"{n}.u8", "clean": Path(scan) / "gt" / "depth_clean" / f"{n}.f32", "rgb": Path(scan) / "rgb" / f"{n}.jpg",
            "seg": Path(scan) / "gt" / "seg_ids" / f"{n}.png"}[kind]


def depth(scan, i, kind="depth") -> np.ndarray:
    return np.fromfile(fp(scan, i, kind), "<f4").reshape(192, 256)


def conf(scan, i) -> np.ndarray:
    return np.fromfile(fp(scan, i, "conf"), np.uint8).reshape(192, 256)


def q(v) -> dict | None:
    v = [float(x) for x in v if x is not None and np.isfinite(x)]
    if not v:
        return None
    a = np.sort(v)
    f = lambda p: float(a[min(len(a) - 1, int(p * (len(a) - 1) + 0.5))])      # noqa: E731
    return {"n": len(a), "min": float(a[0]), "p25": f(0.25), "median": f(0.5), "p75": f(0.75), "max": float(a[-1])}


def smooth_mask(z: np.ndarray, tol: float = 0.003) -> np.ndarray:
    """Pixels with a noise-free depth whose 3 x 3 neighbourhood spans less than `tol` metres: away from depth discontinuities, where the simulated error is the smooth sensor field + the per-frame part (no edge ramp, bleed or
    lateral-jitter effects, which are deterministic functions of the geometry and would make any two captures of the same scene look alike)."""
    from scipy import ndimage
    v = z > 0
    mx = ndimage.maximum_filter(z, 3)
    mn = ndimage.minimum_filter(np.where(v, z, np.inf), 3)
    return v & np.isfinite(mn) & ((mx - mn) < tol)


# ------------------------------------------------------------------------------------------------------------------------ control: the repeat's raw frames, finalized again
def control(root, sid: str, rep: int, out, noise_profile: str = "iphone_v2") -> dict:
    """Two controls on the KEPT raw frames of repeat `rep` (CPU): `ctl_real` = the repeat's own finalizer with another realisation (stream of the reserved repeat index, same device), `ctl_field` = the same with
    another persistent bias field (`field_seed` + 1).  Both write a scan under OUT/repK/<label>/scans/<sid> (spec in OUT/repK/<label>/specs/<sid>) with the repeat's camera path and clean depth."""
    from eval import valrep as V
    from synth import finalize as F
    root, out = Path(root), Path(out)
    arm = V.rep_arm(rep)
    scan, spec_dir, raw = root / arm / "scans" / sid, root / arm / "specs" / sid, root / arm / "raw" / sid
    gt = read_json(scan / "gt.json")
    scene_seed = int(gt["provenance"]["valrep"]["scene_seed"])
    prov0 = {k: v for k, v in gt["provenance"].items() if k in ("scene_index", "physics", "noise_profile", "res_scale", "spp", "preset_args", "mesh_only")}
    done = {}
    orig = V.stock_sensor
    for label, newfield in (("ctl_real", False), ("ctl_field", True)):
        lroot = out / arm / label
        dst = lroot / "scans" / sid
        if (dst / "gt.json").exists():
            done[label] = "exists"
            continue
        (lroot / "specs" / sid).mkdir(parents=True, exist_ok=True)
        (lroot / "specs" / sid / "spec.json").write_bytes((spec_dir / "spec.json").read_bytes())          # the analysis finds the true poses next to scans/, as for every scan

        def patched(seed, sid_, profile, _nf=newfield):
            st = orig(seed, sid_, profile)
            return dict(st, lidar=replace(st["lidar"], field_seed=int(st["lidar"].field_seed) + 1)) if _nf else st
        V.stock_sensor = patched
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            V.make_finalize(F.finalize, sid, V.CONTROL_REP, {})(spec_dir, raw, dst, seed=scene_seed, noise_profile=noise_profile, provenance=dict(prov0))
            done[label] = "made"
        finally:
            V.stock_sensor = orig
    return done


# ------------------------------------------------------------------------------------------------------------------------ measurements
def realisation_pair(a, b, n: int | None = None) -> dict:
    """Two scans with the SAME camera path and clean depth (the control, or the shared 24 frames of the stock / T2 pair), different noise draws: per pixel with a return in both (confidence 2) the correlation
    of the two simulated errors (noisy minus noise-free depth), their sizes and the size of their difference; exported-pose and exposure differences."""
    from PIL import Image
    ra, rb = rows_of(a), rows_of(b)
    n = min(len(ra), len(rb)) if n is None else n
    ea, eb, sa, sb, clean_diff, conf_diff, noisy_gt = [], [], [], [], 0.0, [], []
    lum, mad = [], []
    for i in range(n):
        za, zb = depth(a, i, "clean"), depth(b, i, "clean")
        clean_diff = max(clean_diff, float(np.abs(za - zb).max()))
        da, db = depth(a, i), depth(b, i)
        ca, cb = conf(a, i), conf(b, i)
        conf_diff.append(float((ca != cb).mean()))
        ok = (za > 0) & (ca == 2) & (cb == 2)
        ea.append((da - za)[ok])
        eb.append((db - zb)[ok])
        sm = ok & smooth_mask(za)
        sa.append((da - za)[sm])
        sb.append((db - zb)[sm])
        noisy_gt.append(float((np.abs(da - db) > 1e-4).mean()))
        with Image.open(fp(a, i, "rgb")) as x, Image.open(fp(b, i, "rgb")) as y:
            xa, xb = np.asarray(x.convert("RGB"), np.float32), np.asarray(y.convert("RGB"), np.float32)
        mad.append(float(np.abs(xa - xb).mean()))
        lum.append(float(xa.mean() / max(float(xb.mean()), 1e-6)))
    ea, eb, sa, sb = np.concatenate(ea), np.concatenate(eb), np.concatenate(sa), np.concatenate(sb)
    pose = [float(np.abs(np.array(x["transform"]) - np.array(y["transform"])).max()) for x, y in zip(ra[:n], rb[:n])]
    return {"n_frames": n, "n_pixels": int(ea.size), "n_smooth_pixels": int(sa.size), "clean_depth_max_abs_diff_m": clean_diff, "err_corr": float(np.corrcoef(ea, eb)[0, 1]), "err_std_a_mm": float(ea.std() * 1e3), "err_std_b_mm": float(eb.std() * 1e3),
            "err_diff_std_mm": float((ea - eb).std() * 1e3), "smooth_err_corr": float(np.corrcoef(sa, sb)[0, 1]), "smooth_err_std_a_mm": float(sa.std() * 1e3), "smooth_err_std_b_mm": float(sb.std() * 1e3),
            "smooth_err_diff_std_mm": float((sa - sb).std() * 1e3), "noisy_depth_px_diff_share_gt_0.1mm_mean": float(np.mean(noisy_gt)), "conf_px_diff_share_mean": float(np.mean(conf_diff)),
            "rgb_mean_abs_diff": float(np.mean(mad)), "luminance_ratio_mean": float(np.mean(lum)), "luminance_ratio_min": float(np.min(lum)), "luminance_ratio_max": float(np.max(lum)),
            "exported_pose_max_abs_diff": float(np.max(pose)), "exported_pose_equal_frames": int(sum(p < 1e-9 for p in pose))}      # equal to float64 round-off (recipe-v2 scenes differ in the last bit between 24 and 32 frames)


def pixel_mean_map(scan, n: int | None = None):
    """Mean simulated error per depth pixel over the frames (pixels with a return, confidence 2, away from depth discontinuities): the sensor-fixed pattern survives this average, the per-frame part averages down."""
    n = len(rows_of(scan)) if n is None else n
    s, c = np.zeros((192, 256)), np.zeros((192, 256))
    for i in range(n):
        z, d, cf = depth(scan, i, "clean"), depth(scan, i), conf(scan, i)
        ok = (z > 0) & (cf == 2) & smooth_mask(z)
        s[ok] += (d - z)[ok]
        c[ok] += 1
    return s, c


def world_bin_map(scan, cell: float = 0.01, n: int | None = None) -> dict:
    """Mean simulated error (pixels with a return, confidence 2, away from depth discontinuities) binned by world (x, y) in `cell` metres (true poses from the spec, Blender frame): the world-persistent bias field survives the average over frames from different viewpoints."""
    sd = Path(scan)
    spec = read_json(sd.parent.parent / "specs" / sd.name / "spec.json")
    rows = rows_of(scan)
    n = len(rows) if n is None else n
    acc: dict = {}
    for i in range(n):
        K = np.array(rows[i]["intrinsics"], float)
        W, H = int(rows[i]["imageWidth"]), int(rows[i]["imageHeight"])
        K = np.diag([256.0 / W, 192.0 / H, 1.0]) @ K
        z, d, cf = depth(scan, i, "clean"), depth(scan, i), conf(scan, i)
        yy, xx = np.mgrid[0:192, 0:256].astype(np.float64)
        cam = np.stack([(xx + 0.5 - K[0, 2]) / K[0, 0] * z, -(yy + 0.5 - K[1, 2]) / K[1, 1] * z, -z], -1)
        T = np.array(spec["camera"]["c2w"][i], float)
        P = cam @ T[:3, :3].T + T[:3, 3]
        ok = (z > 0) & (cf == 2) & smooth_mask(z)
        ix, iy = np.floor(P[..., 0][ok] / cell).astype(np.int64), np.floor(P[..., 1][ok] / cell).astype(np.int64)
        e = (d - z)[ok]
        key = ix * 100000 + iy
        u, inv = np.unique(key, return_inverse=True)
        s = np.bincount(inv, weights=e)
        c = np.bincount(inv)
        for k, sv, cv in zip(u.tolist(), s.tolist(), c.tolist()):
            a = acc.get(k)
            acc[k] = (sv, cv) if a is None else (a[0] + sv, a[1] + cv)
    return acc


def map_corr(a, b, min_n: int = 8) -> dict:
    """Correlation of two per-pixel mean-error maps (arrays (sum, count)) over the pixels both cover."""
    (sa, ca), (sb, cb) = a, b
    ok = (ca >= min_n) & (cb >= min_n)
    x, y = sa[ok] / ca[ok], sb[ok] / cb[ok]
    return {"n_pixels": int(ok.sum()), "corr": float(np.corrcoef(x, y)[0, 1]) if ok.sum() > 10 else None}


def bin_corr(a: dict, b: dict, min_n: int = 30) -> dict:
    keys = [k for k in a if k in b and a[k][1] >= min_n and b[k][1] >= min_n]
    if len(keys) < 10:
        return {"n_cells": len(keys), "corr": None}
    x = np.array([a[k][0] / a[k][1] for k in keys])
    y = np.array([b[k][0] / b[k][1] for k in keys])
    return {"n_cells": len(keys), "corr": float(np.corrcoef(x, y)[0, 1])}


def gt_label_agreement(scan, max_pts: int = 40000, seed: int = 0, tol_m: float = 0.004) -> dict:
    """The labelled ground-truth surface samples of the scene (gt/points.npz: ARKit frame, label = item id, 253 clutter, 254 container; the table sample 252 has no mask label) projected through the capture's TRUE poses
    (spec) land, where the noise-free depth says they are visible, on the same label of the instance mask (gt/seg_ids).  Edge pixels cost a few per cent."""
    from PIL import Image

    from eval.gsr_common import spec_gt_poses
    scan = Path(scan)
    z = np.load(scan / "gt" / "points.npz")
    xyz, lab = z["xyz"].astype(np.float64), z["label"]
    keep = np.flatnonzero(lab != 252)
    rng = np.random.default_rng(seed)
    if keep.size > max_pts:
        keep = np.sort(rng.choice(keep, max_pts, replace=False))
    xyz, lab = xyz[keep], lab[keep].astype(np.int64)
    G = spec_gt_poses(scan)
    rows = rows_of(scan)
    agree = tested = 0
    per_label: dict = {}
    for i, (g, r) in enumerate(zip(G, rows)):
        K = np.array(r["intrinsics"], float)
        W, H = int(r["imageWidth"]), int(r["imageHeight"])
        c = (xyz - g[:3, 3]) @ g[:3, :3]
        zc = -c[:, 2]
        zs = np.where(zc > 1e-6, zc, np.inf)
        iu = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2]).astype(np.int64)
        iv = np.floor(K[1, 1] * -c[:, 1] / zs + K[1, 2]).astype(np.int64)
        inside = (zc > 1e-6) & (iu >= 0) & (iu < W) & (iv >= 0) & (iv < H)
        du, dv = np.where(inside, iu * 256 // W, 0), np.where(inside, iv * 192 // H, 0)
        zd = depth(scan, i, "clean")
        pad = np.pad(zd, 1, mode="edge")
        stack = np.stack([pad[a:a + 192, b:b + 256] for a in range(3) for b in range(3)])
        smooth = (stack.max(0) - stack.min(0)) < 0.003
        vis = inside & (zd[dv, du] > 0) & (np.abs(zc - zd[dv, du]) < tol_m) & smooth[dv, du]
        with Image.open(fp(scan, i, "seg")) as im:
            seg = np.asarray(im)
        sl = seg[np.where(inside, iv, 0), np.where(inside, iu, 0)].astype(np.int64)
        ok = vis & (sl == lab)
        agree += int(ok.sum())
        tested += int(vis.sum())
        for L in np.unique(lab[vis]):
            m = vis & (lab == L)
            a = per_label.setdefault(int(L), [0, 0])
            a[0] += int((sl[m] == L).sum())
            a[1] += int(m.sum())
    return {"n_points_tested": tested, "agreement": agree / max(tested, 1), "by_label": {k: {"tested": v[1], "agreement": v[0] / max(v[1], 1)} for k, v in sorted(per_label.items())}}


def nearest_centre_distance_mm(spec_a: dict, spec_b: dict) -> dict:
    A = np.array([np.array(T)[:3, 3] for T in spec_a["camera"]["c2w"]], float)
    B = np.array([np.array(T)[:3, 3] for T in spec_b["camera"]["c2w"]], float)
    d = np.linalg.norm(A[:, None] - B[None], axis=-1).min(1) * 1e3
    return {"median": float(np.median(d)), "max": float(d.max()), "min": float(d.min())}


def path_descriptors(spec: dict) -> dict:
    """Scan-wide descriptors of a camera path: ring elevation / distance (medians over the 24 orbit frames), the arc of the RING pass (the first n_ring frames: the near-overhead frames at the end have no stable azimuth),
    the low ring's elevation / distance, the scan duration.  The repeat must keep all of them; the start azimuth is what moves."""
    from eval.lowring_qa import frame_geometry
    from synth import simv2
    g = frame_geometry(spec)
    low = np.array(g["low"])
    ts = spec["camera"]["timestamps"]
    n_orbit = int((~low).sum())
    n_top = int(round((simv2.TOP_SHARE if "traj" in simv2.flags_of_spec(spec) else 0.15) * n_orbit))
    az = np.unwrap(np.radians(g["az"][~low][: n_orbit - n_top]))
    return {"orbit_el_deg_median": float(np.median(g["el"][~low])), "orbit_dist_m_median": float(np.median(g["dist"][~low])), "low_el_deg_median": float(np.median(g["el"][low])) if low.any() else None,
            "low_dist_m_median": float(np.median(g["dist"][low])) if low.any() else None, "orbit_az_start_deg": float(g["az"][~low][0]), "ring_az_sweep_deg": float(np.degrees(az[-1] - az[0])), "duration_s": float(ts[-1] - ts[0]), "n_frames": len(ts)}


def analyze_rep(root, sid: str, rep: int, check_dir=None, t2_root=None, stock_root=None, with_gt_agreement: bool = True) -> dict:
    from eval import valrep as V
    root = Path(root)
    arm = V.rep_arm(rep)
    scan = root / arm / "scans" / sid
    t2_scan = Path(t2_root or V.T2_ROOT) / "scans" / sid
    st_scan = Path(stock_root or V.STOCK_ROOT) / "scans" / sid
    rs, ts, ss = read_json(root / arm / "specs" / sid / "spec.json"), read_json(t2_scan.parent.parent / "specs" / sid / "spec.json"), read_json(st_scan.parent.parent / "specs" / sid / "spec.json")
    res: dict = {"sid": sid, "rep": rep}
    cam = V.check_repeat_camera(rs, ts)
    lrv = (rs.get("lowring") or {}).get("valrep") or {}
    res["path"] = {"az_offset_deg": cam.get("az_offset_deg"), "camera_gates": {"ok": cam["ok"], "problems": cam["problems"], "geometry": cam["geometry"]}, "after_derotation_vs_t2": cam.get("path_diff_after_derotation"),
                   "nearest_centre_distance_mm_vs_t2": nearest_centre_distance_mm(rs, ts), "descriptors": {"repeat": path_descriptors(rs), "existing_t2": path_descriptors(ts)},
                   "orbit_frames_vs_stock": {"repeat_equals_stock_c2w": bool(np.array_equal(np.array(rs["camera"]["c2w"])[:24], np.array(ss["camera"]["c2w"]))),
                                             "t2_equals_stock_c2w": bool(np.array_equal(np.array(ts["camera"]["c2w"])[:24], np.array(ss["camera"]["c2w"])))},
                   "valrep_record": {k: lrv.get(k) for k in ("az_offset_deg", "a0_stock_rad", "a0_rad", "sweep_rad", "dist0_m", "duration_s")}}
    d_rep, d_t2, d_st = V.drift_series(scan), V.drift_series(t2_scan), V.drift_series(st_scan)
    res["drift"] = {"repeat_vs_t2": V.drift_pair(d_rep, d_t2), "repeat_vs_stock": V.drift_pair(d_rep, d_st), "t2_vs_stock_shared_frames": V.drift_pair(d_t2, d_st), "repeat_size": V.drift_pair(d_rep, d_rep)}
    res["noise_marginals"] = {"repeat": V.noise_stats(scan), "existing_t2": V.noise_stats(t2_scan), "luminance_ratio_rep_over_t2": V.mean_luminance(scan) / max(V.mean_luminance(t2_scan), 1e-6)}
    gr, gt2 = read_json(scan / "gt.json"), read_json(t2_scan / "gt.json")
    lm = gr["lidar_params"].get("lo_mix")
    res["device"] = {"lidar_params_equal_existing_t2": gr["lidar_params"] == gt2["lidar_params"], "field_seed": gr["lidar_params"]["field_seed"], "lo_mix": lm, "pose_noise_equal_existing_t2": gr["pose_noise"] == gt2["pose_noise"],
                     "phone_equal_except_ae_phase": {k: v for k, v in gr["phone_camera"].items() if k != "ae_phase"} == {k: v for k, v in gt2["phone_camera"].items() if k != "ae_phase"},
                     "ae_phase_repeat": gr["phone_camera"]["ae_phase"], "ae_phase_existing_t2": gt2["phone_camera"]["ae_phase"], "provenance_seed_repeat": gr["provenance"]["seed"], "provenance_seed_existing_t2": gt2["provenance"]["seed"],
                     "expected_persistent_share_of_smooth_error": (lm[0] + lm[1]) if lm else None}
    res["scene"] = {"identity": V.check_scene_identity(rs, ts, scan, t2_scan), "items_volume_equal": [it["volume_ml"] for it in gr["items"]] == [it["volume_ml"] for it in gt2["items"]],
                    "total_volume_ml": gr["total_volume_ml"], "total_volume_ml_existing_t2": gt2["total_volume_ml"]}
    if with_gt_agreement:
        res["scene"]["gt_label_agreement_repeat"] = gt_label_agreement(scan)
        res["scene"]["gt_label_agreement_existing_t2"] = gt_label_agreement(t2_scan)
    # reference: the stock / T2 pair of the existing capture (24 shared frames: same geometry, same device, independent per-frame noise draws)
    res["reference_stock_vs_t2_shared_frames"] = realisation_pair(st_scan, t2_scan, 24)
    if check_dir and (Path(check_dir) / arm / "ctl_real" / "scans" / sid / "gt.json").exists():
        c_real, c_field = Path(check_dir) / arm / "ctl_real" / "scans" / sid, Path(check_dir) / arm / "ctl_field" / "scans" / sid
        res["control_same_path_other_realisation"] = realisation_pair(scan, c_real)
        mr, mt = pixel_mean_map(scan), pixel_mean_map(t2_scan)
        res["persistent"] = {"fixed_pattern_corr_repeat_vs_t2": map_corr(mr, mt), "world_field_corr_repeat_vs_t2": bin_corr(world_bin_map(scan), world_bin_map(t2_scan))}
        if (c_field / "gt.json").exists():
            mf = pixel_mean_map(c_field)
            res["persistent"]["fixed_pattern_corr_otherfield_vs_t2"] = map_corr(mf, mt)
            res["persistent"]["world_field_corr_otherfield_vs_t2"] = bin_corr(world_bin_map(c_field), world_bin_map(t2_scan))
            res["persistent"]["control_field_seeds"] = {"repeat": gr["lidar_params"]["field_seed"], "other": read_json(c_field / "gt.json")["lidar_params"]["field_seed"]}
    return res


def rep_pair_paths(root, sid: str) -> dict:
    """rep2 vs rep3 of one scene: the paths and the drift realisations differ from each other as much as from the existing capture."""
    from eval import valrep as V
    root = Path(root)
    s2, s3 = read_json(root / "rep2" / "specs" / sid / "spec.json"), read_json(root / "rep3" / "specs" / sid / "spec.json")
    a2, a3 = float(s2["lowring"]["valrep"]["az_offset_deg"]), float(s3["lowring"]["valrep"]["az_offset_deg"])
    return {"az_offset_deg": [V.wrap_deg(a2), V.wrap_deg(a3)], "az_offset_difference_deg": V.wrap_deg(a2 - a3), "nearest_centre_distance_mm": nearest_centre_distance_mm(s2, s3),
            "drift_rep2_vs_rep3": V.drift_pair(V.drift_series(root / "rep2" / "scans" / sid), V.drift_series(root / "rep3" / "scans" / sid))}


# ------------------------------------------------------------------------------------------------------------------------ report
def fmt(x, nd=2):
    return "-" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def markdown(results: list[dict], pairs: dict) -> str:
    L = ["# VAL repeat captures: validation on two scenes (numbers of docs/VAL_REPEAT.md section 2)", ""]
    for r in results:
        sid, rep = r["sid"], r["rep"]
        p, d, dv, sc = r["path"], r["drift"], r["device"], r["scene"]
        a, b = p["after_derotation_vs_t2"], p["nearest_centre_distance_mm_vs_t2"]
        L += [f"## {sid} rep{rep}", "",
              f"* path: start-azimuth offset {fmt(p['az_offset_deg'], 1)} deg; after undoing it the hand-jitter difference to the existing T2 is {fmt(a['pos_mm_median'], 1)} mm (median, max {fmt(a['pos_mm_max'], 1)}) in camera position and "
              f"{fmt(a['view_dir_deg_median'], 2)} deg (median, max {fmt(a['view_dir_deg_max'], 2)}) in viewing direction (orbit frames {fmt(a['pos_mm_median_orbit'], 1)} mm, low frames {fmt(a['pos_mm_median_low'], 1)} mm); nearest-camera distance between the two paths "
              f"{fmt(b['median'], 1)} mm median, {fmt(b['max'], 1)} max; the first 24 poses equal the stock poses: repeat {p['orbit_frames_vs_stock']['repeat_equals_stock_c2w']}, existing T2 {p['orbit_frames_vs_stock']['t2_equals_stock_c2w']}",
              "* scan-wide path descriptors that must not change (repeat vs existing T2): " + "; ".join(
                  f"{k.replace('_', ' ')} {fmt(p['descriptors']['repeat'][k], 3)} vs {fmt(p['descriptors']['existing_t2'][k], 3)}" for k in ("orbit_el_deg_median", "orbit_dist_m_median", "ring_az_sweep_deg", "low_el_deg_median", "low_dist_m_median", "duration_s", "n_frames"))
              + f"; what moves: orbit start azimuth {fmt(p['descriptors']['repeat']['orbit_az_start_deg'], 1)} vs {fmt(p['descriptors']['existing_t2']['orbit_az_start_deg'], 1)} deg",
              f"* drift: translation difference to the existing T2 {fmt(d['repeat_vs_t2']['trans_diff_mm_median'], 1)} mm median (max {fmt(d['repeat_vs_t2']['trans_diff_mm_max'], 1)}), rotation {fmt(d['repeat_vs_t2']['rot_diff_deg_median'], 2)} deg (max {fmt(d['repeat_vs_t2']['rot_diff_deg_max'], 2)}); "
              f"sizes: repeat {fmt(d['repeat_vs_t2']['trans_a_mm_median'], 1)} mm / {fmt(d['repeat_vs_t2']['rot_a_deg_median'], 2)} deg, existing T2 {fmt(d['repeat_vs_t2']['trans_b_mm_median'], 1)} mm / {fmt(d['repeat_vs_t2']['rot_b_deg_median'], 2)} deg; "
              f"reference (stock vs T2, shared frames, identical drift): {fmt(d['t2_vs_stock_shared_frames']['trans_diff_mm_median_orbit'], 3)} mm / {fmt(d['t2_vs_stock_shared_frames']['rot_diff_deg_median_orbit'], 3)} deg",
              f"* device held: lidar_params equal {dv['lidar_params_equal_existing_t2']}, pose_noise equal {dv['pose_noise_equal_existing_t2']}, phone equal except ae_phase {dv['phone_equal_except_ae_phase']}; field_seed {dv['field_seed']}; ae_phase redrawn "
              f"({[round(x, 2) for x in dv['ae_phase_repeat']]} vs {[round(x, 2) for x in dv['ae_phase_existing_t2']]}); provenance.seed {dv['provenance_seed_repeat']} vs {dv['provenance_seed_existing_t2']}",
              f"* scene: spec identical beyond the camera path {sc['identity']['ok']} ({sc['identity']['problems']}); item volumes equal {sc['items_volume_equal']}; "
              f"ground-truth label agreement of the instance masks with the labelled GT points: repeat {fmt(sc.get('gt_label_agreement_repeat', {}).get('agreement'), 4)} ({sc.get('gt_label_agreement_repeat', {}).get('n_points_tested')} points), "
              f"existing T2 {fmt(sc.get('gt_label_agreement_existing_t2', {}).get('agreement'), 4)} ({sc.get('gt_label_agreement_existing_t2', {}).get('n_points_tested')} points)",
              f"* depth noise, marginals: error std (confidence 2, median per frame) repeat {fmt(r['noise_marginals']['repeat']['resid_std_conf2_mm_median'], 3)} mm vs existing T2 {fmt(r['noise_marginals']['existing_t2']['resid_std_conf2_mm_median'], 3)} mm; "
              f"low-confidence share {fmt(r['noise_marginals']['repeat']['low_conf_share_mean'], 3)} vs {fmt(r['noise_marginals']['existing_t2']['low_conf_share_mean'], 3)}; scene-mean luminance ratio repeat / existing T2 {fmt(r['noise_marginals']['luminance_ratio_rep_over_t2'], 3)}"]
        c, ref = r.get("control_same_path_other_realisation"), r["reference_stock_vs_t2_shared_frames"]
        if c:
            L.append(f"* depth noise, same path and clean depth, another realisation (control on the repeat's raw frames; error = noisy minus noise-free depth where both have a return, away from depth discontinuities, {c['n_smooth_pixels']} pixels): "
                     f"clean depth max difference {c['clean_depth_max_abs_diff_m']:.2g} m; error correlation between the two realisations {fmt(c['smooth_err_corr'], 3)} (the held persistent share of the smooth error is about {fmt(dv['expected_persistent_share_of_smooth_error'], 2)}); "
                     f"error std {fmt(c['smooth_err_std_a_mm'], 2)} / {fmt(c['smooth_err_std_b_mm'], 2)} mm, std of the difference {fmt(c['smooth_err_diff_std_mm'], 2)} mm (all pixels: correlation {fmt(c['err_corr'], 3)}, difference {fmt(c['err_diff_std_mm'], 2)} mm); "
                     f"noisy-depth pixels that differ by more than 0.1 mm {fmt(c['noisy_depth_px_diff_share_gt_0.1mm_mean'], 3)}, confidence pixels that differ {fmt(c['conf_px_diff_share_mean'], 4)}, RGB mean absolute difference {fmt(c['rgb_mean_abs_diff'], 1)} grey levels, "
                     f"exported poses equal (to 1e-9; frame 0 carries no drift) on {c['exported_pose_equal_frames']} of {c['n_frames']} frames; the existing stock / T2 pair on its 24 shared frames (same device, per-frame stream partly shared): error correlation {fmt(ref['smooth_err_corr'], 3)}, "
                     f"std of the difference {fmt(ref['smooth_err_diff_std_mm'], 2)} mm, noisy-depth pixels that differ {fmt(ref['noisy_depth_px_diff_share_gt_0.1mm_mean'], 3)}, exported poses equal on {ref['exported_pose_equal_frames']} of {ref['n_frames']} frames")
        pe = r.get("persistent")
        if pe:
            L.append(f"* persistent bias across the two DIFFERENT paths: sensor-fixed pattern correlation repeat vs existing T2 {fmt(pe['fixed_pattern_corr_repeat_vs_t2']['corr'], 3)} ({pe['fixed_pattern_corr_repeat_vs_t2']['n_pixels']} pixels), "
                     f"world-field correlation {fmt(pe['world_field_corr_repeat_vs_t2']['corr'], 3)} ({pe['world_field_corr_repeat_vs_t2']['n_cells']} cells); negative control (other field seed {pe.get('control_field_seeds', {}).get('other')}): "
                     f"{fmt((pe.get('fixed_pattern_corr_otherfield_vs_t2') or {}).get('corr'), 3)} / {fmt((pe.get('world_field_corr_otherfield_vs_t2') or {}).get('corr'), 3)}")
        L.append("")
    if pairs:
        L += ["## rep2 versus rep3", ""]
        for sid, v in pairs.items():
            L.append(f"* {sid}: start-azimuth offsets {[round(x, 1) for x in v['az_offset_deg']]} deg (difference {fmt(v['az_offset_difference_deg'], 1)}); nearest-camera distance {fmt(v['nearest_centre_distance_mm']['median'], 1)} mm median; drift translation difference "
                     f"{fmt(v['drift_rep2_vs_rep3']['trans_diff_mm_median'], 1)} mm, rotation {fmt(v['drift_rep2_vs_rep3']['rot_diff_deg_median'], 2)} deg")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("control")
    p.add_argument("--root", required=True)
    p.add_argument("--sid", required=True)
    p.add_argument("--rep", type=int, required=True)
    p.add_argument("--out", required=True)
    p = sp.add_parser("analyze")
    p.add_argument("--root", required=True)
    p.add_argument("--sid", required=True)
    p.add_argument("--rep", type=int, action="append", required=True)
    p.add_argument("--check", default=None)
    p.add_argument("--out", required=True)
    p.add_argument("--no-gt-agreement", action="store_true")
    p = sp.add_parser("report")
    p.add_argument("--dir", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "control":
        print(json.dumps(control(a.root, a.sid, a.rep, a.out)))
        return 0
    if a.cmd == "analyze":
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        for k in a.rep:
            r = analyze_rep(a.root, a.sid, k, a.check, with_gt_agreement=not a.no_gt_agreement)
            (out / f"{a.sid}_rep{k}.json").write_text(json.dumps(r, indent=1, sort_keys=True, default=float) + "\n")
            print(a.sid, f"rep{k}", "analysed")
        if len(a.rep) >= 2 and 2 in a.rep and 3 in a.rep:
            (out / f"{a.sid}_rep2_vs_rep3.json").write_text(json.dumps(rep_pair_paths(a.root, a.sid), indent=1, sort_keys=True, default=float) + "\n")
        return 0
    if a.cmd == "report":
        d = Path(a.dir)
        res = [json.loads(f.read_text()) for f in sorted(d.glob("s*_rep[23].json")) if "_vs_" not in f.name]       # (the glob also matches s..._rep2_vs_rep3.json)
        pairs = {f.name.split("_")[0]: json.loads(f.read_text()) for f in sorted(d.glob("s*_rep2_vs_rep3.json"))}
        o = Path(a.out)
        o.mkdir(parents=True, exist_ok=True)
        (o / "validation.json").write_text(json.dumps({"results": res, "rep2_vs_rep3": pairs}, indent=1, sort_keys=True, default=float) + "\n")
        (o / "validation.md").write_text(markdown(res, pairs))
        print(f"{len(res)} repeats, {len(pairs)} rep2/rep3 pairs -> {o}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
