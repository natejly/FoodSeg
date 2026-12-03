"""samprompt2: name-to-instance accuracy and per-name volume of one arm, with the pipeline's own names AND the frozen Part A A1 heatmap assignment (CPU).

    python -m eval.sp2_names eval --field FIELD --runs RUNS --list LIST --gtinfo G --manifest M --frozen frozen.json --out OUT.json [--truth truth.json]
    python -m eval.sp2_names compare --a A.json --b B.json [--boot 5000]          paired scene-clustered bootstrap, B - A

FIELD = eval.heat_field output of the arm's dump (<scene>.heat.npz), RUNS = eval.volseg_run output dir of the arm (<scene>.json + .lift.npz).  Arms evaluated per scene:
own (the lift's item names), A1 (frozen config of results/heat/names/frozen.json, count-constrained heatmap assignment), hung (geometric Hungarian renaming of the count stage),
oracle (CEILING, uses GT).  Volume = raw pipeline volume (learned correction off).  Units as in eval.heat_name.units.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import heat_name as N

WHATS = ("acc", "name", "item_named", "scan", "kname", "kitem", "kscan")


def evaluate_scene(sd, cfg: dict) -> dict:
    st = N.instance_stats(sd, cfg)
    S, st = N.evidence_matrix(sd, cfg, st)
    a1, _ = N.solve(sd, S, st, cfg)
    asg = {"own": N.own_names_assignment(sd), "A1": a1, "hung": N.hungarian_count_assignment(sd), "oracle": N.oracle_identity_assignment(sd)}
    return {k: N.evaluate(sd, v, kcal=sd.truth is not None) for k, v in asg.items()}


def cmd_eval(a) -> None:
    man = json.loads(a.manifest.read_text())["scenes"]
    gi = json.loads(a.gtinfo.read_text())
    truth = json.loads(a.truth.read_text()) if a.truth else {}
    cfg = json.loads(a.frozen.read_text())["A1"]
    out = {"units": {k: {w: {} for w in WHATS} for k in ("own", "A1", "hung", "oracle")}, "n_items": {}, "missing": [], "n_inst": {}}
    for ln in a.list.read_text().splitlines():
        if not ln.strip():
            continue
        sset, d = ln.split("\t")[:2]
        sc = Path(d.strip()).name
        try:
            sd = N.load_scene(a.field, a.runs, sc, sset, gi, man, truth.get(sc))
        except FileNotFoundError:
            sd = None
        if sd is None or not sd.items:
            out["missing"].append(sc)
            continue
        ev = evaluate_scene(sd, cfg)
        out["n_inst"][sc] = len(sd.items)
        for k, e in ev.items():
            for w in WHATS:
                out["units"][k][w][sc] = N.units({sc: e}, w)[sc].tolist()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out))
    for k in ("own", "A1", "hung", "oracle"):
        acc = np.concatenate([np.array(v) for v in out["units"][k]["acc"].values()]) if out["units"][k]["acc"] else np.zeros(1)
        nm = np.concatenate([np.array(v) for v in out["units"][k]["name"].values()]) if out["units"][k]["name"] else np.zeros(1)
        print(f"{k}: n_scenes {len(out['units'][k]['acc'])} acc {acc.mean():.1f}% (n={len(acc)}) per-name APE median {np.median(nm):.1f}% (n={len(nm)})")
    print("missing", out["missing"])


def stat(U: dict, scenes, B: int, fn, seed: int = 0):
    arr = [np.array(U[s]) for s in scenes if s in U]
    allv = np.concatenate(arr) if arr else np.zeros(0)
    if not len(allv):
        return float("nan"), float("nan"), float("nan"), 0
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        x = np.concatenate([arr[i] for i in rng.integers(0, len(arr), len(arr))])
        if len(x):
            d.append(fn(x))
    return float(fn(allv)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), len(allv)


def pstat(A: dict, Bd: dict, scenes, B: int, fn, seed: int = 0):
    sc = [s for s in scenes if s in A and s in Bd and len(A[s]) == len(Bd[s])]
    a_, b_ = [np.array(A[s]) for s in sc], [np.array(Bd[s]) for s in sc]
    if not sc:
        return float("nan"), float("nan"), float("nan"), 0
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        xa, xb = np.concatenate([a_[i] for i in ix]), np.concatenate([b_[i] for i in ix])
        if len(xa):
            d.append(fn(xb) - fn(xa))
    return float(fn(np.concatenate(b_)) - fn(np.concatenate(a_))), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), sum(len(x) for x in a_)


def cmd_compare(a) -> None:
    A, Bj = json.loads(a.a.read_text()), json.loads(a.b.read_text())
    for k in ("own", "A1"):
        sc = sorted(set(A["units"][k]["acc"]) & set(Bj["units"][k]["acc"]))
        for w, fn in (("acc", np.mean), ("name", np.median), ("item_named", np.median), ("scan", np.median)):
            e = pstat(A["units"][k][w], Bj["units"][k][w], sc, a.boot, fn)
            print(f"{k} {w}: B-A {e[0]:+.2f} [{e[1]:+.2f}, {e[2]:+.2f}] n={e[3]} scenes={len(sc)}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eval")
    for n in ("field", "runs", "list", "gtinfo", "manifest", "frozen", "out"):
        e.add_argument("--" + n, type=Path, required=True)
    e.add_argument("--truth", type=Path, default=None)
    c = sub.add_parser("compare")
    c.add_argument("--a", type=Path, required=True)
    c.add_argument("--b", type=Path, required=True)
    c.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    (cmd_eval if a.cmd == "eval" else cmd_compare)(a)


if __name__ == "__main__":
    main()
