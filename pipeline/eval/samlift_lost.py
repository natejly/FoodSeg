"""Where do the lost GT items come from?  First cut from stored run_meal results (numpy only).

    python -m eval.samlift_lost --runs ROOT --sets v3train,v3val,gtrain,gval --out-dir DIR [--sam sam] [--gt gt]

ROOT/<cond>/<set>/<scene>.json as in eval.samlift_report (gt_match).  Writes DIR/lost_gt_items.csv (one row per scored GT item: kind/source, name, volume, touch, container, status with the
SAM masks, status of the same item in the GT-mask run, owner item size, scene orphan counts) and DIR/lost_taxonomy.md (verification table of the RUNMEAL_LEARNED.md section 2 counts,
then counts of every failure by GT source, volume bin, contact, container, name, and whether the GT-mask run matched the item).
Failure = status other than 'matched alone': merged (owner item covers >= 2 scored GT items; includes the legitimate same-name merge of GT-mask runs), dropped, no lifted points, other.
'orphan same-name in scene' = number of orphan kept items with the item's own name in that scene (PROXY for a split: gt_match has no orphan -> GT link).
Reserved held-out sets are refused (use eval.samlift_report --look rules); this tool has no --look.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval.samlift_report import RESERVED, gt_rows, item_rows, load, norm_name

VOL_BINS = [(0, 5, "1-5 mL"), (5, 20, "5-20 mL"), (20, 50, "20-50 mL"), (50, 100, "50-100 mL"), (100, 1e9, ">100 mL")]
TOUCH_BINS = [(-1, 0.02, "isolated (<2 %)"), (0.02, 0.2, "touch 2-20 %"), (0.2, 0.5, "touch 20-50 %"), (0.5, 9, "touch >50 %")]
STATES = ["matched", "merged", "dropped", "no lifted points", "other"]


def binof(x, bins) -> str:
    for lo, hi, n in bins:
        if lo < x <= hi:
            return n
    return bins[0][2]


def class_of(r: dict) -> str:
    return r["source"] or "?"


def collect(runs, sets, sam: str, gt: str) -> list[dict]:
    S, G = load(runs, sam, sets), load(runs, gt, sets)
    gstat = {(r["scene"], r["gid"]): r for sc, j in G.items() for r in gt_rows(j, sc)}
    rows = []
    for sc, j in S.items():
        its = {r["id"]: r for r in item_rows(j, sc)}
        orph = Counter(norm_name(r["name"]) for r in its.values() if r["orphan"])
        n_orph = sum(orph.values())
        for r in gt_rows(j, sc):
            g = gstat.get((sc, r["gid"]))
            rows.append({"set": sc.split(":")[0], "scene": sc, "gid": r["gid"], "name": r["name"], "source": class_of(r), "asset": r["asset"] or "procedural", "vol_ml": round(r["vol"], 3),
                         "vol_bin": binof(r["vol"], VOL_BINS), "stacked": r["stacked"], "container": r["container"], "status": r["status"], "gt_run_status": g["status"] if g else "no GT-mask run",
                         "owner_item_n_gt": (its[r["item"]]["n_gt"] if r["item"] in its else 0), "scene_orphans": n_orph, "orphan_same_name_in_scene": orph.get(norm_name(r["name"]), 0)})
    return rows, S, G


def table(rows: list[dict], key, title: str, order=None) -> list[str]:
    d = defaultdict(Counter)
    for r in rows:
        k = key(r)
        d[k][r["status"]] += 1
        if r["status"] != "matched" and r["gt_run_status"] == "matched":
            d[k]["_gtok"] += 1
        d[k]["_n"] += 1
    ks = order or sorted(d, key=lambda k: (-(d[k]["_n"] - d[k]["matched"]), str(k)))
    out = [f"\n### {title}\n", "| group | n | matched alone | merged | dropped | no lifted pts | other | lost % | lost but matched alone in GT-mask run |", "|---|---|---|---|---|---|---|---|---|"]
    for k in ks:
        c = d.get(k)
        if not c:
            continue
        lost = c["_n"] - c["matched"]
        out.append(f"| {k} | {c['_n']} | {c['matched']} | {c['merged']} | {c['dropped']} | {c['no lifted points']} | {c['other']} | {100 * lost / c['_n']:.1f} | {c['_gtok']} |")
    return out


def verify(R: dict, label: str) -> str:
    items = [r for sc, j in R.items() for r in item_rows(j, sc)]
    g = [r for sc, j in R.items() for r in gt_rows(j, sc)]
    c = Counter(r["status"] for r in g)
    merged_items = sum(1 for r in items if r["n_gt"] >= 2)
    return (f"| {label} | {len(R)} | {len(items)} | {sum(1 for r in items if r['n_gt'] >= 1)} | {sum(r['orphan'] for r in items)} | {merged_items} | {len(g)} | "
            f"{c['dropped'] + c['no lifted points'] + c['other']} ({c['dropped']} dropped, {c['no lifted points']} no lifted points, {c['other']} other) | {c['merged']} |")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, type=Path)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--sam", default="sam")
    ap.add_argument("--gt", default="gt")
    a = ap.parse_args(argv)
    sets = a.sets.split(",")
    if set(sets) & RESERVED:
        raise SystemExit(f"refusing reserved held-out sets {sorted(set(sets) & RESERVED)}")
    rows, S, G = collect(a.runs, sets, a.sam, a.gt)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    with open(a.out_dir / "lost_gt_items.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    md = [f"# Lost GT items, SAM 3 masks ({a.sam}) vs GT masks ({a.gt}); sets {sets}\n", "Failure = scored GT item not 'matched alone'; see eval/samlift_lost.py docstring for definitions.\n",
          "Verification of the RUNMEAL_LEARNED.md section 2 columns (merged items = kept items covering >= 2 scored GT items):\n",
          "| run | scenes | kept items | scored items (>= 1 scored GT) | orphan items | merged items | scored GT items | GT items with no kept item | GT items inside merged groups |", "|---|---|---|---|---|---|---|---|---|",
          verify(S, f"{a.sam} (all sets)"), verify(G, f"{a.gt} (all sets)")]
    for s in sets:
        md.append(verify({k: v for k, v in S.items() if k.startswith(s + ":")}, f"{a.sam} {s}"))
    md += table(rows, lambda r: "ALL", "Overall", ["ALL"])
    md += table(rows, lambda r: r["source"], "By GT source (nv3d = rigid asset, procedural_* = generated soft items)")
    md += table(rows, lambda r: r["vol_bin"], "By GT volume", [b[2] for b in VOL_BINS])
    md += table(rows, lambda r: "stacked / touching (> 2 %)" if r["stacked"] else "isolated (touch <= 2 %)", "By contact (GT stacked flag)")
    md += table(rows, lambda r: r["container"], "By container")
    md += table(rows, lambda r: r["gt_run_status"], "By status of the same item in the GT-mask run")
    md += table(rows, lambda r: "has same-name orphan in scene" if r["orphan_same_name_in_scene"] else "no same-name orphan", "Split proxy: same-name orphan kept item in the scene")
    bad = Counter(r["name"] for r in rows if r["status"] != "matched")
    tot = Counter(r["name"] for r in rows)
    md += table([r for r in rows if r["name"] in {n for n, _ in bad.most_common(25)}], lambda r: r["name"], "By GT name (25 names with most failures)")
    # orphans
    orows = [(r, sc) for sc, j in S.items() for r in item_rows(j, sc) if r["orphan"]]
    oc = Counter(r["kind"] for r, _ in orows)
    on = Counter(norm_name(r["name"]) for r, _ in orows)
    ov = np.array([r["est"] for r, _ in orows]) if orows else np.array([0.0])
    md += ["\n### Orphan kept items (cover no scored GT item)\n", f"{len(orows)} orphans in {len({sc for _, sc in orows})} scenes; volume_ml median {np.median(ov):.1f}, p90 {np.percentile(ov, 90):.1f}, sum {ov.sum():.0f}",
           "\nBy pipeline kind: " + ", ".join(f"{k} {n}" for k, n in oc.most_common()), "\n\nBy name (top 15): " + ", ".join(f"{k} {n}" for k, n in on.most_common(15))]
    gn = sum(1 for r in rows if r["gt_run_status"] == "no GT-mask run")
    if gn:
        md.append(f"\n{gn} GT items have no GT-mask run row.")
    (a.out_dir / "lost_taxonomy.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
