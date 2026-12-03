"""Scores name3d arms (docs/NAME_3D.md): exact / row / price on the scored GT items, paired against B0 of the same model and condition, McNemar, scene-clustered bootstrap,
Holm over the arm families.  CPU (local or cluster); uses eval.cropname_core unchanged.

    python -m eval.name3d_score --data DATA --split dev|test --out OUT --names q8=PATH/names.json [q4=PATH ...] [--retrieval name=PATH ...] [--boot 2000]

names.json = {src: {arm label: {scene: {key: name}}}} (name3d_run); retrieval json = {src: {scene: {key: {set: {"V1": [...], "V2": [...]}}}}} (name3d_embed, name3d_uni3d).
Outputs OUT/score_<split>.json (all numbers, per-item records) and OUT/score_<split>.md.
"""
from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path

import numpy as np

from eval import cropname_core as C
from eval import cropname_score as CS
from eval import name3d_arms as N

FIELDS = ("exact", "row", "price")


class Boot:
    """Scene-clustered paired bootstrap with a fixed set of resamples (seed 0; the draws of cropname_core.paired_acc_delta), vectorised over arms."""

    def __init__(self, scenes_of_items: list[str], B: int = 2000, seed: int = 0):
        u = sorted(set(scenes_of_items))
        pos = {s: i for i, s in enumerate(u)}
        self.sidx = np.array([pos[s] for s in scenes_of_items])
        rng = np.random.default_rng(seed)
        draws = np.stack([rng.integers(0, len(u), len(u)) for _ in range(B)])
        cnt = np.stack([np.bincount(d, minlength=len(u)) for d in draws])            # B x n_scenes
        self.W = cnt[:, self.sidx].astype(float)                                       # B x n_items
        self.den = self.W.sum(1)

    def ci(self, x: np.ndarray) -> tuple[float, float, float]:
        est = (self.W @ x) / self.den
        return float(x.mean()), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def mcnemar(a: np.ndarray, b: np.ndarray) -> dict:
    """a = arm outcomes, b = baseline outcomes (0/1).  b_ = baseline wrong & arm right; c_ = baseline right & arm wrong; exact two-sided binomial p."""
    b_ = int(((a == 1) & (b == 0)).sum())
    c_ = int(((a == 0) & (b == 1)).sum())
    n = b_ + c_
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(0, min(b_, c_) + 1)) / 2 ** n)
    return {"b": b_, "c": c_, "p": p}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, run = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def retrieval_records(lists: dict, rows: dict, src: str, scenes: list[str], K: int) -> list[dict]:
    """One record per scored GT item; a hit at K = any of the top-K labels matches the truth at that level (exact / row / price)."""
    recs = []
    for s in scenes:
        for g, r in rows[s]["rows"].items():
            key = str(g) if src == "gt" else (str(r["item"]) if r["item"] is not None else None)
            labs = (lists.get(s, {}).get(key) or [])[:K] if key is not None else []
            lv = [C.match_level(x, r["name"]) for x in labs]
            rec = {f: any(l[f] for l in lv) for f in FIELDS}
            recs.append({"scene": s, "gid": g, "true": r["name"], "pred": labs[0] if labs else None, **rec, "in_set": False})
    return recs


def load_ctx(data: Path, split: str):
    C.setup_pricing(data / "kcal_merged.json")
    sd = C.read_list(data)
    scenes = [s for s in sorted(sd) if split == "all" or (C.is_dev(s) == (split == "dev"))]
    rows = {s: C.scene_rows(data, s, sd[s]) for s in scenes}
    return sd, scenes, rows


def load_ctx_truth(path: Path):
    """Scoring context from a truth file {src: {scene: {key: true name}}} (nightgen val: src gt; the real scans: src sam) instead of the stored crop-naming runs."""
    tj = json.loads(Path(path).read_text())
    src = next(iter(tj))
    T = tj[src]
    scenes = sorted(T)
    rows = {s: {"rows": {int(g): {"item": int(g), "name": n} for g, n in T[s].items()}, "items": [int(g) for g in T[s]], "run": {"items": []}} for s in scenes}
    return None, scenes, rows, src


