"""Scoring for results/user_hints/NAMING_IMPROVE_PREREG.md (CPU). Reads <D>/names/<variant>/<key>.json + <D>/judged.json pulled from the cluster.

    cd pipeline && python -m eval.user_hints.naming_improve_score tune          # TUNE table + selection  -> naming_improve/tune_scores.json
    python -m eval.user_hints.naming_improve_score test PICK                    # PICK vs base on TEST, scored once -> test_scores.json
    python -m eval.user_hints.naming_improve_score mf3d PICK                    # MF3D dev-half top-name token accuracy, base vs PICK
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from eval.mf3d_e2e_report import toks
from eval.user_hints.plated_validate import prefix_match

D = Path(__file__).resolve().parents[3] / "results" / "user_hints" / "naming_improve"
PREC_DROP, NB = 0.03, 2000


def load(half, v):
    J = json.loads((D / half / "judged.json").read_text())
    ver = lambda a, b: J.get(f"{a}\t{b}", "no")   # noqa: E731
    sc = {"yes": lambda a, b: ver(a, b) == "yes", "lenient": lambda a, b: ver(a, b) in ("yes", "partial"),
          "token": lambda a, b: bool(toks(a) & toks(b)), "prefix": lambda a, b: bool(toks(a) & toks(b)) or prefix_match(a, b)}
    keys = (D / f"{half}_keys.txt").read_text().split()
    U = []
    for k in keys:
        f = D / half / "names" / v / f"{k}.json"
        d = json.loads(f.read_text()) if f.exists() else {"gt": [], "names": [], "alts": {}, "missing": True}
        if d.get("missing"):      # a scene with no output counts as zero names, GT from the base file
            d["gt"] = json.loads((D / half / "names" / "base" / f"{k}.json").read_text())["gt"]
        u = {"key": k, "n_names": len(d["names"]), "n_gt": len(d["gt"]), "missing": bool(d.get("missing"))}
        for s, m in sc.items():
            u[f"rec_{s}"] = sum(any(m(n, g) for n in d["names"]) for g in d["gt"])
            u[f"cor_{s}"] = sum(any(m(n, g) for g in d["gt"]) for n in d["names"])
        u["top_yes"] = float(bool(d["names"]) and any(sc["yes"](d["names"][0], g) for g in d["gt"]))
        u["top_token"] = float(bool(d["names"]) and any(sc["token"](d["names"][0], g) for g in d["gt"]))
        alts = d.get("alts", {})
        u["top3_rec_yes"] = sum(any(sc["yes"](n, g) for n in d["names"] + [a for x in d["names"] for a in alts.get(x, [])]) for g in d["gt"])
        u["cnt_err"] = len(d["names"]) - len(d["gt"])
        U.append(u)
    return U


def tot(U, f):
    return sum(u[f] for u in U)


def summ(U):
    ng, nn = tot(U, "n_gt"), max(tot(U, "n_names"), 1)
    o = {"n": len(U), "missing": sum(u["missing"] for u in U)}
    for s in ("yes", "lenient", "token", "prefix"):
        o[f"recall_{s}"], o[f"precision_{s}"] = tot(U, f"rec_{s}") / ng, tot(U, f"cor_{s}") / nn
    o["recall_yes_macro"] = float(np.mean([u["rec_yes"] / u["n_gt"] for u in U]))
    o["top_yes"], o["top_token"] = float(np.mean([u["top_yes"] for u in U])), float(np.mean([u["top_token"] for u in U]))
    o["top3_recall_yes"] = tot(U, "top3_rec_yes") / ng
    o["count_err_mean"] = float(np.mean([u["cnt_err"] for u in U])); o["count_err_abs"] = float(np.mean([abs(u["cnt_err"]) for u in U]))
    o["count_exact"] = float(np.mean([u["cnt_err"] == 0 for u in U]))
    return o


def paired(A, B, f_num, f_den, n=NB, seed=0):
    """scene-bootstrap of micro(A) - micro(B) for ratio sum(f_num)/sum(f_den), same resampled scenes in both arms."""
    rng = np.random.default_rng(seed)
    a = np.array([[u[f_num], max(u[f_den], 0)] for u in A], float); b = np.array([[u[f_num], max(u[f_den], 0)] for u in B], float)
    r = lambda m, i: m[i, 0].sum() / max(m[i, 1].sum(), 1)   # noqa: E731
    d = [r(a, i) - r(b, i) for i in (rng.integers(0, len(A), len(A)) for _ in range(n))]
    full = np.arange(len(A))
    return {"diff": float(r(a, full) - r(b, full)), "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}


def diffs(A, B):
    """PICK minus base. precision uses n_names as denominator."""
    return {"recall_yes": paired(A, B, "rec_yes", "n_gt"), "precision_yes": paired(A, B, "cor_yes", "n_names"),
            "recall_lenient": paired(A, B, "rec_lenient", "n_gt"), "recall_token": paired(A, B, "rec_token", "n_gt"),
            "recall_prefix": paired(A, B, "rec_prefix", "n_gt")}


def main():
    c = sys.argv[1]
    if c == "tune":
        vs = sorted(p.name for p in (D / "tune" / "names").iterdir())
        S = {v: summ(load("tune", v)) for v in vs}
        b = S["base"]
        ok = {v: s["recall_yes"] for v, s in S.items() if v != "base" and s["precision_yes"] >= b["precision_yes"] - PREC_DROP}
        pick = max(ok, key=ok.get) if ok and max(ok.values()) > b["recall_yes"] else None
        out = {"summaries": S, "eligible_primary": ok, "pick": pick,
               "paired_vs_base_FYI_not_used_for_selection": {v: diffs(load("tune", v), load("tune", "base")) for v in vs if v != "base"}}
        (D / "tune_scores.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
    elif c == "test":
        v = sys.argv[2]; A, B = load("test", v), load("test", "base")
        d = diffs(A, B)
        rule = d["recall_yes"]["ci"][0] > 0 and d["precision_yes"]["diff"] >= -PREC_DROP
        out = {"pick": v, "base": summ(B), "variant": summ(A), "paired": d, "adopt": bool(rule)}
        (D / "test_scores.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
    elif c == "mf3d":
        from eval.mf3d_density_v2 import cat_of
        keys = (D / "mf3d_dev_keys.txt").read_text().splitlines()
        acc = {}
        for v in ("base", sys.argv[2]):
            h = []
            for k in keys:
                f = D / "mf3d" / "mf3d" / v / f"{k}.json"
                n = json.loads(f.read_text())["names"] if f.exists() else []
                h.append(float(bool(n) and bool(toks(n[0]) & (toks(cat_of(k)) | toks(k.split("__")[1])))))
            acc[v] = h
        a, b = np.array(acc[sys.argv[2]]), np.array(acc["base"]); rng = np.random.default_rng(0)
        d = [a[i].mean() - b[i].mean() for i in (rng.integers(0, len(a), len(a)) for _ in range(NB))]
        out = {"n": len(keys), "base_top": float(b.mean()), "pick_top": float(a.mean()), "diff": float(a.mean() - b.mean()),
               "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))], "regress_gt_0.05": bool(a.mean() - b.mean() < -0.05)}
        (D / "mf3d_scores.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
