"""bayesfuse: belief on the captured items of eval.bayes_capture (docs/BAYES_FUSION.md): loading, per-item evidence, belief summaries, and the per-item output table.

    python -m eval.bayes_run --root ROOT --tag bay --rungs B,P,NP --config "LABEL|PARAMS.json|doc|scan" [--config ...] --out-dir DIR [--mc LABEL,...] [--mc-control LABEL] [--scenes LIST] [--shard i --nshards n]

The evidence of an item is computed once per noise model and shared by every config.  One JSON line per (scene, rung, item) in DIR/LABEL.jsonl: the belief summary (expected volume, observed / unobserved split, unseen volume, entropy), the stock outputs and truth quantities of the capture's budget row
(v_final_ml, gt_ml, hidden, far, hull features), the per-voxel calibration scores (Brier / log-loss against the true occupancy fraction f), and with --mc the predictive-interval draws summary.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np

from eval import bayes_belief as BB
from eval import bayes_capture as C


def load_scene(root: Path, tag: str, sset: str, scene: str, rung: str):
    """-> (meta, items {gid: cap}, rows {gid: budget row}, run summary) or None when the capture is missing."""
    p = root / tag / rung / sset / f"{scene}.bay.npz"
    j = root / tag / rung / sset / f"{scene}.json"
    if not p.exists() or not j.exists():
        return None
    js = json.loads(j.read_text())
    if "error" in js:
        return None
    meta, items = C.load_items(p)
    return meta, items, {int(r["id"]): r for r in js["items"]}, js


def sigma0_of(meta: dict, nm: BB.NoiseModel) -> float:
    if nm.sigma0_m is not None:
        return nm.sigma0_m
    s = meta.get("sigma_mm")
    return max((s or 1.0) / 1000.0, nm.sigma_floor_m)


def scene_viewset(meta: dict, root: Path, tag: str, nm: BB.NoiseModel, view_idx=None) -> BB.ViewSet:
    z = np.load(root / tag / "depth" / f"{meta['scene']}_{meta['kind']}.npz")
    vs = BB.ViewSet(meta["K"], meta["T"], z["depth"], z["conf"], meta["times"])
    if view_idx is not None:
        vs = vs.subset(view_idx)
    return BB.prepare_views(vs, nm, sigma0_of(meta, nm))


def voxel_scores(p: np.ndarray, f: np.ndarray) -> dict:
    """Calibration of the per-voxel belief against the true occupancy fraction f (soft label)."""
    q = np.clip(p.astype(float), 1e-6, 1 - 1e-6)
    ff = f.astype(float)
    return {"brier": float(np.mean((q - ff) ** 2)), "logloss": float(np.mean(-(ff * np.log(q) + (1 - ff) * np.log(1 - q))))}


def item_belief(cap: dict, vs: BB.ViewSet, meta: dict, nm: BB.NoiseModel, par: BB.Params, corr: str, view_idx=None):
    """-> (Belief, Ec, Eb, geo).  vs must be prepared for the same views as meta['times'] (or the subset view_idx of them)."""
    sig0 = sigma0_of(meta, nm)
    tol = max(3e-3, 2 * sig0)
    Ec, Eb, geo = BB.item_evidence(cap, vs, tol, nm.kappa)
    times = vs.times
    w = BB.temper_weight(times, corr)
    b = BB.build_belief(cap, Ec, Eb, geo, w, par, cap.get("owner_ok"))
    return b, Ec, Eb, geo


def run(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--tag", default="bay")
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--config", action="append", required=True,
                    help="LABEL|PARAMS.json|corr|noise  (corr in indep, doc, sim; noise in scan, doc_v2, doc_v3b, doc_real); optional 5th field: prior override (fit, half, frac)")
    ap.add_argument("--out-dir", type=Path, required=True, help="one LABEL.jsonl per config")
    ap.add_argument("--mc", default="", help="comma list of config labels that also get the Monte Carlo interval")
    ap.add_argument("--mc-control", default="", help="comma list of labels that also get the independent-voxel control interval (label + '_indepvox' column set)")
    ap.add_argument("--ell-mm", type=float, default=8.0)
    ap.add_argument("--tau", type=float, default=1.0)
    ap.add_argument("--draws", type=int, default=300)
    ap.add_argument("--scenes", type=Path, default=None, help="list of scene ids (one per line); default = every capture found")
    ap.add_argument("--set", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    cfgs = []
    for c in a.config:
        f = c.split("|") if "|" in c else c.split(",")        # "," keeps the spec shell-safe inside sbatch ARGS strings
        par = BB.Params.from_json(json.loads(Path(f[1]).read_text()))
        if len(f) > 4 and f[4]:
            par.prior = f[4]
        cfgs.append({"label": f[0], "par": par, "corr": f[2], "noise": f[3]})
    mc_labels = {x for x in a.mc.split(",") if x}
    ctl_labels = {x for x in a.mc_control.split(",") if x}
    want = None if a.scenes is None else {s.strip() for s in a.scenes.read_text().splitlines() if s.strip()}
    a.out_dir.mkdir(parents=True, exist_ok=True)
    seen = {}
    for c in cfgs:
        fp = a.out_dir / f"{c['label']}{'' if a.nshards == 1 else f'.{a.shard}'}.jsonl"
        seen[c["label"]] = set()
        if fp.exists():
            for ln in fp.read_text().splitlines():
                try:
                    r = json.loads(ln)
                    seen[c["label"]].add((r["scene"], r["rung"]))
                except Exception:                                                                # noqa: BLE001
                    pass
    todo = []
    for rung in a.rungs.split(","):
        for sdir in sorted((a.root / a.tag / rung).glob("*")):
            if a.set and sdir.name != a.set:
                continue
            for jf in sorted(sdir.glob("s*.json")):
                if want is None or jf.stem in want:
                    todo.append((sdir.name, jf.stem, rung))
    todo = todo[a.shard::a.nshards]
    files = {c["label"]: open(a.out_dir / f"{c['label']}{'' if a.nshards == 1 else f'.{a.shard}'}.jsonl", "a") for c in cfgs}
    for sset, scene, rung in todo:
        t0 = time.time()
        ld = load_scene(a.root, a.tag, sset, scene, rung)
        if ld is None:
            continue
        meta, items, rows, _ = ld
        vs_by_noise: dict = {}
        for c in cfgs:
            if (scene, rung) in seen[c["label"]]:
                continue
            nm = BB.NOISE_PRESETS[c["noise"]]
            if c["noise"] not in vs_by_noise:
                vs_by_noise[c["noise"]] = (scene_viewset(meta, a.root, a.tag, nm), {})
            vs, evid = vs_by_noise[c["noise"]]
            for gid, cap in items.items():
                if gid not in evid:
                    sig0 = sigma0_of(meta, nm)
                    evid[gid] = BB.item_evidence(cap, vs, max(3e-3, 2 * sig0), nm.kappa)
                Ec, Eb, geo = evid[gid]
                w = BB.temper_weight(vs.times, c["corr"])
                b = BB.build_belief(cap, Ec, Eb, geo, w, c["par"], cap.get("owner_ok"))
                s = BB.summarize(b)
                row = rows.get(gid, {})
                p = b.p()
                out = {"scene": scene, "set": sset, "rung": rung, "gid": gid, "path": cap["path"], "label": c["label"], "noise": c["noise"], "corr": c["corr"], "prior": c["par"].prior,
                       "n_views": len(vs), **s, **voxel_scores(p, cap["f"]),
                       "gt_ml": row.get("gt_ml"), "v_final_ml": row.get("v_final_ml"), "total_ml": row.get("total_ml"), "hidden": row.get("hidden"), "far": row.get("far"),
                       "survivors_ml": row.get("survivors_ml"), "carve_raw_ml": row.get("carve_raw_ml"), "shell": row.get("shell"), "hidden_model": row.get("hidden_model"),
                       "true_grid_ml": row.get("true_grid_ml"), "sigma_mm": meta.get("sigma_mm"), "margin_mm": meta.get("margin_mm"),
                       "f_sum_ml": float(cap["f"].astype(float).sum() * cap["vox"] ** 3 * 1e6)}
                if c["label"] in mc_labels:
                    d = BB.mc_volumes(b, a.ell_mm * 1e-3, a.tau, a.draws, seed=gid)
                    out.update({"mc_mean_ml": float(d.mean()), "mc_sd_ml": float(d.std())})
                    if row.get("gt_ml") is not None:
                        out.update(BB.interval_coverage(d, float(row["gt_ml"])))
                    if c["label"] in ctl_labels:
                        d0 = BB.mc_volumes(b, 0.3e-3, 0.0, a.draws, seed=gid)
                        cv0 = BB.interval_coverage(d0, float(row["gt_ml"]))
                        out.update({f"indepvox_{k}": v for k, v in cv0.items()})
                files[c["label"]].write(json.dumps(out, default=float) + "\n")
            files[c["label"]].flush()
        print(scene, rung, f"{len(items)} items {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    run()
