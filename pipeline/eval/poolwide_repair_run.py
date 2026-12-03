"""poolwide step 3 runner: controls (synthetic holes on closed meshes) and the repair of the open objects.

    python -m eval.poolwide_repair_run controls --work W --census C.jsonl --out controls.jsonl [--n 48] [--workers 16]
    python -m eval.poolwide_repair_run rejects  --work W --census C.jsonl --sheet sheet.json --out rejects.jsonl [--workers 16]

Every (mesh, hole config, method) call runs in its own child process with a wall-clock limit, so a hung fTetWild cannot stall the job.
Only `info` dicts are written (one JSON line per call); repaired meshes are regenerated for the accepted ones by poolwide_repair_final.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np

from . import poolwide_repair as R
from .poolwide_inventory import excluded_group

HOLES = {
    "cap25": ("normal", 0.906), "cap45": ("normal", 0.707), "cap60": ("normal", 0.5),     # remove faces with n_up < -cos(angle)
    "slab05": ("slab", 0.05), "slab10": ("slab", 0.10), "slab20": ("slab", 0.20),
    "patches": ("patches", None), "cap45+patches": ("both", None),
}
TIMEOUT = {"weld_fill": 300, "fan_cap": 300, "meshfix": 600, "voxel_table": 600, "winding": 900, "ftetwild": 900}


def load_work(path) -> tuple[np.ndarray, np.ndarray]:
    z = np.load(path)
    return z["V"].astype(np.float64), z["F"].astype(np.int64)


def orient_outward(V, F):
    return (V, F[:, ::-1]) if R.divergence_volume(V, F) < 0 else (V, F)


def punch_normal(V, F, cos_thr: float, up=2):
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-30
    return R._keep(V, F, n[:, up] >= -cos_thr)


def make_hole(V, F, cfg: str, seed: int):
    kind, arg = HOLES[cfg]
    rng = np.random.default_rng(seed)
    if kind == "normal":
        return punch_normal(V, F, arg)
    if kind == "slab":
        return R.punch_bottom(V, F, arg)
    if kind == "patches":
        return R.punch_patches(V, F, 5, 0.08, rng)
    V2, F2 = punch_normal(V, F, 0.707)
    return R.punch_patches(V2, F2, 4, 0.08, rng)


def _child(q, method, V, F):
    try:
        _, _, info = R.METHODS[method](V, F)
        info.pop("edge_stats", None)
        q.put(("ok", info))
    except BaseException as e:  # noqa: BLE001
        q.put(("err", repr(e)[:300]))


def run_method(method: str, V, F) -> dict:
    ctx = mp.get_context("fork")
    q = ctx.Queue()
    p = ctx.Process(target=_child, args=(q, method, V, F))
    t0 = time.time()
    p.start()
    out = None
    try:
        out = q.get(timeout=TIMEOUT[method])
    except Exception:
        out = ("timeout", None)
    p.join(1)
    if p.is_alive():
        p.kill()
    kind, val = out
    if kind == "ok":
        return val
    return {"method": method, "closed": False, "volume_ml": None, "failure": kind, "error": val, "seconds": time.time() - t0}


def control_job(args) -> list[dict]:
    work, rec, seed, methods = args
    V, F = load_work(work)
    V, F = orient_outward(V, F)
    truth = R.abs_volume_ml(V, F)
    rows = []
    for cfg in HOLES:
        Vh, Fh = make_hole(V, F, cfg, seed)
        st = R.edge_stats(Fh)
        base = {"category": rec["category"], "inst": rec["inst"], "cfg": cfg, "true_ml": truth, "n_faces": int(len(F)),
                "removed_frac": 1 - len(Fh) / len(F), "n_boundary_edges": st["n_boundary"]}
        if len(Fh) < 100:
            continue
        for m in methods:
            info = run_method(m, Vh, Fh)
            vol = info.get("volume_ml")
            rows.append({**base, **{k: v for k, v in info.items() if k != "method"}, "method": m,
                         "rel_err": (vol / truth - 1) if vol else None})
    return rows


def pick_controls(census: list[dict], n: int, seed: int) -> list[dict]:
    ok = [r for r in census if r.get("closed_weld") and not excluded_group(r["category"]) and "(" not in r["category"]
          and r.get("volume_closed_ml") and 10 < r["volume_closed_ml"] < 700 and r.get("work_faces")]
    rng = np.random.default_rng(seed)
    by: dict = {}
    for r in ok:
        by.setdefault(r["category"], []).append(r)
    out = []
    cats = sorted(by)
    rng.shuffle(cats)
    while len(out) < n and any(by.values()):
        for c in cats:
            if by[c] and len(out) < n:
                out.append(by[c].pop(int(rng.integers(len(by[c])))))
    return out


def reject_job(args) -> dict:
    work, rec, methods = args
    V, F = load_work(work)
    row = {"category": rec["category"], "inst": rec["inst"], "n_faces": int(len(F)), "results": {}}
    for m in methods:
        info = run_method(m, V, F)
        row["results"][m] = info
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("controls", "rejects"):
        s = sub.add_parser(name)
        s.add_argument("--work", required=True)
        s.add_argument("--census", required=True)
        s.add_argument("--out", required=True)
        s.add_argument("--workers", type=int, default=8)
        s.add_argument("--methods", default=",".join(R.METHODS))
        if name == "controls":
            s.add_argument("--n", type=int, default=48)
            s.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    census = [json.loads(l) for l in open(a.census) if l.strip()]
    methods = a.methods.split(",")
    wdir = Path(a.work)
    done = set()
    if Path(a.out).exists():
        done = {(r["category"], r["inst"]) for r in map(json.loads, open(a.out)) if "cfg" not in r} if a.cmd == "rejects" else \
            {(r["category"], r["inst"]) for r in map(json.loads, open(a.out))}
    if a.cmd == "controls":
        pick = [r for r in pick_controls(census, a.n, a.seed) if (r["category"], r["inst"]) not in done]
        jobs = [(wdir / f"{r['category']}__{r['inst']}.npz", r, a.seed, methods) for r in pick]
        fn = control_job
    else:
        rej = [r for r in census if not r.get("closed_weld") and r.get("work_faces") and (r["category"], r["inst"]) not in done]
        jobs = [(wdir / f"{r['category']}__{r['inst']}.npz", r, methods) for r in rej]
        fn = reject_job
    print(f"{a.cmd}: {len(jobs)} jobs, methods {methods}", flush=True)
    from concurrent.futures import ProcessPoolExecutor, as_completed
    with ProcessPoolExecutor(a.workers, mp_context=mp.get_context("fork")) as pool, open(a.out, "a") as fo:
        futs = [pool.submit(fn, j) for j in jobs]
        for i, fut in enumerate(as_completed(futs)):
            res = fut.result()
            for r in (res if isinstance(res, list) else [res]):
                fo.write(json.dumps(r) + "\n")
            fo.flush()
            print(i, flush=True)


if __name__ == "__main__":
    main()
