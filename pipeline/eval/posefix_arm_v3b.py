"""Sensor-shift check of the FROZEN posefix arms on the tdsim scans of other depth sensors (docs/POSE_DEPTH_REFINE.md section 8; nothing is re-tuned).

    python -m eval.posefix_arm_v3b run   --arm NAME --list LIST --out ROOT --tag TAG [--gravity-anchor --grav-root DIR] [--refit-out DIR] [--shard i --nshards n]
    python -m eval.posefix_arm_v3b score --out DIR --runs ROOT --sensors s1,s2,... --arms a,b,... [--suffix _grav] [--scenes LIST] [--boot N]

`run`: for every `tdsim<TAB>scan dir` line the registered posefix arm (harness ARMS; hyper-parameters = the DEV-frozen ones) builds its scan variant, then eval.tdsim_run.run_one runs the shipped
geometry stage on it with GT masks, oracle names, learned correction not applied (raw `volume_ml`), `pose_refine` off for pose / depth arms (their output is final), on for `ident` (= the shipped B);
poses come from the variant's frames.jsonl (the arms write their poses there too).  Output ROOT/TAG/tdsim/<scene>.json (tdsim_run layout, scored by eval.tdsim_score) and ROOT/TAG/metrics/<scene>.json
(pose error against GT before / after, depth error against gt/depth_clean).  `ident` also writes the shipped-refinement poses R0 to --refit-out/<scene>.npz (the file the pose arms read through
POSEFIX_REFIT, same format as eval.posefix_poseerr refit).  Arms: ident (B), oracle_pose (P), a_icp, b_pg, c_col, e_dn, e_bias, f1-f4.
`score`: per sensor the strict per-item median APE and SIGNED bias, paired deltas vs B (scene-clustered bootstrap), fraction of the B -> P gap closed in volume (per-item medians, scene bootstrap) and
in pose error (rigid mm / deg), depth error; one markdown table per sensor.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval import posefix_arm_icp as C

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])


@contextlib.contextmanager
def _patched(box: dict):
    """tdsim_run.setup also copies poses_refined.json into the working copy; foodscan.pose_refine.pose_refine records its output (as posefix_harness._patched)."""
    from eval import tdsim_run as TR
    import foodscan.pose_refine as PR
    setup0, pr0 = TR.setup, PR.pose_refine

    def setup(sd, cl):
        setup0(sd, cl)
        if (Path(sd) / "poses_refined.json").exists():
            shutil.copy(Path(sd) / "poses_refined.json", Path(cl) / "poses_refined.json")

    def cap(scan, **kw):
        t = time.time()
        out, info = pr0(scan, **kw)
        box.update(out=out, info=info, idx=[f.index for f in scan.frames], secs=time.time() - t)
        return out, info

    TR.setup, PR.pose_refine = setup, cap
    try:
        yield
    finally:
        TR.setup, PR.pose_refine = setup0, pr0


def run_scene(arm: str, sset: str, sd: Path, out: Path, tag: str, grav_root: Path | None, refit_out: Path | None) -> dict:
    h = C.H()
    from eval import tdsim_run as TR
    sd = Path(sd)
    t0 = time.time()
    if grav_root is not None:
        gd = Path(grav_root) / sd.name
        if not (gd / "variant_meta.json").exists():
            h.make_gravity_anchored_scan(sd, gd)
        sd = gd
    work = Path(out) / tag / "variants" / f"{sset}_{sd.name}" / sd.name
    work.parent.mkdir(parents=True, exist_ok=True)
    ctx = {"set": sset, "scene": sd.name, "source": h.source_of(sd), "arm": arm, "rot_scale": None, "gravity_anchor": grav_root is not None}
    ao = h.ARMS[arm](sd, work, ctx)
    t_arm = time.time() - t0
    vd = ao.variant_dir
    kw = {**TR.C1_KW, "pose_refine": bool(ao.pose_refine), **ao.kw}
    poses = "arkit"          # tdsim_run treats any other value as depth odometry; the arms' poses are ALSO in the variant's frames.jsonl (make_variant sync_frames), which Scan(poses="arkit") reads
    box: dict = {}
    with _patched(box):
        res = TR.run_one(vd, None, Path(out), tag, sset, "gt", poses, kw)
    if "error" in res:
        shutil.rmtree(work.parent, ignore_errors=True)
        return res
    G = h.scene_poses(sd)["G"]
    rows = [json.loads(ln) for ln in (vd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    inp = h.variant_input_poses(vd)
    final, rmode = inp, "off"
    if box:
        rmode = (box["info"] or {}).get("mode", "?")
        if rmode == "refine":
            final = np.array([box["out"][r_["index"]] @ np.linalg.inv(ARKIT_TO_CV) for r_ in rows])
        if arm == "ident" and refit_out is not None:
            Path(refit_out).mkdir(parents=True, exist_ok=True)
            refined = np.array([box["out"][i] @ np.linalg.inv(ARKIT_TO_CV) for i in box["idx"]])
            np.savez_compressed(Path(refit_out) / f"{sd.name}.npz", refined=refined, idx=np.array(box["idx"]), info=np.array(json.dumps(box["info"], default=float)), secs=box["secs"])
    met = {"scene": sd.name, "arm": arm, "tag": tag, "pose_in": h.pose_metrics(inp, G), "pose_final": h.pose_metrics(final, G), "depth": h.depth_metrics(vd), "refine_mode": rmode,
           "arm_seconds": t_arm, "info": ao.info}
    res.update(arm=arm, arm_seconds=round(t_arm, 1), arm_info=ao.info, total_seconds=round(time.time() - t0, 1), refine_mode=rmode)
    res["pose_err"] = {k: met["pose_final"][k] for k in ("rigid_t_med", "rigid_r_med", "raw_t_med", "raw_r_med")}
    mp = Path(out) / tag / "metrics" / f"{sd.name}.json"
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(met, default=float))
    shutil.rmtree(work.parent, ignore_errors=True)
    return res


def cmd_run(a) -> None:
    h = C.H()
    h.load_arm_modules()
    if a.arm not in h.ARMS:
        raise SystemExit(f"unknown arm {a.arm!r}")
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards]
    for sset, d in lines:
        sd = Path(d)
        f = a.out / a.tag / sset / f"{sd.name}.json"
        if f.exists() and "error" not in json.loads(f.read_text()):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        try:
            res = run_scene(a.arm, sset, sd, a.out, a.tag, a.grav_root if a.gravity_anchor else None, a.refit_out)
        except Exception as e:                                                                  # noqa: BLE001
            res = {"scene": sd.name, "set": sset, "tag": a.tag, "arm": a.arm, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, default=float))
        os.replace(tmp, f)
        print(sset, sd.name, a.tag, "ERROR " + res["error"] if "error" in res else f"ok {res['total_seconds']}s items={len(res['items'])} refine={res.get('refine_mode')}", flush=True)


# ------------------------------------------------------------------ scoring
def _boot_gap(ape: dict, arm: str, base: str, ceil: str, keys, scene_of, B: int, seed: int = 0):
    scenes = sorted({scene_of[k] for k in keys})
    by = {s: [i for i, k in enumerate(keys) if scene_of[k] == s] for s in scenes}
    A = {t: np.array([ape[t][k] for k in keys]) for t in (arm, base, ceil)}

    def med(t, ix):
        return float(np.median(A[t][np.concatenate([by[scenes[i]] for i in ix])]))
    full = np.arange(len(scenes))
    den0 = med(base, full) - med(ceil, full)
    g0 = (med(base, full) - med(arm, full)) / den0 if abs(den0) > 1e-9 else float("nan")
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ix = rng.integers(0, len(scenes), len(scenes))
        den = med(base, ix) - med(ceil, ix)
        if abs(den) > 1e-9:
            d.append((med(base, ix) - med(arm, ix)) / den)
    return g0, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def score_sensor(runs: Path, sensor: str, arms: list[str], scene_filter, boot: int, suffix: str = "") -> dict:
    from eval import tdsim_score as T
    tag = lambda a: f"{sensor}_{a}{suffix}"                                                      # noqa: E731
    R, D, P = {}, {}, {}
    for a in arms:
        if not (Path(runs) / tag(a) / "tdsim").exists():
            continue
        rows, dish = T.rows_from_runs(runs, tag(a), "tdsim")
        R[a] = [r for r in rows if scene_filter(r["scene"])]
        ms = [json.loads(p.read_text()) for p in sorted((Path(runs) / tag(a) / "metrics").glob("*.json")) if scene_filter(f"tdsim:{p.stem}")]
        P[a] = ms
    keys = None
    for a, rows in R.items():
        ks = {(r["scene"], r["gid"]) for r in rows}
        keys = ks if keys is None else keys & ks
    keys = sorted(keys or [])
    scene_of = {k: k[0] for k in keys}
    ape = {a: {(r["scene"], r["gid"]): T._ape(r) for r in rows} for a, rows in R.items()}
    sub = {a: [r for r in rows if (r["scene"], r["gid"]) in set(keys)] for a, rows in R.items()}
    out = {"sensor": sensor, "n_items": len(keys), "n_scenes": len({k[0] for k in keys}), "arms": {}}
    for a in sub:
        st = T.arm_stats(sub[a], [], boot)
        r = {"strict_median_ape": st["strict_median_ape"], "signed_bias_median": st["signed_bias_median"], "missed_pct": st["missed_pct"]}
        if "ident" in sub and a != "ident":
            r["delta_vs_B"] = T.paired(sub[a], sub["ident"], boot)["delta_median"]
        if "ident" in sub and "oracle_pose" in sub and a not in ("ident", "oracle_pose"):
            r["gap_closed_volume"] = _boot_gap(ape, a, "ident", "oracle_pose", keys, scene_of, boot)
        ms = P.get(a, [])
        if ms:
            from eval import posefix_poseerr as PE
            for which in ("pose_in", "pose_final"):
                for kk in ("rigid_t_med", "rigid_r_med"):
                    r[f"{which}_{kk}"] = PE.boot_median(np.array([m[which][kk] for m in ms]), boot)
            r["depth_med_abs_mm"] = PE.boot_median(np.array([m["depth"]["depth"]["med_abs_mm"] for m in ms]), boot)
            r["arm_seconds"] = float(np.median([m["arm_seconds"] for m in ms]))
            r["refused"] = int(sum(bool((m.get("info") or {}).get("refused")) for m in ms))
        out["arms"][a] = r
    # pose-error gap closed (B -> P): P has ~0 error, so closed = (B - arm) / B per scene median
    if "ident" in out["arms"] and "pose_final_rigid_t_med" in out["arms"]["ident"]:
        b = out["arms"]["ident"]
        for a, r in out["arms"].items():
            if "pose_final_rigid_t_med" in r and a != "ident":
                r["gap_closed_pose_t"] = (b["pose_final_rigid_t_med"][0] - r["pose_final_rigid_t_med"][0]) / b["pose_final_rigid_t_med"][0]
                r["gap_closed_pose_r"] = (b["pose_final_rigid_r_med"][0] - r["pose_final_rigid_r_med"][0]) / b["pose_final_rigid_r_med"][0]
    return out


def render(res: dict, title: str) -> str:
    f = lambda t, d=1: "n/a" if t is None or not np.all(np.isfinite(t)) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"            # noqa: E731
    L = [f"### {title}: {res['sensor']} ({res['n_scenes']} scenes, {res['n_items']} items present in every arm)\n",
         "| arm | strict APE % | signed bias % | delta vs B | volume gap closed (B->P) | pose t mm (final) | pose r deg (final) | pose t gap closed | depth med abs mm | refused | arm s |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a, r in res["arms"].items():
        gc = r.get("gap_closed_volume")
        L.append(f"| {a} | {f(r['strict_median_ape'])} | {f(r['signed_bias_median'])} | {f(r.get('delta_vs_B'))} | {'' if gc is None else f(gc, 2)} | {f(r.get('pose_final_rigid_t_med'), 2)} | "
                 f"{f(r.get('pose_final_rigid_r_med'), 2)} | {'' if 'gap_closed_pose_t' not in r else format(r['gap_closed_pose_t'], '.2f')} | {f(r.get('depth_med_abs_mm'), 2)} | {r.get('refused', '')} | {r.get('arm_seconds', float('nan')):.0f} |")
    return "\n".join(L) + "\n"


def cmd_score(a) -> None:
    keep = None
    if a.scenes:
        keep = {Path(ln.split("\t")[-1]).name for ln in a.scenes.read_text().splitlines() if ln.strip()}
        keep |= {ln.strip() for ln in a.scenes.read_text().splitlines() if ln.strip() and "\t" not in ln}
    flt = (lambda sc: True) if keep is None else (lambda sc: sc.split(":")[-1] in keep)
    a.out.mkdir(parents=True, exist_ok=True)
    md, js = [], {}
    for s in a.sensors.split(","):
        r = score_sensor(a.runs, s, a.arms.split(","), flt, a.boot, a.suffix)
        js[s] = r
        md.append(render(r, a.title))
    (a.out / "score.json").write_text(json.dumps(js, default=float, indent=1))
    (a.out / "score.md").write_text("\n".join(md))
    print("\n".join(md))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("run")
    p.add_argument("--arm", required=True); p.add_argument("--list", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--tag", required=True)
    p.add_argument("--gravity-anchor", action="store_true"); p.add_argument("--grav-root", type=Path, default=None); p.add_argument("--refit-out", type=Path, default=None)
    p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1)
    p = sp.add_parser("score")
    p.add_argument("--out", type=Path, required=True); p.add_argument("--runs", type=Path, required=True); p.add_argument("--sensors", required=True); p.add_argument("--arms", required=True)
    p.add_argument("--suffix", default=""); p.add_argument("--scenes", type=Path, default=None); p.add_argument("--boot", type=int, default=2000); p.add_argument("--title", default="sensor shift")
    a = ap.parse_args(argv)
    {"run": cmd_run, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
