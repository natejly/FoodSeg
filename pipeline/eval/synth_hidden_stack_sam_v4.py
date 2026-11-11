"""SAM-stacked (eval.sam3d_synth_stack_sam) on the fresh v4 scenes, condition G (GT camera poses), nothing re-tuned.

    python -m eval.synth_hidden_stack_sam_v4 run [--shard k n]          per scene -> $OUT/test/<scene>.json  (needs the SAM 3D views + outputs of the v4 G root)
    python -m eval.synth_hidden_stack_sam_v4 report OUT.md              tau / gates are re-derived from the v3 TRAIN rows exactly as sam3d_synth_stack_sam.report(), applied once to v4
The method is the v3 one unchanged: stacked cells S, p10 fill, A = base + SAM 3D thickness in S, B = max(A, p10), C = selection by sf (tau from train).
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

import eval.sam3d_synth_stack_sam as S

P = S.P; ROOT = P / "resume_synth"
S.GT_ROOT["test"] = P / "resume_diag/synth/G_v4"; S.SAM_ROOT["test"] = ROOT / "sam3d_v4"; S.SYNTH = P / "data/synth/nvpilot_v4_test"
V3_OUT = S.OUT; S.OUT = ROOT / "stack_sam_v4"


def boot(sc, a, b, gt, n=10000):
    A, B = np.abs(a / gt - 1) * 100, np.abs(b / gt - 1) * 100
    us = np.unique(sc); idx = {s: np.where(sc == s)[0] for s in us}; rng = np.random.default_rng(0); d = []
    for _ in range(n):
        i = np.concatenate([idx[s] for s in rng.choice(us, len(us))]); d.append(np.median(A[i]) - np.median(B[i]))
    return float(np.median(A) - np.median(B)), np.percentile(d, [2.5, 97.5])


def report(md):
    S.OUT = V3_OUT; tr = S.load("train"); S.OUT = ROOT / "stack_sam_v4"
    ev = S.load("test"); m0, a0, tau, d = S.choose_tau(tr)
    base_k = {"p10": lambda r: r["p10"], "A": lambda r: r["A"], "B": lambda r: r["B"], "C": lambda r: r["A"] if (r["sf"] > tau) == d else r["p10"]}
    gate = {k: S.pick_gate(tr, f) for k, f in base_k.items()}
    cols = [("baseline auto (G poses, B2 gate)", lambda r: r["base"])] + [(f"{k}", f) for k, f in base_k.items()] + \
           [(f"{k} gated sf>={gate[k][2]:.3f}", (lambda r, k=k: base_k[k](r) if r["sf"] >= gate[k][2] else r["base"])) for k in base_k]
    it = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(Path(__file__).resolve().parents[2] / "results/error_budget/synth/items.csv")) if r["ds"] == "v4"}
    rows = [dict(r, default=float(it[(r["scene"], r["id"])]["default"]), G_ship=float(it[(r["scene"], r["id"])]["G_ship"]), stacked=it[(r["scene"], r["id"])]["stacked"] == "True",
                 leaf=it[(r["scene"], r["id"])]["leaf"] == "True") for r in ev if (r["scene"], r["id"]) in it]
    L = [f"# SAM-stacked on v4 (G poses), n = {len(rows)} matched items of {len(ev)}; train n = {len(tr)} (v3); tau = {tau:.3f} dir {d}; gates " + ", ".join(f"{k} {gate[k][2]:.3f}" for k in gate), "",
         "Median APE % / signed % / within 5 %; delta vs the item's own baseline (G poses, base) and vs the shipped default (drifted poses), paired scene-cluster bootstrap (10000).", "",
         "| subset | n | variant | med APE | med signed | within 5 % | d vs base [CI] | d vs shipped default [CI] |", "|---|---|---|---|---|---|---|---|"]
    gt = np.array([r["gt_ml"] for r in rows]); sc = np.array([r["scene"] for r in rows]); dflt = np.array([r["default"] for r in rows])
    base = np.array([r["base"] for r in rows])
    for sn, f in (("all", lambda r: True), ("stacked", lambda r: r["stacked"]), ("isolated", lambda r: not r["stacked"]), ("all, leafy excluded", lambda r: not r["leaf"])):
        m = np.array([bool(f(r)) for r in rows])
        for nm, k in cols:
            e = np.array([k(r) for r in rows]); a = np.abs(e[m] / gt[m] - 1) * 100
            db, cb = boot(sc[m], e[m], base[m], gt[m]); dd, cd = boot(sc[m], e[m], dflt[m], gt[m])
            L.append(f"| {sn} | {m.sum()} | {nm} | {np.median(a):.1f} | {np.median((e[m] / gt[m] - 1) * 100):+.1f} | {100 * np.mean(a < 5):.0f} % | {db:+.1f} [{cb[0]:+.1f}, {cb[1]:+.1f}] | {dd:+.1f} [{cd[0]:+.1f}, {cd[1]:+.1f}] |")
    L += ["", f"default (shipped, drifted) median APE on the same items: {np.median(np.abs(dflt / gt - 1) * 100):.1f}; G_ship (GT poses, shipped shell) {np.median(np.abs(np.array([r['G_ship'] for r in rows]) / gt - 1) * 100):.1f}"]
    Path(md).write_text("\n".join(L) + "\n"); print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--shard", type=int, nargs=2, default=[0, 1]); r.add_argument("--scenes", nargs="*")
    p = sub.add_parser("report"); p.add_argument("md")
    a = ap.parse_args()
    if a.cmd == "report":
        return report(a.md)
    sys.path[:0] = [str(Path(S.__file__).resolve().parent / x) for x in ("sam3d_real", "sam3d_real/improve", "sam3d_test")]
    (S.OUT / "test").mkdir(parents=True, exist_ok=True)
    for n, sc in enumerate(a.scenes or S.scenes_of("test")):
        if n % a.shard[1] != a.shard[0] or (S.OUT / "test" / f"{sc}.json").exists():
            continue
        (S.OUT / "test" / f"{sc}.json").write_text(json.dumps(S.run_scene(sc, "test"), default=float))


if __name__ == "__main__":
    main()
