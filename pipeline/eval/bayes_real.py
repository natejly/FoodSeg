"""bayesfuse A5 (anecdote): the occupancy belief on the 2 real phone scans of docs/REAL_CHECK.md (kiwi + sweet potato on a plate and on a paper towel; 4 weighed items).

    python -m eval.bayes_real --scans SCAN_DIR [SCAN_DIR ...] --masks-from MASKS_ROOT --params PARAMS.json --out OUT.json [--noise scan,doc_real] [--corr doc,indep] [--ell-mm 8 --tau 1]

The shipped run_meal (stored SAM 3 masks of the original real run with oracle names, learned correction OFF, all frames, merge by name: `eval.realcheck_run` setup) is run once per scan with the carve
grids and views captured as `eval.bayes_capture` does; the belief of every item is computed with the TRAIN-fitted constants (no tuning on these scans) and reported next to the stock volume and the
truth volume (weighed mass / handbook density: kiwi 90.5 mL, sweet potato 252 mL).  No per-voxel truth exists: N = 4 numbers.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from eval import bayes_belief as BB

TRUTH_ML = {"kiwi": 90.5, "sweet potato": 252.0}


def run_scan(scan: Path, masks_from: Path, work: Path, par: BB.Params, noises: list[str], corrs: list[str], ell_mm: float, tau: float, draws: int) -> dict:
    import foodscan.run_meal as RM

    from eval import bayes_capture as BC
    from eval import realcheck_run as RC
    from eval import surfbias_run as SR
    t0 = time.time()
    N = sum(1 for ln in (scan / "frames.jsonl").read_text().splitlines() if ln.strip())
    msrc = masks_from / scan.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    wd = work / scan.name
    RC.make_work(scan, msrc, wd, list(range(N)))
    rec: dict = {}
    restore0 = SR.install_capture(rec)
    restore1, _ = BC._install(rec)
    try:
        res = RM.run(wd, masks_dir=wd / "masks", nutrition=False, poses="arkit", merge="name", volume="auto")
    finally:
        restore1()
        restore0()
    views = rec["views_all"]
    meta = {"sigma_mm": (res.get("support") or {}).get("carve", {}).get("sigma_mm"), "scene": scan.name}
    out = {"scan": scan.name, "n_frames": N, "n_views": len(views), "carve": (res.get("support") or {}).get("carve"), "items": [], "seconds": None}
    caps = {c["id"]: c for c in rec.get("caps", [])}
    for it in res["items"]:
        cap = caps.get(int(it["id"]))
        if cap is None:
            out["items"].append({"id": it["id"], "name": it.get("name"), "volume_pipeline_ml": it.get("volume_pipeline_ml") or it.get("volume_ml"), "note": "no carve grid (plane-closing path)"})
            continue
        row = {"id": int(it["id"]), "name": it.get("name"), "volume_stock_ml": it.get("volume_pipeline_ml") if it.get("volume_pipeline_ml") is not None else it.get("volume_ml"),
               "truth_ml": TRUTH_ML.get(it.get("name")), "variants": {}}
        for noise in noises:
            nm = BB.NOISE_PRESETS[noise]
            sig0 = nm.sigma0_m if nm.sigma0_m is not None else max((meta["sigma_mm"] or 1.0) / 1000.0, nm.sigma_floor_m)
            vs = BB.ViewSet(np.stack([v[0] for v in views]), np.stack([v[1] for v in views]), np.stack([v[2] for v in views]).astype(np.float32),
                            np.stack([c if c is not None else np.full(views[0][2].shape, 2, np.uint8) for c in rec["view_conf"]]), rec["view_t"])
            vs = BB.prepare_views(vs, nm, sig0)
            Ec, Eb, geo = BB.item_evidence(cap, vs, max(3e-3, 2 * sig0), nm.kappa)
            for corr in corrs:
                w = BB.temper_weight(vs.times, corr)
                b = BB.build_belief(cap, Ec, Eb, geo, w, par, cap.get("owner_ok"))
                s = BB.summarize(b)
                d = BB.mc_volumes(b, ell_mm * 1e-3, tau, draws, seed=int(it["id"]))
                row["variants"][f"{noise}|{corr}"] = {**{k: s[k] for k in ("v_exp_ml", "v_obs_ml", "v_unobs_ml", "unseen_empty_ml", "unseen_share", "unobs_share", "frac_observed", "entropy_per_ml", "hull_ml", "w")},
                                                      "sigma0_mm": 1e3 * sig0, **BB.interval_coverage(d, row["truth_ml"] if row["truth_ml"] else float("nan")), "mc_mean_ml": float(d.mean())}
        out["items"].append(row)
    out["seconds"] = round(time.time() - t0, 1)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=Path("/tmp/bayes_real_work"))
    ap.add_argument("--params", type=Path, required=True)
    ap.add_argument("--noise", default="scan,doc_real")
    ap.add_argument("--corr", default="doc,indep")
    ap.add_argument("--ell-mm", type=float, default=8.0)
    ap.add_argument("--tau", type=float, default=1.0)
    ap.add_argument("--draws", type=int, default=300)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    par = BB.Params.from_json(json.loads(a.params.read_text()))
    res = [run_scan(sc, a.masks_from, a.work, par, a.noise.split(","), a.corr.split(","), a.ell_mm, a.tau, a.draws) for sc in a.scans]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