def arm_records(arm_names: dict, rows: dict, src: str, scenes: list[str]) -> list[dict]:
    return CS.acc_records(arm_names, rows, src, scenes)


def vec(recs: list[dict], f: str) -> np.ndarray:
    return np.array([float(r[f]) for r in recs])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=None)
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all", "real", "ng"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--names", nargs="*", default=[], help="tag=path/names.json (one per model)")
    ap.add_argument("--retrieval", nargs="*", default=[], help="name=path/retrieval_*.json")
    ap.add_argument("--cands", nargs="*", default=[], help="tag=path/cands.json of a run: recall@5/10/30 of every shortlist (L30 lists of the recipes, C2 / F3 lists)")
    ap.add_argument("--only", default=None, help="comma list of substrings: score only arms whose label contains one")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--ref", default=None, help="model tag of the cross-model reference (default: first --names)")
    ap.add_argument("--truth", type=Path, default=None, help="truth.json {src: {scene: {key: name}}}: score against it (nightgen val, real scans) instead of --data")
    a = ap.parse_args(argv)
    if a.truth:
        sd, scenes, rows, tsrc = load_ctx_truth(a.truth)
        srcs = (tsrc,)
    else:
        sd, scenes, rows = load_ctx(a.data, a.split)
        srcs = ("gt", "sam")
    reg: dict = {}                                    # reg[src][model][arm] = records
    for tagpath in a.names:
        tag, path = tagpath.split("=", 1)
        data = json.loads(Path(path).read_text())
        for src, arms in data.items():
            for arm, d in arms.items():
                if arm.endswith(".L30") or (a.only and not any(o in arm for o in a.only.split(","))):
                    continue
                reg.setdefault(src, {}).setdefault(tag, {})[arm] = arm_records(d, rows, src, scenes)
    for spec in a.retrieval:
        name, path = spec.split("=", 1)
        data = json.loads(Path(path).read_text())
        for src in srcs:
            if src not in data:
                continue
            sets = sorted({st for s in data[src].values() for k in s.values() for st in k})
            for st in sets:
                for vname in ("V1", "V2"):
                    lists = {s: {k: v.get(st, {}).get(vname) for k, v in d.items()} for s, d in data[src].items()}
                    for K in ((1, 5, 10, 30) if vname == "V1" else (1, 5, 10)):
                        lab = f"R.{name}.{st}.{vname}.top{K}" if K == 1 else f"R.{name}.{st}.{vname}.hit{K}"
                        reg.setdefault(src, {}).setdefault("retrieval", {})[lab] = retrieval_records(lists, rows, src, scenes, K)
    for spec in a.cands:                              # shortlist recall of the lists a run built (recipes: <vs>.<T>.L30; C2 / F3 lists)
        tag, path = spec.split("=", 1)
        data = json.loads(Path(path).read_text())
        for src in srcs:
            for arm, lists in data.get(src, {}).items():
                lab = arm.replace(".L30", "")
                for K in (5, 10, 30):
                    reg.setdefault(src, {}).setdefault("lists:" + tag, {})[f"L.{lab}.hit{K}"] = retrieval_records(lists, rows, src, scenes, K)
    out = {"split": a.split, "n_scenes": len(scenes), "arms": {}, "records": {}}
    boots: dict[str, Boot] = {}
    models = sorted({m for s in reg.values() for m in s})
    ref = a.ref or (a.names[0].split("=", 1)[0] if a.names else None)
    for src in srcs:
        if src not in reg:
            continue
        items = None
        for model, arms in reg[src].items():
            b0 = arms.get(N.ARM_B0)
            base_rec = b0
            keys = [(r["scene"], r["gid"]) for r in next(iter(arms.values()))]
            if items is None:
                items = keys
                boots[src] = Boot([k[0] for k in keys], a.boot)
            bt = boots[src]
            for arm, recs in arms.items():
                assert [(r["scene"], r["gid"]) for r in recs] == items, (src, model, arm)
                res = {f: bt.ci(vec(recs, f)) for f in FIELDS}
                if base_rec is not None and arm != N.ARM_B0:
                    for f in FIELDS:
                        x, y = vec(recs, f), vec(base_rec, f)
                        res["d_" + f] = bt.ci(x - y)
                        res["mc_" + f] = mcnemar(x, y)
                if ref and model != ref and ref in reg[src] and N.ARM_B0 in reg[src][ref]:
                    rb = reg[src][ref][N.ARM_B0]
                    for f in FIELDS:
                        x, y = vec(recs, f), vec(rb, f)
                        res["dref_" + f] = bt.ci(x - y)
                        res["mcref_" + f] = mcnemar(x, y)
                out["arms"].setdefault(src, {}).setdefault(model, {})[arm] = res
                out["records"].setdefault(src, {}).setdefault(model, {})[arm] = [[r["scene"], r["gid"], r["true"], r["pred"], int(r["exact"]), int(r["row"]), int(r["price"])] for r in recs]
    # ---- families + Holm (GT condition, reference model)
    fam = {"A": N.FAMILY_A, "B": N.FAMILY_B, "C": N.FAMILY_C, "D": N.FAMILY_D, "G": N.FAMILY_G}      # F3 arms are diagnostic and not tested
    if ref and "gt" in out["arms"] and ref in out["arms"]["gt"]:
        A_ = out["arms"]["gt"][ref]
        fp = {}
        for name, arms in fam.items():
            ps = [A_[x]["mc_price"]["p"] for x in arms if x in A_ and "mc_price" in A_[x]]
            if ps:
                fp[name] = min(1.0, min(ps) * len(ps))
        # AB family: the best A arm by GT-DEV price (ties exact, then fewer calls by list order), with the size text
        cand = [x for x in N.FAMILY_A if x in A_]
        if cand:
            best = max(cand, key=lambda x: (A_[x]["price"][0], A_[x]["exact"][0], -N.FAMILY_A.index(x)))
            ab = best.replace(".T0.", ".T1.")
            if ab in A_ and "mc_price" in A_[ab]:
                fp["AB"] = min(1.0, A_[ab]["mc_price"]["p"])
                out["best_A"] = best
                out["AB_arm"] = ab
        out["family_p"] = fp
        out["family_holm"] = holm(fp)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"score_{a.split}.json").write_text(json.dumps(out, default=float))
    (a.out / f"score_{a.split}.md").write_text(to_md(out))
    print(to_md(out)[:6000])


