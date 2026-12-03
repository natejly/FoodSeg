"""CPU-only analyses of the crop-naming study (docs/CROP_NAMING.md): N0 scored leniently, vocabulary coverage, shortlist recall, crop-selection statistics.

    python -m eval.cropname_cpu --data DATA --bundle BUNDLE --out OUT [--names tag=PATH ...]

n0        N0 (stored scan-level names) exact / row / price accuracy and set recall per split with scene-clustered CIs; the confusions that are vocabulary near-misses
          (not exact but row or price equivalent) vs recognition failures (not even price equivalent)
vocab     for every true name: is it in the table vocabulary (exact), how many table labels are row / price equivalent to it
recall    recall@k (k 10, 30) of the true name in the shortlist built (retrieval = lexical token overlap here; bge on the cluster) from query names: N0's names, the true name
          itself (vocabulary ceiling) and, with --names, the open-vocabulary arms' answers; exact and price-equivalent recall
crops     views per instance, visible area, border share, azimuth spread (sam masks vs gt masks)
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from eval import cropname_arms as A
from eval import cropname_core as C


def n0_block(rows, scenes, B):
    n0 = {s: {int(i["id"]): i["name"] for i in rows[s]["run"]["items"]} for s in scenes}
    recs = C.name_records(n0, rows, scenes)
    out = {"n_items": len(recs)}
    for f in ("exact", "row", "price", "in_set"):
        out[f] = C.acc_ci(recs, f, B)
    near = Counter()
    for r in recs:
        if not r["exact"]:
            near["vocab_near_miss_row" if r["row"] else ("vocab_near_miss_price" if r["price"] else "recognition_failure")] += 1
    out["not_exact_breakdown"] = dict(near)
    out["top_confusions"] = Counter((r["true"], r["pred"]) for r in recs if not r["price"]).most_common(12)
    return out, recs


def vocab_block(vocab, truth_names):
    nv = {C.norm_name(x) for x in vocab}
    out = {}
    for n in truth_names:
        out[n] = {"exact_in_vocab": C.norm_name(n) in nv,
                  "n_row_equiv": sum(C.match_level(x, n)["row"] and C.norm_name(x) != C.norm_name(n) for x in vocab),
                  "n_price_equiv": sum(C.match_level(x, n)["price"] for x in vocab)}
    return out


def recall_block(queries: dict, rows, scenes, vocab, ks=(10, 30), emb=None, vemb=None):
    """queries: {scene: {item id: [(name, weight), ...]}} -> recall@k over scored GT rows (the instance representing the GT item)."""
    out = {}
    cache = {}
    for k in ks:
        ex = pr = n = 0
        for s in scenes:
            for g, r in rows[s]["rows"].items():
                q = queries.get(s, {}).get(r["item"]) if r["item"] is not None else None
                n += 1
                if not q:
                    continue
                key = (tuple(q), k)
                if key not in cache:
                    cache[key] = A.shortlist(list(q), vocab, k, emb, vemb)
                sl = cache[key]
                ex += any(C.norm_name(c) == C.norm_name(r["name"]) for c in sl)
                pr += any(C.match_level(c, r["name"])["price"] for c in sl)
        out[k] = {"exact": ex / n, "price": pr / n, "n": n}
    return out


def cands_recall(cands: dict, rows, scenes) -> dict:
    """Recall of the true name in the candidate lists the runs actually used (cands.json[mask_src][arm]), per arm: exact and price-equivalent, over scored GT rows."""
    out = {}
    for arm, per in cands.items():
        ex = pr = n = 0
        sizes = []
        for s in scenes:
            for g, r in rows[s]["rows"].items():
                n += 1
                cl = per.get(s, {}).get(str(r["item"])) if r["item"] is not None else None
                if not cl:
                    continue
                sizes.append(len(cl))
                ex += any(C.norm_name(c) == C.norm_name(r["name"]) for c in cl)
                pr += any(C.match_level(c, r["name"])["price"] for c in cl)
        out[arm] = {"recall_exact": ex / n, "recall_price": pr / n, "n": n, "mean_list_size": float(np.mean(sizes)) if sizes else 0.0}
    return out


def crops_block(bundle: Path, scenes, src):
    area, nv, border, spread = [], [], [], []
    for s in scenes:
        p = bundle / "crops" / src / s / "meta.json"
        if not p.exists():
            continue
        m = json.loads(p.read_text())
        for k, inst in m["instances"].items():
            nv.append(len(inst["views"]))
            for v in inst["views"]:
                area.append(v["area"])
                border.append(v["border"])
            if len(inst["views"]) > 1:
                az = np.array([v["az"] for v in inst["views"]])
                spread.append(float(np.ptp(az)) if np.ptp(az) <= 180 else 360 - float(np.ptp(az)))
    return {"instances": len(nv), "views_per_instance_mean": float(np.mean(nv)), "instances_lt4_views": int(sum(x < 4 for x in nv)),
            "median_area_px": float(np.median(area)), "p10_area_px": float(np.percentile(area, 10)), "border_share": float(np.mean(border)),
            "median_azimuth_range_deg": float(np.median(spread)) if spread else None}


def recall_main(argv=None) -> None:
    """python -m eval.cropname_cpu recall --data DATA --split dev|test --cands tag=PATH ... --out FILE"""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--cands", nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    sc = [s for s in sorted(sd) if C.is_dev(s) == (a.split == "dev")]
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in sc}
    res = {}
    for sp in a.cands:
        tag, path = sp.split("=", 1)
        res[tag] = cands_recall(json.loads(Path(path).read_text())["sam"], rows, sc)
    a.out.write_text(json.dumps(res, indent=1))
    for tag, r in res.items():
        for arm, v in r.items():
            print(tag, arm, {k: round(x, 3) for k, x in v.items()})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    C.setup_pricing(a.data / "kcal_merged.json")
    sd = C.read_list(a.data)
    allsc = sorted(sd)
    rows = {s: C.scene_rows(a.data, s, sd[s]) for s in allsc}
    vocab = json.loads((a.data / "vocab.json").read_text())["table"]
    res = {"n0": {}, "recall": {}, "crops": {}}
    for sp in ("dev", "test", "all"):
        sc = [s for s in allsc if sp == "all" or C.is_dev(s) == (sp == "dev")]
        res["n0"][sp], _ = n0_block(rows, sc, a.boot)
        n0q = {s: {int(i["id"]): [(i["name"], 1.0)] for i in rows[s]["run"]["items"]} for s in sc}
        orq = {s: {r["item"]: [(r["name"], 1.0)] for r in rows[s]["rows"].values() if r["item"] is not None} for s in sc}
        res["recall"][sp] = {"from_N0_names_lexical": recall_block(n0q, rows, sc, vocab), "from_true_name_lexical": recall_block(orq, rows, sc, vocab)}
    res["vocab"] = vocab_block(vocab, sorted({r["name"] for s in allsc for r in rows[s]["rows"].values()}))
    for src in ("sam", "gt"):
        for sp, sf in (("dev", a.bundle), ("test", a.bundle.parent / "bundle_test")):
            sc = [s for s in allsc if C.is_dev(s) == (sp == "dev")]
            if (sf / "crops" / src).exists():
                res["crops"][f"{src}_{sp}"] = crops_block(sf, sc, src)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "cpu_analyses.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res["n0"], indent=1, default=float)[:3000])
    print(json.dumps(res["recall"], indent=1)[:2000])
    print(json.dumps(res["crops"], indent=1))


if __name__ == "__main__":
    import sys
    recall_main() if len(sys.argv) > 1 and sys.argv[1] == "recall" else main()
