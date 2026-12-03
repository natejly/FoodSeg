"""bayesfuse C: information-gain view selection on a pool scan (C1), next-best-view maps (C2) and the compute-cost measurement.

    python -m eval.bayes_select plan --root ROOT --tag TAG --set SET --scene S --params P.json --noise scan --corr doc --ks 8,12,16,24 --draws 20 --out DIR
    python -m eval.bayes_select nbv  --root ROOT --tag TAG --rung B --params P.json --out DIR [--scenes LIST] [--low-root LOWROOT --low-tag TAG2]
    python -m eval.bayes_select cost --root ROOT --tag TAG --scene S --params P.json

plan: the pool scan must have been captured at rung B with eval.bayes_capture (all frames of the pool are the views); writes DIR/<scene>.sel.json:
      {'subsets': {name: [frame indices]}, 'rows': per (item, arm, k, draw) belief metrics on the pool grid (observed share, unseen empty volume, entropy, per-voxel log-loss), 'gains': greedy gain per step}.
      Arms: ig (greedy information gain; sequential: after every pick the belief gets that frame's recorded evidence), uniform (evenly spaced), random (`draws` draws without replacement).
nbv:  per item of a stock capture, the gain map over a hemisphere grid (24 azimuths x 10..80 deg) about the item centre at the median stock camera distance, from the belief of all the capture's views only;
      with --low-root the predicted gain of the actual extra frames of a larger pool capture (the frames after the first n of the stock capture) is written next to it.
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

EL_GRID = np.arange(10.0, 81.0, 10.0)
AZ_GRID = np.arange(0.0, 360.0, 15.0)


def subset_indices(n: int, k: int) -> list[int]:
    return sorted(set(np.round(np.linspace(0, n - 1, k, endpoint=False)).astype(int).tolist()))


def item_centre(cap: dict, geo: dict, ok: np.ndarray) -> np.ndarray:
    return geo["X"][ok].mean(0)


def cam_elevation(T: np.ndarray, centre: np.ndarray, n: np.ndarray) -> np.ndarray:
    d = T[:, :3, 3] - centre
    h = d @ n
    r = np.linalg.norm(d - h[:, None] * n, axis=1)
    return np.degrees(np.arctan2(h, r))


def build_plans(root: Path, tag: str, sset: str, scene: str, par: BB.Params, nm: BB.NoiseModel, corr: str, rung: str = "B"):
    ld = R.load_scene(root, tag, sset, scene, rung)
    if ld is None:
        raise FileNotFoundError(f"{tag}/{rung}/{sset}/{scene}")
    meta, items, rows, js = ld
    vs = R.scene_viewset(meta, root, tag, nm)
    sig0 = R.sigma0_of(meta, nm)
    plans, cents = {}, {}
    for gid, cap in items.items():
        Ec, Eb, geo = BB.item_evidence(cap, vs, max(3e-3, 2 * sig0), nm.kappa)
        env = None
        if "env_xyz" in meta:
            env = meta["env_xyz"][meta["env_lab"] != gid].astype(float)
        ok = cap.get("owner_ok", np.ones(Ec.shape[1], bool))
        plans[gid] = IG.ItemPlan(cap, Ec, Eb, geo, par, vs.times, corr, env, vs.depth.shape[1:], vs.K[0], ok)
        cents[gid] = item_centre(cap, geo, ok)
    return meta, vs, plans, cents, rows


def belief_metrics(plan: IG.ItemPlan, sel: list[int]) -> dict:
    b = plan.belief(sel)
    s = BB.summarize(b)
    out = {k: s[k] for k in ("v_exp_ml", "unobs_hull_ml", "unseen_empty_ml", "unseen_empty_all_ml", "frac_observed", "entropy_bits", "zoneB_hull_ml", "hull_ml", "w")}
    out.update(R.voxel_scores(b.p(), plan.cap["f"]))
    from eval import bayes_complete as BC
    out.update(BC.truth_proxies(plan, sel))               # U_surv, U_empty_unobs (true, on the pool grid), V_gt_grid
    return out


def plan_cmd(a) -> None:
    root = Path(a.root)
    par = BB.Params.from_json(json.loads(Path(a.params).read_text()))
    nm = BB.NOISE_PRESETS[a.noise]
    ks = [int(k) for k in a.ks.split(",")]
    t0 = time.time()
    meta, vs, plans, cents, rows = build_plans(root, a.tag, a.set, a.scene, par, nm, a.corr)
    n = len(vs)
    cams = vs.T
    subsets: dict[str, list[int]] = {}
    arms: dict[str, tuple] = {}
    order, gains = IG.greedy_select(list(plans.values()), cams, max(ks), K=vs.K[0], mode="v1")
    order2, gains2 = IG.greedy_select(list(plans.values()), cams, max(ks), K=vs.K[0], mode="v2")
    order3, gains3 = IG.greedy_select(list(plans.values()), cams, max(ks), K=vs.K[0], mode="v3")
    for k in ks:
        subsets[f"ig_k{k}"] = sorted(order[:k])
        arms[f"ig_k{k}"] = ("ig", k, -1)
        subsets[f"ig2_k{k}"] = sorted(order2[:k])
        arms[f"ig2_k{k}"] = ("ig2", k, -1)
        subsets[f"ig3_k{k}"] = sorted(order3[:k])
        arms[f"ig3_k{k}"] = ("ig3", k, -1)
        subsets[f"uniform_k{k}"] = subset_indices(n, k)
        arms[f"uniform_k{k}"] = ("uniform", k, -1)
        for d in range(a.draws):
            rng = np.random.default_rng([1000 + d, k, int(a.scene.lstrip("s") or 0)])
            nm_ = f"rand_d{d:02d}_k{k}"
            subsets[nm_] = sorted(rng.choice(n, k, replace=False).tolist())
            arms[nm_] = ("random", k, d)
    out_rows = []
    for name, sel in subsets.items():
        arm, k, d = arms[name]
        for gid, plan in plans.items():
            m = belief_metrics(plan, sel)
            el = cam_elevation(cams[sel], cents[gid], np.asarray(plan.cap["n"]))
            out_rows.append({"scene": a.scene, "gid": gid, "subset": name, "arm": arm, "k": k, "draw": d, **m, "el_mean": float(el.mean()), "el_min": float(el.min()), "n_low30": int((el < 30).sum())})
    # elevations of every pool frame about each item (for the 'picks low views' analysis)
    el_all = {str(g): cam_elevation(cams, cents[g], np.asarray(plans[g].cap["n"])).tolist() for g in plans}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / f"{a.scene}.sel.json").write_text(json.dumps({"scene": a.scene, "pool_n": n, "view_idx": meta["view_idx"].tolist(), "subsets": subsets, "ig_order": order, "ig_gains": gains, "ig2_order": order2, "ig2_gains": gains2, "ig3_order": order3, "ig3_gains": gains3,
                                                                   "rows": out_rows, "el_all": el_all, "seconds": round(time.time() - t0, 1)}, default=float))
    print(a.scene, "items", len(plans), "subsets", len(subsets), f"{time.time() - t0:.0f}s", flush=True)


def stock_distance(meta: dict, cent: np.ndarray) -> float:
    return float(np.median(np.linalg.norm(meta["T"][:, :3, 3] - cent, axis=1)))


def nbv_cmd(a) -> None:
    root = Path(a.root)
    par = BB.Params.from_json(json.loads(Path(a.params).read_text()))
    nm = BB.NOISE_PRESETS[a.noise]
    want = None if a.scenes is None else {s.strip() for s in Path(a.scenes).read_text().splitlines() if s.strip()}
    out_rows = []
    for jf in sorted((root / a.tag / a.rung).glob("*/s*.json")):
        sset, scene = jf.parent.name, jf.stem
        if want is not None and scene not in want:
            continue
        if (Path(a.out) / f"{scene}.nbv.json").exists():
            continue
        t0 = time.time()
        meta, vs, plans, cents, rows = build_plans(root, a.tag, sset, scene, par, nm, a.corr, a.rung)
        sc_rows = []
        for gid, plan in plans.items():
            for i in range(len(vs)):
                plan.add(i)
            cap = plan.cap
            n, u, v = np.asarray(cap["n"]), np.asarray(cap["u"]), np.asarray(cap["v"])
            dist = stock_distance(meta, cents[gid])
            G = IG.hemisphere_map(plan, cents[gid], n, u, v, dist, AZ_GRID, EL_GRID, vs.K[0])
            G3 = IG.hemisphere_map(plan, cents[gid], n, u, v, dist, AZ_GRID, EL_GRID, vs.K[0], only_unobs=True)
            row = {"scene": scene, "gid": gid, "rung": a.rung, "dist": dist, "map": G.tolist(), "el_gain": G.mean(1).tolist(), "map_unseen": G3.tolist(), "el_gain_unseen": G3.mean(1).tolist(),
                   "path": cap["path"], "kind": rows[gid].get("kind"), "convexity": rows[gid].get("convexity"), "far": rows[gid].get("far"), "hidden": rows[gid].get("hidden"),
                   "gt_ml": rows[gid].get("gt_ml"), "min_el_stock": float(cam_elevation(vs.T, cents[gid], n).min()),
                   "belief_now": belief_metrics(plan, list(range(len(vs))))}
            if a.low_root:                                  # predicted gain of the extra frames of a larger pool capture of the same scene
                ld = R.load_scene(Path(a.low_root), a.low_tag, a.low_set, scene, a.rung)
                if ld is not None:
                    mt = ld[0]
                    extra = mt["T"][len(vs):]
                    gains = [plan.gain(T, vs.K[0]) for T in extra]
                    gains3 = [plan.gain(T, vs.K[0], only_unobs=True) for T in extra]
                    row["low_gain_each"] = gains
                    row["low_gain_sum"] = float(np.sum(gains))
                    row["low_gain_each_unseen"] = gains3
                    row["low_gain_sum_unseen"] = float(np.sum(gains3))
                    row["low_el"] = cam_elevation(extra, cents[gid], n).tolist()
            sc_rows.append(row)
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / f"{scene}.nbv.json").write_text(json.dumps(sc_rows, default=float))
        print(scene, len(sc_rows), f"{time.time() - t0:.0f}s", flush=True)


def cost_cmd(a) -> None:
    """CPU time of the belief pieces on this machine (single thread): per-frame evidence + belief update, the gain of one candidate camera, a 192-camera map."""
    root = Path(a.root)
    par = BB.Params.from_json(json.loads(Path(a.params).read_text()))
    nm = BB.NOISE_PRESETS[a.noise]
    ld = R.load_scene(root, a.tag, a.set, a.scene, a.rung)
    meta, items, rows, _ = ld
    z = np.load(root / a.tag / "depth" / f"{meta['scene']}_{meta['kind']}.npz")
    vs0 = BB.ViewSet(meta["K"], meta["T"], z["depth"], z["conf"], meta["times"])
    cp = time.process_time
    t = cp()
    vs = BB.prepare_views(vs0, nm, R.sigma0_of(meta, nm))
    t_prep = (cp() - t) / len(vs)
    res = {"scene": a.scene, "n_views": len(vs), "per_frame_sigma_and_world_points_s": t_prep, "items": []}
    for gid, cap in items.items():
        n_vox = int(cap["cand"].sum())
        t = cp()
        Ec, Eb, geo = BB.item_evidence(cap, vs, 3e-3)
        t_ev = (cp() - t) / len(vs)
        t = cp()
        b = BB.build_belief(cap, Ec, Eb, geo, 0.3, par, cap.get("owner_ok"))
        t_bel = cp() - t
        plan = IG.ItemPlan(cap, Ec, Eb, geo, par, vs.times, "doc", None, vs.depth.shape[1:], vs.K[0], cap.get("owner_ok"))
        for i in range(len(vs)):
            plan.add(i)
        cen = geo["X"].mean(0)
        n, u, v = np.asarray(cap["n"]), np.asarray(cap["u"]), np.asarray(cap["v"])
        bb = plan.belief()
        t = cp()
        for _ in range(5):
            plan.gain(IG.lookat(cen, n, u, v, 30.0, 25.0, 0.3), vs.K[0], bb)
        t_gain = (cp() - t) / 5
        res["items"].append({"gid": gid, "n_voxels": n_vox, "evidence_per_frame_s": t_ev, "belief_assembly_s": t_bel, "gain_one_camera_s": t_gain, "map_192_cameras_s_est": 192 * t_gain})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1)[:1500])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "nbv", "cost"):
        p = sub.add_parser(name)
        p.add_argument("--root", required=True)
        p.add_argument("--tag", default="bay")
        p.add_argument("--params", required=True)
        p.add_argument("--noise", default="scan")
        p.add_argument("--corr", default="doc")
        p.add_argument("--out", required=True)
        if name in ("plan", "cost"):
            p.add_argument("--scene", required=True)
            p.add_argument("--set", default="pool")
        if name == "plan":
            p.add_argument("--ks", default="8,12,16,24")
            p.add_argument("--draws", type=int, default=20)
        if name in ("nbv", "cost"):
            p.add_argument("--rung", default="B")
        if name == "nbv":
            p.add_argument("--scenes", default=None)
            p.add_argument("--low-root", default=None)
            p.add_argument("--low-tag", default=None)
            p.add_argument("--low-set", default="lowring")
    a = ap.parse_args(argv)
    {"plan": plan_cmd, "nbv": nbv_cmd, "cost": cost_cmd}[a.cmd](a)


if __name__ == "__main__":
    main()
