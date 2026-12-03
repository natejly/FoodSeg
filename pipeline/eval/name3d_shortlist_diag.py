"""Why is the true name missing from the frozen crop-naming shortlist?  (docs/NAME_3D.md, Amendment A1.)  CPU, reads the STORED crop-naming run only.

    python -m eval.name3d_shortlist_diag --data DATA --run DATA/out_hr/qwen8b/dev --out results/name3d --split dev

For every scored GT item of the split (SAM condition, stored Qwen3-VL-8B run, arm C-dim-a30 at 896 px): the shortlist the frozen builder produced from the model's own open
names (O-dim-sc / O-dim-j), the rank of the true name (exact, normalised) and of the first price-equivalent label on it, and a cause category:
    guess price-equivalent  the open guess already maps to a price-equivalent row; only the label spelling of the truth is missing (tomato slice -> tomato)
    guess wrong, equivalent on list   the guess is wrong but some price-equivalent label happens to be on the list
    guess wrong, none on list         the true food is not reachable from the neighbourhood of the wrong guess
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from eval import cropname_core as C


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--split", default="dev")
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    scenes = [s for s in sorted(sd) if C.is_dev(s) == (a.split == "dev")]
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in scenes}
    nm = json.loads((a.run / "names.json").read_text())["sam"]
    cd = json.loads((a.run / "cands.json").read_text())["sam"]
    vocab = json.loads((a.data / "vocab.json").read_text())["table"]
    vset = {C.norm_name(v) for v in vocab}
    res = []
    for s in scenes:
        for g, r in rows[s]["rows"].items():
            it = r["item"]
            if it is None:
                res.append({"scene": s, "true": r["name"], "item": None})
                continue
            k = str(it)
            lst = cd["C-dim-a30"].get(s, {}).get(k, [])
            ex = [i for i, x in enumerate(lst) if C.norm_name(x) == C.norm_name(r["name"])]
            pr = [i for i, x in enumerate(lst) if C.match_level(x, r["name"])["price"]]
            oj, osc = nm["O-dim-j"].get(s, {}).get(k), nm["O-dim-sc"].get(s, {}).get(k)
            res.append({"scene": s, "true": r["name"], "item": it, "open_joint": oj, "open_vote": osc, "b0": nm["C-dim-a30"].get(s, {}).get(k),
                        "exact_rank": ex[0] if ex else None, "price_rank": pr[0] if pr else None, "head": lst[:6],
                        "true_in_table": C.norm_name(r["name"]) in vset, "guess_price_equivalent": bool(oj and C.match_level(oj, r["name"])["price"])})
    n = len(res)
    rec = {f"{lvl}@{K}": sum(1 for r in res if r.get(f"{lvl}_rank") is not None and r[f"{lvl}_rank"] < K) / n for lvl in ("exact", "price") for K in (5, 10, 30)}
    miss = [r for r in res if r["item"] is not None and r["exact_rank"] is None]
    cat = Counter()
    for r in miss:
        cat["guess price-equivalent" if r["guess_price_equivalent"] else ("guess wrong, equivalent on list" if r["price_rank"] is not None else "guess wrong, none on list")] += 1
    by = defaultdict(list)
    for r in res:
        by[r["true"]].append(r)
    per_truth = {t: {"n": len(v), "exact_recall@30": sum(x.get("exact_rank") is not None for x in v) / len(v), "price_recall@30": sum(x.get("price_rank") is not None for x in v) / len(v),
                     "top_guesses": Counter(x.get("open_joint") for x in v if x.get("exact_rank") is None).most_common(3)} for t, v in sorted(by.items())}
    random.seed(0)
    seen, ex_rows = set(), []
    for r in sorted(miss, key=lambda r: (r["true"], r["scene"])):
        if r["true"] not in seen:
            seen.add(r["true"])
            ex_rows.append(r)
    out = {"n_items": n, "recall": rec, "n_exact_miss": len(miss), "n_exact_miss_truth_in_table": sum(r["true_in_table"] for r in miss), "causes": dict(cat), "per_truth": per_truth, "examples": ex_rows}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"shortlist_diag_{a.split}_sam.json").write_text(json.dumps(out, indent=1, default=str))
    L = [f"Frozen shortlist (Qwen3-VL-8B C-dim-a30, SAM instances, {a.split}, {n} GT items): recall of the true name on the list", ""]
    L += [f"- exact@5 {rec['exact@5']:.3f}, @10 {rec['exact@10']:.3f}, @30 {rec['exact@30']:.3f}; price-equivalent@5 {rec['price@5']:.3f}, @10 {rec['price@10']:.3f}, @30 {rec['price@30']:.3f}",
          f"- exact misses {len(miss)}; truth present in the table vocabulary for {out['n_exact_miss_truth_in_table']} of them; causes {dict(cat)}", "", "| true | n | open guesses (joint) when not on list | exact@30 | price@30 |", "|---|---|---|---|---|"]
    for t, d in per_truth.items():
        L.append(f"| {t} | {d['n']} | {d['top_guesses']} | {d['exact_recall@30']:.2f} | {d['price_recall@30']:.2f} |")
    L += ["", "| scene | true | open guess (joint / vote) | frozen choice | list head | price rank |", "|---|---|---|---|---|---|"]
    for r in ex_rows:
        L.append(f"| {r['scene']} | {r['true']} | {r['open_joint']} / {r['open_vote']} | {r['b0']} | {', '.join(r['head'][:5])} | {r['price_rank']} |")
    (a.out / f"shortlist_diag_{a.split}_sam.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
