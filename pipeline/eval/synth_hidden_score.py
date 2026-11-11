"""Score hidden-volume estimators against the shipped synth default, paired, scene-clustered (numpy only, runs locally on pulled rows).

    python -m eval.synth_hidden_score DS ROWS.json[,ROWS2.json] OUT.md [--cand name=col ...]
DS = v3 | v4 selects the items of results/error_budget/synth/items.csv (shipped default = column `default`, GT volume = `gt`, per-item flags).
ROWS.json = amodal.heldout rows (one dict per item with scene, id, auto_ml, added_ml, hybrid_ml, p10, orc, ...), joined on (scene, id).
Candidates (APE columns) built here: default, default+added (shipped default volume + the amodal model's gated hidden columns), B2 auto,
hybrid (B2 auto + added), p10, oracle stacked restore. Bootstrap = 10000 resamples of SCENES, difference in median APE (pp), seed 0.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.amodal_fill import SKIP_KINDS  # noqa: E402
from foodscan.density_table import infer_kind  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def items(ds):
    return {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(ROOT / "results/error_budget/synth/items.csv")) if r["ds"] == ds}


def boot(scene, a, b, gt, n=10000, seed=0):
    """paired scene-cluster bootstrap CI of median APE(a) - median APE(b) (pp)."""
    A, B = np.abs(a / gt - 1) * 100, np.abs(b / gt - 1) * 100
    us = np.unique(scene); idx = {s: np.where(scene == s)[0] for s in us}; rng = np.random.default_rng(seed); d = []
    for _ in range(n):
        i = np.concatenate([idx[s] for s in rng.choice(us, len(us))]); d.append(np.median(A[i]) - np.median(B[i]))
    return float(np.median(A) - np.median(B)), np.percentile(d, [2.5, 97.5])


def main():
    ds, rows_f, out = sys.argv[1:4]; I = items(ds); R = []
    for f in rows_f.split(","):
        R += json.load(open(f))
    keep = []
    for r in R:
        it = I.get((r["scene"], r["id"]))
        if it is None or not np.isfinite(r["auto_ml"]) or r["gt_ml"] <= 1:
            continue
        r = dict(r, default=float(it["default"]), gt=float(it["gt"]), soft=it["soft"] == "True", leaf=it["leaf"] == "True", top=it["topping"] == "True",
                 stacked=it["stacked"] == "True", bowl=it["container"] == "bowl", mode=it["source"]); r["default+added"] = r["default"] + r["added_ml"]
        ga = 0.0 if infer_kind(r["name"])[0] in SKIP_KINDS else r["added_ml"]; r["default+added (class gate)"] = r["default"] + ga       # run_meal --amodal-fill as shipped
        r["GN + added (class gate)"] = float(it["GNF_sh0"]) + ga; r["Don_sh0 + added (class gate)"] = float(it["Don_sh0"]) + ga; r["Don_sh0 (pose-correct, shell 0)"] = float(it["Don_sh0"])
        r["GT poses+clean depth (GN)"] = float(it["GNF_sh0"]); r["GN + added"] = r["GT poses+clean depth (GN)"] + r["added_ml"]; r["ALL oracles (GN + GT hidden)"] = float(it["SOGNF_stacked"])
        r["B2 auto"] = r["auto_ml"]; r["hybrid (B2 auto + added)"] = r["hybrid_ml"]
        for k, kk in (("p10 fill", "p10"), ("oracle stacked restore (GT)", "orc")):
            if kk in r:
                r[k] = r[kk]
        keep.append(r)
    R = keep; sc = np.array([r["scene"] for r in R]); gt = np.array([r["gt"] for r in R])
    cands = [k for k in ("default", "default+added", "default+added (class gate)", "Don_sh0 (pose-correct, shell 0)", "Don_sh0 + added (class gate)", "B2 auto", "hybrid (B2 auto + added)", "p10 fill", "oracle stacked restore (GT)", "GT poses+clean depth (GN)", "GN + added", "GN + added (class gate)", "ALL oracles (GN + GT hidden)") if k in R[0]]
    V = {k: np.array([r[k] for r in R]) for k in cands}
    subs = [("all", np.ones(len(R), bool)), ("all, leafy excluded", ~np.array([r["leaf"] for r in R])), ("stacked", np.array([r["stacked"] for r in R])),
            ("isolated", ~np.array([r["stacked"] for r in R])), ("soft", np.array([r["soft"] for r in R])), ("rigid (nv3d)", np.array([r["mode"] == "nv3d" for r in R])),
            ("leafy", np.array([r["leaf"] for r in R])), ("topping/sauce", np.array([r["top"] for r in R])), ("bowl", np.array([r["bowl"] for r in R])),
            ("plate", ~np.array([r["bowl"] for r in R]))]
    L = [f"# Hidden-volume scoring, synth {ds} (n matched = {len(R)}, scenes = {len(np.unique(sc))})", "",
         "Median APE % / median signed % / within 5 %. Delta = median APE(candidate) - median APE(shipped default), pp, paired scene-cluster bootstrap 95 % CI (10000). "
         "better/worse = items whose APE is lower/higher than the shipped default's (|diff| > 0.5 pp).", "",
         "| subset | n | candidate | med APE | med signed | within 5 % | delta vs default [95 % CI] | better / worse |", "|---|---|---|---|---|---|---|---|"]
    for sn, m in subs:
        if m.sum() < 3:
            continue
        for k in cands:
            e = V[k][m]; g = gt[m]; a = np.abs(e / g - 1) * 100; ad = np.abs(V["default"][m] / g - 1) * 100
            if k == "default":
                L.append(f"| {sn} | {m.sum()} | {k} | {np.median(a):.1f} | {np.median((e / g - 1) * 100):+.1f} | {100 * np.mean(a < 5):.0f} % | | |")
                continue
            d, ci = boot(sc[m], e, V["default"][m], g)
            L.append(f"| {sn} | {m.sum()} | {k} | {np.median(a):.1f} | {np.median((e / g - 1) * 100):+.1f} | {100 * np.mean(a < 5):.0f} % | {d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] | "
                     f"{int((a < ad - 0.5).sum())} / {int((a > ad + 0.5).sum())} |")
    L += ["", "## Added columns (class gate) vs the SAME base without them: delta median APE pp [95 % CI], scene-cluster paired", "",
          "| base | subset | n | base med APE | +added med APE | delta [CI] | better / worse |", "|---|---|---|---|---|---|---|"]
    for bn, bk, ak in (("shipped default", "default", "default+added (class gate)"), ("pose-correct + shell 0 (Don_sh0)", "Don_sh0 (pose-correct, shell 0)", "Don_sh0 + added (class gate)"),
                       ("GT poses + clean depth (GN)", "GT poses+clean depth (GN)", "GN + added (class gate)")):
        if bk not in V:
            continue
        for sn, m in (subs[0], subs[1], subs[2], subs[3], subs[4], subs[5], subs[8], subs[9]):
            a0 = np.abs(V[bk][m] / gt[m] - 1) * 100; a1 = np.abs(V[ak][m] / gt[m] - 1) * 100; d, ci = boot(sc[m], V[ak][m], V[bk][m], gt[m])
            L.append(f"| {bn} | {sn} | {m.sum()} | {np.median(a0):.1f} | {np.median(a1):.1f} | {d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] | {int((a1 < a0 - .5).sum())} / {int((a1 > a0 + .5).sum())} |")
    if "B2 auto" in V:
        d, ci = boot(sc, V["hybrid (B2 auto + added)"], V["B2 auto"], gt); L += ["", f"Training-code hybrid (ungated by class) vs B2 auto, all: {d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"]
    Path(out).write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
