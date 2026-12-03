"""bayesfuse C3: coverage completeness metrics and stop rules (docs/BAYES_FUSION.md Amendment 5).

    python -m eval.bayes_complete chain --root ROOT --tag TAG --set SET --scene S --params P.json --out DIR [--noise scan --corr doc --rung B --start 24]

For one pool scan (captured with eval.bayes_capture at rung B: the pool's frames are the views) and three frame sequences
    U   the recorded order (an unguided user who keeps scanning),
    G   greedy information gain with the unobserved-only gain (ig3) from scratch,
    G24 the first `start` recorded frames (the stock orbit) then greedy ig3 over the rest,
record after every prefix, per item:
    (a) / (b) the fraction of the hull's SURFACE BLOCKS (4 mm blocks holding boundary voxels of the plane-closed hull; lateral walls and top) that are green under count >= N (a) or count >= N and >= D of 24 direction bins (b),
    (c) the belief completeness C = R_reach / V_E, R_floor, the unseen empty volume U_hat, the expected volume under the three priors,
    truth proxies on the pool grid: U_surv = sum (1 - f) [nF < min_votes] (what the stock carve would still keep that is truly empty), U_empty_unobs = sum (1 - f) [unobserved].
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from eval import bayes_belief as BB
from eval import bayes_ig as IG
from eval import bayes_run as R
from eval import bayes_select as SEL

N_GRID = (2, 5, 10, 20, 40)
D_GRID = (1, 2, 3, 4, 6)                   # D = 1 is rule (a)
EL_EDGES = (30.0, 55.0)                    # elevation bands of the viewing direction: < 30, 30-55, >= 55 deg
N_AZ = 8
RANGE = (0.15, 0.80)
T_REACH = 0.25
AZ_GRID = np.arange(0.0, 360.0, 15.0)      # 24 azimuths
EL_GRID = np.arange(10.0, 81.0, 10.0)      # 10..80 deg
_POP = np.array([bin(i).count("1") for i in range(256)], np.uint8)


def popcount(m: np.ndarray) -> np.ndarray:
    m = m.astype(np.uint32)
    return _POP[m & 255] + _POP[(m >> 8) & 255] + _POP[(m >> 16) & 255]


def surface_structure(cap: dict, geo: dict, ok: np.ndarray) -> dict:
    """Boundary voxels (owner-ok candidates with a lateral or upward neighbour outside the candidate set) and the 4 mm blocks that hold them."""
    nu, nv = (int(s) for s in cap["shape"])
    nh = int(cap["nh"])
    M = BB.to_dense(cap, ok, False)
    P = np.pad(M, ((1, 1), (1, 1), (0, 1)))
    inner = P[1:-1, 1:-1, :-1]
    nb_out = ~P[2:, 1:-1, :-1] | ~P[:-2, 1:-1, :-1] | ~P[1:-1, 2:, :-1] | ~P[1:-1, :-2, :-1] | ~P[1:-1, 1:-1, 1:]
    Bd = inner & nb_out
    ii, jj = cap["ii"], cap["jj"]
    cell, lay = geo["cell"], geo["lay"]
    bvox = Bd[ii[cell], jj[cell], lay]
    key = ((ii[cell] // 2).astype(np.int64) * 4096 + (jj[cell] // 2).astype(np.int64)) * 4096 + (lay // 2).astype(np.int64)
    ukeys = np.unique(key[bvox])
    return {"keys": ukeys, "n_blocks": len(ukeys), "bvox": bvox, "key": key}


def block_centres(cap: dict, keys: np.ndarray) -> np.ndarray:
    vox = float(cap["vox"])
    uv0, u, v, n, d = np.asarray(cap["uv0"], float), np.asarray(cap["u"]), np.asarray(cap["v"]), np.asarray(cap["n"]), float(cap["d"])
    bl = keys % 4096
    bj = (keys // 4096) % 4096
    bi = keys // (4096 * 4096)
    a = uv0[0] + (2 * bi + 1) * vox
    b = uv0[1] + (2 * bj + 1) * vox
    h = (2 * bl + 1) * vox
    fl = np.zeros(len(keys))
    if cap.get("floor_big") is not None:
        m = int(cap["m"])
        fb = np.asarray(cap["floor_big"])
        i0 = np.clip(2 * bi + 1, -m, fb.shape[0] - m - 1) + m
        j0 = np.clip(2 * bj + 1, -m, fb.shape[1] - m - 1) + m
        fl = fb[i0, j0]
    return a[:, None] * u + b[:, None] * v + (h + fl - d)[:, None] * n


def view_coverage(cap: dict, vs: BB.ViewSet, st: dict, centres: np.ndarray):
    """Per view: counts (V, nb) int32 of depth points in each surface block and the direction-bin mask (V, nb) int32 (bit = az_bin * 3 + el_band of the direction block -> camera)."""
    vox = float(cap["vox"])
    uv0, u, v, n, d = np.asarray(cap["uv0"], float), np.asarray(cap["u"]), np.asarray(cap["v"]), np.asarray(cap["n"]), float(cap["d"])
    keys = st["keys"]
    nb = len(keys)
    V = len(vs)
    counts = np.zeros((V, nb), np.int32)
    masks = np.zeros((V, nb), np.int32)
    fb = None if cap.get("floor_big") is None else np.asarray(cap["floor_big"])
    m = int(cap["m"])
    for i in range(V):
        dep = vs.depth[i]
        ok = (dep > RANGE[0]) & (dep < RANGE[1])
        Pw = vs.Pw[i][ok].astype(np.float64)
        a, b = Pw @ u - uv0[0], Pw @ v - uv0[1]
        ci, cj = np.floor(a / vox).astype(np.int64), np.floor(b / vox).astype(np.int64)
        h = Pw @ n + d
        if fb is not None:
            h = h - fb[np.clip(ci, -m, fb.shape[0] - m - 1) + m, np.clip(cj, -m, fb.shape[1] - m - 1) + m]
        cl = np.floor(h / vox).astype(np.int64)
        okk = (ci >= 0) & (cj >= 0) & (cl >= 0) & (ci < 4096 * 2) & (cj < 4096 * 2)
        key = ((ci[okk] // 2) * 4096 + (cj[okk] // 2)) * 4096 + (cl[okk] // 2)
        pos = np.searchsorted(keys, key)
        pos = np.clip(pos, 0, nb - 1)
        hit = keys[pos] == key
        counts[i] = np.bincount(pos[hit], minlength=nb)
        dirv = vs.T[i][:3, 3] - centres
        az = np.arctan2(dirv @ v, dirv @ u)
        hh = dirv @ n
        el = np.degrees(np.arctan2(hh, np.hypot(dirv @ u, dirv @ v)))
        band = (el >= EL_EDGES[0]).astype(int) + (el >= EL_EDGES[1]).astype(int)
        ab = np.floor((az + np.pi) / (2 * np.pi / N_AZ)).astype(int) % N_AZ
        bit = (1 << (ab * 3 + band)).astype(np.int32)
        masks[i] = np.where(counts[i] > 0, bit, 0)
    return counts, masks


def green_fractions(counts: np.ndarray, masks: np.ndarray) -> dict:
    """Fraction of surface blocks green for every (N, D); counts / masks (V, nb) of the views of a prefix."""
    c = counts.sum(0)
    mk = np.bitwise_or.reduce(masks, axis=0) if len(masks) else np.zeros(counts.shape[1], np.int32)
    nd = popcount(mk)
    nb = max(len(c), 1)
    return {f"{N}_{D}": float(((c >= N) & (nd >= D)).sum() / nb) for N in N_GRID for D in D_GRID}


def reach_metrics(plan: IG.ItemPlan, b: BB.Belief, centre: np.ndarray, dist: float, K: np.ndarray) -> dict:
    """R_reach / R_floor: the expected mis-classified volume (min(p, 1 - p) vox^3) in the unobserved hull voxels that some hemisphere camera sees (first-surface probability >= T_REACH) or none does."""
    p = b.p()
    keep = plan.owner_ok
    X = np.concatenate([plan.geo["X"][keep], plan.env]) if len(plan.env) else plan.geo["X"][keep]
    pp = np.concatenate([p[keep], np.full(len(plan.env), IG.P_ENV)])
    n = int(keep.sum())
    cap = plan.cap
    nn, u, v = np.asarray(cap["n"]), np.asarray(cap["u"]), np.asarray(cap["v"])
    tmax = np.zeros(n)
    for el in EL_GRID:
        for az in AZ_GRID:
            T = IG.lookat(centre, nn, u, v, float(az), float(el), dist)
            tmax = np.maximum(tmax, IG.visibility(X, pp, K, T, plan.shape_px, plan.pix_group)[:n])
    unobs = ~b.observed()[keep]
    mis = np.minimum(p[keep], 1 - p[keep]) * plan.vm
    reach = unobs & (tmax >= T_REACH)
    out = {"R_reach_ml": float(mis[reach].sum()), "R_floor_ml": float(mis[unobs & ~reach].sum()), "n_reach_vox": int(reach.sum()), "n_unobs_vox": int(unobs.sum())}
    return out


def truth_proxies(plan: IG.ItemPlan, sel: list[int]) -> dict:
    f = plan.cap["f"].astype(float)
    ok = plan.owner_ok
    nF = plan.Ec[sel].astype(np.float32).sum(0)
    nB = plan.Eb[sel].astype(np.float32).sum(0)
    mv = max(2, int(np.ceil(0.05 * len(sel))))
    unobs = (nF + nB) < BB.OBS_MIN
    return {"U_surv_ml": float(((1 - f) * (nF < mv) * ok).sum() * plan.vm), "U_empty_unobs_ml": float(((1 - f) * unobs * ok).sum() * plan.vm), "V_gt_grid_ml": float((f * ok).sum() * plan.vm)}


def step_record(plan: IG.ItemPlan, sel: list[int], cov: tuple, centre: np.ndarray, dist: float, K: np.ndarray, pars: dict, with_reach: bool) -> dict:
    out = {"k": len(sel)}
    for name, par in pars.items():
        pl = IG.ItemPlan(plan.cap, plan.Ec, plan.Eb, plan.geo, par, plan.times, plan.corr, plan.env, plan.shape_px, plan.K, plan.owner_ok, plan.pix_group)
        bb = pl.belief(sel)
        out[f"v_exp_{name}"] = float(bb.p().sum() * plan.vm)
        if name == "fit":
            s = BB.summarize(bb)
            out["U_hat_ml"], out["frac_observed"], out["entropy_bits"] = s["unseen_empty_ml"], s["frac_observed"], s["entropy_bits"]
            if with_reach:
                out.update(reach_metrics(plan, bb, centre, dist, K))
                out["C"] = out["R_reach_ml"] / max(out["v_exp_fit"], 1e-9)
    out.update(truth_proxies(plan, sel))
    counts, masks = cov
    out["green"] = green_fractions(counts[sel], masks[sel])
    return out


def chain_cmd(a) -> None:
    root = Path(a.root)
    par = BB.Params.from_json(json.loads(Path(a.params).read_text()))
    pars = {"fit": par}
    for name in ("half", "frac"):
        pj = Path(a.params).with_name(Path(a.params).name.replace("_fit", f"_{name}"))
        pp = BB.Params.from_json(json.loads(pj.read_text()))
        pars[name] = pp
    nm = BB.NOISE_PRESETS[a.noise]
    t0 = time.time()
    meta, vs, plans, cents, rows = SEL.build_plans(root, a.tag, a.set, a.scene, par, nm, a.corr, a.rung)
    n = len(vs)
    K = vs.K[0]
    structs, covs, dists = {}, {}, {}
    for gid, plan in plans.items():
        st = surface_structure(plan.cap, plan.geo, plan.owner_ok)
        cen = block_centres(plan.cap, st["keys"])
        structs[gid] = st
        covs[gid] = view_coverage(plan.cap, vs, st, cen)
        dists[gid] = SEL.stock_distance(meta, cents[gid])
    cams = vs.T
    chains = {"U": list(range(n))}
    chains["G"], _ = IG.greedy_select(list(plans.values()), cams, n, K=K, mode="v3")
    start = min(a.start, n)
    chains["G24"], _ = IG.greedy_select(list(plans.values()), cams, n, first=list(range(start)), K=K, mode="v3")
    out = {"scene": a.scene, "pool_n": n, "start": start, "view_idx": meta["view_idx"].tolist(), "chains": {}, "surface_blocks": {str(g): structs[g]["n_blocks"] for g in plans}, "items": {}}
    for g, plan in plans.items():
        r = rows[g]
        out["items"][str(g)] = {"gt_ml": r.get("gt_ml"), "kind": r.get("kind"), "food_kind": r.get("food_kind"), "convexity": r.get("convexity"), "path": plan.cap["path"], "name": r.get("name"),
                                "hidden": r.get("hidden"), "far": r.get("far"), "n_vox": int(plan.owner_ok.sum())}
    out["el_all"] = {str(g): SEL.cam_elevation(cams, cents[g], np.asarray(plans[g].cap["n"])).tolist() for g in plans}
    for cname, order in chains.items():
        steps = []
        k0 = 6 if cname == "U" else (6 if cname == "G" else start)
        for k in range(k0, n + 1):
            sel = list(order[:k])
            rec = {"k": k, "last": int(order[k - 1]), "items": {}}
            for gid, plan in plans.items():
                rec["items"][str(gid)] = step_record(plan, sel, covs[gid], cents[gid], dists[gid], K, pars, True)
            steps.append(rec)
        out["chains"][cname] = {"order": [int(x) for x in order], "steps": steps}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / f"{a.scene}.chain.json").write_text(json.dumps(out, default=float))
    print(a.scene, "items", len(plans), "pool", n, f"{time.time() - t0:.0f}s", flush=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("chain")
    c.add_argument("--root", required=True)
    c.add_argument("--tag", required=True)
    c.add_argument("--set", default="lowring")
    c.add_argument("--scene", required=True)
    c.add_argument("--params", required=True, help="params_<corr>_fit.json (the _half / _frac siblings are read from the same directory)")
    c.add_argument("--noise", default="scan")
    c.add_argument("--corr", default="doc")
    c.add_argument("--rung", default="B")
    c.add_argument("--start", type=int, default=24)
    c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    chain_cmd(a)


if __name__ == "__main__":
    main()
