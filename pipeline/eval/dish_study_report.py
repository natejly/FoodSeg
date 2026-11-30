"""Tables for the dish study (numpy only).

    python -m eval.dish_study_report ROOT --arms default,subtract,gtdish[,informed] [--ref default] [--keys FILE] [--label NAME]

ROOT/<arm>/<scene>.json from eval.dish_study. Strict per-item APE: every GT item with volume > 0 is scored; an item the arm did not keep (dropped /
no points above the dish) counts 100 % (merge=none, so kept item == GT instance, no blob cancellation; results/error_budget/HONEST_METRIC.md).
Only scenes present (no error) in EVERY listed arm are scored (paired). CIs: scene-clustered bootstrap, 10000 draws, seed 0.
Prints: per-arm median strict APE / signed / mean, bowls vs plates, dish-total APE; paired change vs --ref (median APE difference, pp); dish-support error by dish type.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

B = 10000


def load(root: Path, arm: str, keys=None) -> dict:
    out = {}
    for f in sorted((root / arm).glob("*.json")):
        j = json.loads(f.read_text())
        if "error" not in j and (keys is None or j["scene"] in keys):
            out[j["scene"]] = j
    return out


def rows(j: dict) -> list[dict]:
    est = {int(it["id"]): float(it["volume_ml"]) for it in j["items"] if it.get("volume_ml") is not None}
    kind = (j.get("container") or {}).get("kind")
    out = []
    for g in j["gt_items"]:
        if not g.get("volume_ml") or g["volume_ml"] <= 0:
            continue
        e = est.get(int(g["id"]), 0.0)
        out.append({"scene": j["scene"], "id": int(g["id"]), "gt": float(g["volume_ml"]), "est": e, "kind": kind, "source": g.get("source") or "",
                    "kept": int(g["id"]) in est})
    return out


def ape(r) -> np.ndarray:
    return np.array([100.0 if not x["kept"] else 100 * abs(x["est"] / x["gt"] - 1) for x in r])


def sgn(r) -> np.ndarray:
    return np.array([100 * (x["est"] / x["gt"] - 1) for x in r])


def ci_med(v, sc, rng_seed=0):
    u, inv = np.unique(sc, return_inverse=True)
    per = [v[inv == k] for k in range(len(u))]
    rng = np.random.default_rng(rng_seed)
    d = [np.median(np.concatenate([per[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(B)]
    return float(np.median(v)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def ci_diff(a, b, sc, seed=0):
    """paired scene-clustered CI of median(a) - median(b)."""
    u, inv = np.unique(sc, return_inverse=True)
    ia = [np.where(inv == k)[0] for k in range(len(u))]
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        i = np.concatenate([ia[k] for k in rng.integers(0, len(u), len(u))])
        d.append(np.median(a[i]) - np.median(b[i]))
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def fmt(t, d=1):
    return f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def report(root: Path, arms: list[str], ref: str, keys=None, label: str = "") -> str:
    R = {a: load(root, a, keys) for a in arms}
    common = sorted(set.intersection(*[set(R[a]) for a in arms]))
    out = [f"### {label or root.name}: {len(common)} scenes scored in all arms ({', '.join(f'{a} {len(R[a])}' for a in arms)} ran)\n"]
    if not common:
        return "\n".join(out)
    RW = {a: [x for s in common for x in rows(R[a][s])] for a in arms}
    for a in arms:
        assert [(x["scene"], x["id"]) for x in RW[a]] == [(x["scene"], x["id"]) for x in RW[arms[0]]]
    base = RW[arms[0]]
    sc = np.array([x["scene"] for x in base])
    kind = np.array([x["kind"] for x in base])
    leaf = np.array(["leaves" in x["source"] for x in base])
    subs = {"all": np.ones(len(base), bool), "bowls": kind == "bowl", "plates": kind != "bowl", "non-leaf": ~leaf}
    out.append("| arm | subset | n items | median strict APE [CI] | signed median | mean APE | change vs " + ref + " [CI] |\n|---|---|---|---|---|---|---|")
    A = {a: ape(RW[a]) for a in arms}
    S = {a: sgn(RW[a]) for a in arms}
    for a in arms:
        for name, m in subs.items():
            if m.sum() < 2 or len(np.unique(sc[m])) < 2:
                continue
            ch = "" if a == ref else fmt(ci_diff(A[a][m], A[ref][m], sc[m]))
            out.append(f"| {a} | {name} | {m.sum()} | {fmt(ci_med(A[a][m], sc[m]))} | {np.median(S[a][m]):+.1f} | {A[a][m].mean():.1f} | {ch} |")
    out.append("\nDish-total APE per scene (|sum of kept items / sum of GT items - 1|, median over scenes) [CI over scenes]:\n")
    out.append("| arm | all | bowls | plates | change vs " + ref + " (all) |\n|---|---|---|---|---|")
    T = {}
    for a in arms:
        t = []
        for s in common:
            r = rows(R[a][s])
            t.append(100 * abs(sum(x["est"] for x in r) / sum(x["gt"] for x in r) - 1))
        T[a] = np.array(t)
    ks = np.array([(R[arms[0]][s].get("container") or {}).get("kind") for s in common])
    ss = np.array(common)
    for a in arms:
        ch = "" if a == ref else fmt(ci_diff(T[a], T[ref], ss))
        out.append(f"| {a} | {fmt(ci_med(T[a], ss))} | {np.median(T[a][ks == 'bowl']):.1f} | {np.median(T[a][ks != 'bowl']):.1f} | {ch} |")
    out.append("\nDish-support error under the food (mm vs the GT dish envelope; mean over scenes of the per-scene mean |error|; signed = median of per-scene medians):\n")
    out.append("| arm | dish | scenes | mean abs err mm | signed med mm | mae r<0.4R | mae 0.4-0.7R | mae >0.7R |\n|---|---|---|---|---|---|---|---|")
    for a in arms:
        for dn, f in (("plates", lambda k: k != "bowl"), ("bowls", lambda k: k == "bowl")):
            E = [R[a][s]["dish_err"] for s in common if "dish_err" in R[a][s] and f((R[a][s].get("container") or {}).get("kind"))]
            if not E:
                continue
            def mm(k):
                v = [e[k] for e in E if e.get(k) is not None]
                return f"{np.mean(v):.1f}" if v else "-"
            out.append(f"| {a} | {dn} | {len(E)} | {mm('mae_mm')} | {np.median([e['med_mm'] for e in E]):+.1f} | {mm('mae_r0-0.4')} | {mm('mae_r0.4-0.7')} | {mm('mae_r0.7-1.5')} |")
    return "\n".join(out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--ref", default="default")
    ap.add_argument("--keys", type=Path, default=None)
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)
    keys = {k.strip() for k in a.keys.read_text().split() if k.strip()} if a.keys else None
    print(report(a.root, a.arms.split(","), a.ref, keys, a.label))


if __name__ == "__main__":
    main()