def f1(t, pct=True, nd=1):
    k = 100 if pct else 1
    return f"{t[0] * k:.{nd}f} [{t[1] * k:.{nd}f}, {t[2] * k:.{nd}f}]"


def to_md(out: dict) -> str:
    L = [f"split {out['split']}: {out['n_scenes']} scenes. accuracy % [95 % scene-clustered CI]; d = paired difference vs B0 (c4.T0.Cj) of the same model, in points; b/c = McNemar discordant counts (price)", ""]
    for src, models in out["arms"].items():
        for model, arms in models.items():
            L += [f"### {src} / {model}", "", "| arm | exact | row | price | d price | b/c | McNemar p | d exact |", "|---|---|---|---|---|---|---|---|"]
            for arm, r in sorted(arms.items(), key=lambda kv: -kv[1]["price"][0]):
                dp = f1(r["d_price"]) if "d_price" in r else "-"
                mc = r.get("mc_price")
                L.append(f"| {arm} | {f1(r['exact'])} | {f1(r['row'])} | {f1(r['price'])} | {dp} | {mc['b']}/{mc['c']} | {mc['p']:.3f} | {f1(r['d_exact']) if 'd_exact' in r else '-'} |" if mc
                         else f"| {arm} | {f1(r['exact'])} | {f1(r['row'])} | {f1(r['price'])} | - | - | - | - |")
            L.append("")
    if "family_holm" in out:
        L += ["### families (GT, reference model)", "", "| family | p (min, Bonferroni in family) | Holm-adjusted |", "|---|---|---|"]
        for k, v in out["family_p"].items():
            L.append(f"| {k} | {v:.4f} | {out['family_holm'].get(k, float('nan')):.4f} |")
        L.append(f"\nbest A arm (GT-DEV price): {out.get('best_A')}; AB arm: {out.get('AB_arm')}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
