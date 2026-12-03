"""bayesfuse: fit the inverse-sensor-model constants and the prior table on the nightgen TRAIN captures (docs/BAYES_FUSION.md section 2.5).

    python -m eval.bayes_fit collect --root ROOT --tag bay --list TRAIN.txt --noise scan --out ROWS.npz [--ns 3000]
    python -m eval.bayes_fit fit --rows ROWS.npz --corr doc --prior fit|half|frac --out PARAMS.json
    python -m eval.bayes_fit mcfit --root ROOT --tag bay --params PARAMS.json --noise scan --corr doc --out MC.json

collect: for every item of every (scene, rung) capture, a random sample of at most `ns` candidate voxels with (zone code, nF, nB, true occupancy fraction f, scene index) and the scene time stamps.
fit: minimise the soft-label cross-entropy of  expit(theta_zone - w lam_f nF + w lam_o nB)  against f over lam_f, lam_o >= 0 (per zone A / B), theta_A (5 outline-distance bins) and (prior == fit) the 25 theta_B bins; ridge 1e-3 per parameter.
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
                Ec, Eb, geo = BB.item_evidence(cap, vs, max(3e-3, 2 * R.sigma0_of(meta, nm)), nm.kappa)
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
    """Soft-label cross-entropy fit of  L = theta_zone + w (- lam_f(zone) nF + lam_o(zone) nB);  lam_{f,o}^{A,B} >= 0 (log-parametrised), theta_A (NA outline-distance bins), theta_B (NU x NE table when prior == fit)."""
    w = row_weights(Rw, corr).astype(np.float64)
    code, nF, nB, f = Rw["code"], Rw["nF"].astype(np.float64), Rw["nB"].astype(np.float64), Rw["f"].astype(np.float64)
    nA, nbins = BB.NA, BB.NU * BB.NE
    nBp = nbins if prior == "fit" else 0
    isB = code >= nA
    cA = np.clip(code, 0, nA - 1)
    cB = np.clip(code - nA, 0, nbins - 1)
    fixed = np.where(isB, Rw["frac_off"].astype(np.float64), 0.0) if prior == "frac" else np.zeros(len(code))
    n_pen = nA + nBp

    def unpack(x):
        return np.exp(x[0]), np.exp(x[1]), np.exp(x[2]), np.exp(x[3]), x[4:4 + nA], x[4 + nA:4 + nA + nBp]

    def lossgrad(x):
        lfA, lfB, loA, loB, tA, tB = unpack(x)
        lf = np.where(isB, lfB, lfA)
        lo = np.where(isB, loB, loA)
        base = np.where(isB, (tB[cB] if nBp else fixed), tA[cA])
        p = expit(base + w * (-lf * nF + lo * nB))
        ll = -(f * np.log(np.clip(p, 1e-9, 1)) + (1 - f) * np.log(np.clip(1 - p, 1e-9, 1)))
        L = ll.mean() + ridge * np.sum(x[4:] ** 2) / max(n_pen, 1)
        r = (p - f) / len(f)
        g = np.zeros_like(x)
        g[0] = np.sum(r[~isB] * w[~isB] * (-nF[~isB])) * lfA
        g[1] = np.sum(r[isB] * w[isB] * (-nF[isB])) * lfB
        g[2] = np.sum(r[~isB] * w[~isB] * nB[~isB]) * loA
        g[3] = np.sum(r[isB] * w[isB] * nB[isB]) * loB
        g[4:4 + nA] = np.bincount(cA[~isB], weights=r[~isB], minlength=nA)
        if nBp:
            g[4 + nA:] = np.bincount(cB[isB], weights=r[isB], minlength=nbins)
        g[4:] += 2 * ridge * x[4:] / max(n_pen, 1)
        return L, g

    x0 = np.zeros(4 + nA + nBp)
    x0[:4] = np.log([1.0, 1.0, 0.2, 0.2])
    x0[4:4 + nA] = 3.0
    if nBp:
        x0[4 + nA:] = 0.5
    res = minimize(lossgrad, x0, jac=True, method="L-BFGS-B", options={"maxiter": 800})
    lfA, lfB, loA, loB, tA, tB = unpack(res.x)
    par = BB.Params(float(lfA), float(lfB), float(loA), float(loB), np.asarray(tA, float), np.asarray(tB if nBp else np.zeros(nbins), float), prior)
    lf = np.where(isB, lfB, lfA)
    lo = np.where(isB, loB, loA)
    base = np.where(isB, (tB[cB] if nBp else fixed), tA[cA])
    p = expit(base + w * (-lf * nF + lo * nB))
    info = {"loss": float(res.fun), "n_rows": int(len(f)), "corr": corr, "prior": prior, "mean_p": float(p.mean()), "mean_f": float(f.mean()),
            "mean_p_A": float(p[~isB].mean()), "mean_f_A": float(f[~isB].mean()), "mean_p_B": float(p[isB].mean()) if isB.any() else None, "mean_f_B": float(f[isB].mean()) if isB.any() else None,
            "w_mean": float(w.mean()), "converged": bool(res.success), "const_loss": float(-(f * np.log(f.mean()) + (1 - f) * np.log(1 - f.mean())).mean())}
    return par, info


def mcfit(root: Path, tag: str, scenes: list[str], par: BB.Params, noise: str, corr: str, rungs: list[str], every: int = 2, draws: int = 100, ells=(4.0, 8.0, 16.0), taus=(0.0, 0.5, 1.0, 2.0),
          sset: str = "ng") -> dict:
    """Grid search of the interval constants (ell mm, tau) on TRAIN coverage of the 50 / 80 / 95 % intervals (docs/BAYES_FUSION.md 0.2): the pair with the smallest mean |empirical - nominal| coverage."""
    nm = BB.NOISE_PRESETS[noise]
    cnt = {(e, t): {q: [] for q in (50, 80, 95)} for e in ells for t in taus}
    wid = {(e, t): [] for e in ells for t in taus}
    for sc in scenes:
        for rung in rungs:
            ld = R.load_scene(root, tag, sset, sc, rung)
            if ld is None:
                continue
            meta, items, rows, _ = ld
            vs = R.scene_viewset(meta, root, tag, nm)
            for gid in sorted(items)[::every]:
                b, _, _, _ = R.item_belief(items[gid], vs, meta, nm, par, corr)
                gt = float(rows[gid]["gt_ml"])
                for (e, t) in cnt:
                    d = BB.mc_volumes(b, e * 1e-3, t, draws, seed=gid)
                    c = BB.interval_coverage(d, gt)
                    for q in (50, 80, 95):
                        cnt[(e, t)][q].append(c[f"cover_{q}"])
                    wid[(e, t)].append(c["width_80_ml"] / gt)
            print(sc, rung, "mcfit", flush=True)
    table = []
    for (e, t), v in cnt.items():
        cov = {q: float(np.mean(v[q])) for q in v}
        err = float(np.mean([abs(cov[q] - q / 100) for q in cov]))
        table.append({"ell_mm": e, "tau": t, "cover": cov, "mean_abs_err": err, "median_rel_width_80": float(np.median(wid[(e, t)])), "n": len(wid[(e, t)])})
    best = min(table, key=lambda r: (round(r["mean_abs_err"], 3), r["ell_mm"], r["tau"]))
    return {"best": best, "table": table}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mcfit")
    m.add_argument("--root", type=Path, required=True)
    m.add_argument("--tag", default="bay")
    m.add_argument("--list", type=Path, required=True)
    m.add_argument("--params", type=Path, required=True)
    m.add_argument("--rungs", default="B,P,NP")
    m.add_argument("--noise", default="scan")
    m.add_argument("--corr", default="doc")
    m.add_argument("--every", type=int, default=2)
    m.add_argument("--draws", type=int, default=100)
    m.add_argument("--out", type=Path, required=True)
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
    if a.cmd == "mcfit":
        scenes = [Path(ln.split("\t")[1]).name for ln in a.list.read_text().splitlines() if ln.strip()]
        par = BB.Params.from_json(json.loads(a.params.read_text()))
        res = mcfit(a.root, a.tag, scenes, par, a.noise, a.corr, a.rungs.split(","), a.every, a.draws)
        a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps(res["best"], indent=1))
        return
    if a.cmd == "collect":
        scenes = [Path(ln.split("\t")[1]).name for ln in a.list.read_text().splitlines() if ln.strip()]
        Rw = collect(a.root, a.tag, scenes, a.rungs.split(","), a.noise, a.ns, sset=a.set)
        np.savez_compressed(a.out, **Rw)
    elif a.cmd == "fit":
        Rw = dict(np.load(a.rows))
        par, info = fit_params(Rw, a.corr, a.prior)
        a.out.write_text(json.dumps({**par.to_json(), "fit": info}, indent=1))
        print(json.dumps(info, indent=1))
        print("lam_f A/B", par.lam_f_A, par.lam_f_B, "lam_o A/B", par.lam_o_A, par.lam_o_B, "theta_A", par.theta_A)


if __name__ == "__main__":
    main()
