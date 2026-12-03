"""bayesfuse: fit the inverse-sensor-model constants and the prior table on the nightgen TRAIN captures (docs/BAYES_FUSION.md section 2.5).

    python -m eval.bayes_fit collect --root ROOT --tag bay --list TRAIN.txt --noise scan --out ROWS.npz [--ns 3000]
    python -m eval.bayes_fit fit --rows ROWS.npz --corr doc --prior fit|half|frac --out PARAMS.json
    python -m eval.bayes_fit mcfit --root ROOT --tag bay --params PARAMS.json --noise scan --corr doc --out MC.json

collect: for every item of every (scene, rung) capture, a random sample of at most `ns` candidate voxels with (zone code, nF, nB, true occupancy fraction f, scene index) and the scene time stamps.
fit: minimise the soft-label cross-entropy of  expit(theta_zone - w lam_f nF + w lam_o nB)  against f over lam_f, lam_o >= 0, theta_A and (prior == fit) the 25 theta_B bins; ridge 1e-3 per parameter.
mcfit: grid search of the predictive-interval constants (length ell, shared offset sd tau) on TRAIN coverage of the nominal 50 / 80 / 95 % intervals.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from eval import bayes_belief as BB
from eval import bayes_run as R


def collect(root: Path, tag: str, scenes: list[str], rungs: list[str], noise: str, ns: int, seed: int = 0, sset: str = "ng") -> dict:
    nm = BB.NOISE_PRESETS[noise]
    rng = np.random.default_rng(seed)
    cols = {k: [] for k in ("code", "nF", "nB", "f", "scene", "rung", "item", "frac_off", "u", "e")}
    times, names = [], []
    for sc in scenes:
        for ri, rung in enumerate(rungs):
            ld = R.load_scene(root, tag, sset, sc, rung)
            if ld is None:
                continue
            meta, items, rows, _ = ld
            vs = R.scene_viewset(meta, root, tag, nm)
            sidx = len(times)
            times.append(meta["times"])
            names.append(f"{sc}/{rung}")
            for gid, cap in items.items():
                Ec, Eb, geo = BB.item_evidence(cap, vs, max(3e-3, 2 * R.sigma0_of(meta, nm)))
                nF, nB = Ec.astype(np.float32).sum(0), Eb.astype(np.float32).sum(0)
                zi = BB.zone_features(cap, geo, nF, nB)
                vox = float(cap["vox"])
                fp = float(len(cap["ii"]) * vox * vox)
                par = BB.Params(prior="frac")
                off = BB.prior_logit(par, zi, vox, fp)                      # frac-prior logit per voxel (used by the frac option only)
                ok = cap.get("owner_ok", np.ones(len(nF), bool))
                idx = np.nonzero(ok)[0]
                if len(idx) > ns:
                    idx = np.sort(rng.choice(idx, ns, replace=False))
                cols["code"].append(zi.code[idx])
                cols["nF"].append(nF[idx])
                cols["nB"].append(nB[idx])
                cols["f"].append(cap["f"][idx].astype(np.float32))
                cols["scene"].append(np.full(len(idx), sidx, np.int32))
                cols["rung"].append(np.full(len(idx), ri, np.int8))
                cols["item"].append(np.full(len(idx), gid, np.int32))
                cols["frac_off"].append(off[idx].astype(np.float32))
                cols["u"].append(zi.u_mm[idx])
                cols["e"].append(zi.e_mm[idx])
            print(sc, rung, "collected", flush=True)
    out = {k: np.concatenate(v) for k, v in cols.items()}
    out["n_scenes_rungs"] = np.array(len(times))
    out["times_flat"] = np.concatenate(times)
    out["times_len"] = np.array([len(t) for t in times])
    out["names"] = np.array(names)
    return out


def row_weights(Rw: dict, corr: str) -> np.ndarray:
    ends = np.cumsum(Rw["times_len"])
    starts = ends - Rw["times_len"]
    wsc = np.array([BB.temper_weight(Rw["times_flat"][s:e], corr) for s, e in zip(starts, ends)])
    return wsc[Rw["scene"]]


def fit_params(Rw: dict, corr: str, prior: str, ridge: float = 1e-3) -> tuple[BB.Params, dict]:
    w = row_weights(Rw, corr).astype(np.float64)
    code, nF, nB, f = Rw["code"], Rw["nF"].astype(np.float64), Rw["nB"].astype(np.float64), Rw["f"].astype(np.float64)
    nbins = BB.NU * BB.NE
    # parameter vector: [log lam_f, log lam_o, theta_A, theta_B...]
    nB_par = nbins if prior == "fit" else 0
    fixed = np.zeros(len(code))
    if prior == "frac":
        fixed = np.where(code > 0, Rw["frac_off"].astype(np.float64), 0.0)
    elif prior == "half":
        fixed = np.zeros(len(code))
    isA = code == 0
    # sample weights: every item counts equally per voxel sampled (rows are already capped per item)
    def unpack(x):
        return np.exp(x[0]), np.exp(x[1]), x[2], x[3:3 + nB_par]

    def lossgrad(x):
        lf, lo, tA, tB = unpack(x)
        z = np.where(isA, tA, fixed)
        if nB_par:
            z = np.where(isA, tA, tB[np.clip(code - 1, 0, nbins - 1)])
        z = z + w * (-lf * nF + lo * nB)
        p = expit(z)
        ll = -(f * np.log(np.clip(p, 1e-9, 1)) + (1 - f) * np.log(np.clip(1 - p, 1e-9, 1)))
        L = ll.mean() + ridge * (np.sum(x[3:] ** 2) / max(len(x[3:]), 1))
        r = (p - f) / len(f)
        g = np.zeros_like(x)
        g[0] = np.sum(r * w * (-nF)) * lf
        g[1] = np.sum(r * w * nB) * lo
        g[2] = np.sum(r[isA])
        if nB_par:
            g[3:] = np.bincount(np.clip(code - 1, 0, nbins - 1)[~isA], weights=r[~isA], minlength=nbins)
        g[3:] += 2 * ridge * x[3:] / max(len(x[3:]), 1)
        return L, g

    x0 = np.zeros(3 + nB_par)
    x0[0], x0[1], x0[2] = np.log(1.0), np.log(1.0), 3.0
    if nB_par:
        x0[3:] = 0.5
    res = minimize(lossgrad, x0, jac=True, method="L-BFGS-B", options={"maxiter": 500})
    lf, lo, tA, tB = unpack(res.x)
    par = BB.Params(float(lf), float(lo), float(tA), np.asarray(tB if nB_par else np.zeros(nbins), float), prior)
    # report: loss, mean predicted vs mean f by zone
    z = np.where(isA, tA, fixed)
    if nB_par:
        z = np.where(isA, tA, tB[np.clip(code - 1, 0, nbins - 1)])
    p = expit(z + w * (-lf * nF + lo * nB))
    info = {"loss": float(res.fun), "n_rows": int(len(f)), "corr": corr, "prior": prior, "mean_p": float(p.mean()), "mean_f": float(f.mean()),
            "mean_p_A": float(p[isA].mean()), "mean_f_A": float(f[isA].mean()), "mean_p_B": float(p[~isA].mean()) if (~isA).any() else None, "mean_f_B": float(f[~isA].mean()) if (~isA).any() else None,
            "w_mean": float(w.mean()), "converged": bool(res.success), "const_loss": float(-(f * np.log(f.mean()) + (1 - f) * np.log(1 - f.mean())).mean())}
    return par, info


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--root", type=Path, required=True)
    c.add_argument("--tag", default="bay")
    c.add_argument("--list", type=Path, required=True)
    c.add_argument("--rungs", default="B,P,NP")
    c.add_argument("--noise", default="scan")
    c.add_argument("--ns", type=int, default=3000)
    c.add_argument("--set", default="ng")
    c.add_argument("--out", type=Path, required=True)
    f = sub.add_parser("fit")
    f.add_argument("--rows", type=Path, required=True)
    f.add_argument("--corr", default="doc")
    f.add_argument("--prior", default="fit")
    f.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        scenes = [Path(ln.split("\t")[1]).name for ln in a.list.read_text().splitlines() if ln.strip()]
        Rw = collect(a.root, a.tag, scenes, a.rungs.split(","), a.noise, a.ns, sset=a.set)
        np.savez_compressed(a.out, **Rw)
    elif a.cmd == "fit":
        Rw = dict(np.load(a.rows))
        par, info = fit_params(Rw, a.corr, a.prior)
        a.out.write_text(json.dumps({**par.to_json(), "fit": info}, indent=1))
        print(json.dumps(info, indent=1))
        print("lam_f", par.lam_f, "lam_o", par.lam_o, "theta_A", par.theta_A)


if __name__ == "__main__":
    main()
