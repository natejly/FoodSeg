"""Tables for the opt-in scene partition (`run_meal --partition nearest`, results/error_budget/PARTITION.md). numpy only; runs anywhere.

    python -m eval.partition_report synth ROOT DS [--base R2 --new R2n]    # ROOT/<rung>/<scene>.json from eval.final_synth_run (rungs R2 = columns, R2n = nearest)
    python -m eval.partition_report reg COLUMNS_DIR NEAREST_DIR            # two eval.mf3d_e2e_run output dirs (A/orbit/<key>.json): single-item scans must be bit-identical

synth prints, via eval.plated_report: per-item median APE for the items matched in both rungs and again with unmatched GT items counted as 100 % error, the
subsets (isolated / stacked / rigid / soft / ...), the scene TOTAL error; then (here) the items that went through the partition by kind pair (own kind + the kinds
of the items in its contact group), the change in the sum over each group, and a check that every item outside a group is bit-identical in the two rungs.
Kinds come from results/error_budget/synth/items.csv `source` (rigid = nv3d, soft = procedural_piece, sauce = procedural_topping, leaf = procedural_leaves).
Also writes ROOT/partition_items.csv (one row per GT item with both volumes, the group and its kind pair).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval import plated_report as PR

KIND = {"nv3d": "rigid", "procedural_piece": "soft", "procedural_topping": "sauce", "procedural_leaves": "leaf"}


def _items(res: dict) -> dict:
    return {(sc, int(it.get("gt_id", it["id"]))): it for sc, j in res.items() for it in j["items"] if it.get("volume_ml") is not None}


def synth(a) -> None:
    root, ds = a.root, a.ds
    for extra in ([], ["--unmatched100"]):
        print(f"\n# ---- {'unmatched GT items counted as 100 % error' if extra else 'items matched in both rungs'} ----\n")
        PR.main([str(root), ds, "--variants", f"{a.base},{a.new}", "--ref", a.base, "--subsets", "--items", str(a.items), *extra])
    gt = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(a.items)) if r["ds"] == ds}
    B, N = PR.load(root, a.base), PR.load(root, a.new)
    ib, inn = _items(B), _items(N)
    grouped = {k for k, it in inn.items() if it.get("partition")}
    changed = [k for k in ib if k in inn and k not in grouped and ib[k]["volume_ml"] != inn[k]["volume_ml"]]
    nscene = sum(1 for s in N.values() if (s.get("partition") or {}).get("groups"))
    print(f"\n## Partition footprint\n\n{len(N)} scenes in {a.new}; {nscene} with at least one contact group; {len(grouped)} items in groups of {len(inn)}; "
          f"items outside any group that differ from {a.base}: {len(changed)} (must be 0){' ' + str(changed[:5]) if changed else ''}\n")
    rows = []
    for k in sorted(set(ib) & set(inn)):
        g = gt.get(k)
        if g is None:
            continue
        grp = (inn[k].get("partition") or {}).get("group") or []
        kinds = sorted({KIND.get(gt[(k[0], i)]["source"], "?") for i in grp if (k[0], i) in gt} | {KIND.get(g["source"], "?")}) if grp else []
        rows.append({"scene": k[0], "id": k[1], "name": g["name"], "kind": KIND.get(g["source"], "?"), "stacked": g["stacked"], "gt_ml": float(g["gt"]),
                     "columns_ml": ib[k]["volume_ml"], "nearest_ml": inn[k]["volume_ml"], "grouped": bool(grp), "pair": "+".join(kinds)})
    if rows:
        with open(root / "partition_items.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("## Grouped items by kind pair (own kind + kinds of its contact group; median APE %, signed %)\n\n"
          f"| pair | n | {a.base} APE | {a.new} APE | {a.base} signed | {a.new} signed | change |\n|---|---|---|---|---|---|---|")
    for pair in sorted({r["pair"] for r in rows if r["grouped"]}):
        rr = [r for r in rows if r["grouped"] and r["pair"] == pair]
        eb = 100 * (np.array([r["columns_ml"] / r["gt_ml"] for r in rr]) - 1)
        en = 100 * (np.array([r["nearest_ml"] / r["gt_ml"] for r in rr]) - 1)
        print(f"| {pair} | {len(rr)} | {np.median(np.abs(eb)):.1f} | {np.median(np.abs(en)):.1f} | {np.median(eb):+.1f} | {np.median(en):+.1f} | "
              f"{np.median(np.abs(en)) - np.median(np.abs(eb)):+.1f} |")
    gr = [r for r in rows if r["grouped"]]
    if gr:
        eb, en = (100 * (np.array([r[c] / r["gt_ml"] for r in gr]) - 1) for c in ("columns_ml", "nearest_ml"))
        print(f"| all grouped | {len(gr)} | {np.median(np.abs(eb)):.1f} | {np.median(np.abs(en)):.1f} | {np.median(eb):+.1f} | {np.median(en):+.1f} | "
              f"{np.median(np.abs(en)) - np.median(np.abs(eb)):+.1f} |")
    print("\n## Pile conservation: sum of the raw partition volumes of a group vs the group's pile (must match)\n")
    bad = 0
    for sc, j in N.items():
        for g in (j.get("partition") or {}).get("groups", []):
            raw = sum((it.get("partition") or {}).get("raw_ml", 0.0) for it in j["items"] if it["id"] in g["ids"])
            bad += abs(raw - g["pile_ml"]) > 1e-6 * max(g["pile_ml"], 1.0)
    print(f"groups where they differ: {bad}\n")


def reg(a) -> None:
    def load(d: Path) -> dict:
        out = {}
        for f in sorted((d / "A" / "orbit").glob("*.json")):
            j = json.loads(f.read_text())
            out[j["key"]] = j
        return out
    C, N = load(a.columns), load(a.nearest)
    keys = sorted(set(C) & set(N))
    ident = diff = err = ng = 0
    worst = 0.0
    for k in keys:
        if "error" in C[k] or "error" in N[k]:
            err += 1
            continue
        vc = [(i["id"], i["volume_ml"]) for i in C[k]["result"]["items"]]
        vn = [(i["id"], i["volume_ml"]) for i in N[k]["result"]["items"]]
        ng += bool(((N[k]["result"].get("support") or {}).get("partition") or {}).get("groups"))
        if vc == vn:
            ident += 1
        else:
            diff += 1
            worst = max(worst, max((abs(x[1] - y[1]) for x, y in zip(vc, vn)), default=0.0))
    print(f"{len(keys)} scans in both ({len(C)} columns, {len(N)} nearest): identical {ident}, different {diff}, errors {err}, scans with a contact group in nearest {ng}; "
          f"largest volume difference {worst:.6f} mL")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("synth")
    s.add_argument("root", type=Path)
    s.add_argument("ds")
    s.add_argument("--base", default="R2")
    s.add_argument("--new", default="R2n")
    s.add_argument("--items", type=Path, default=Path(__file__).resolve().parents[2] / "results/error_budget/synth/items.csv")
    r = sub.add_parser("reg")
    r.add_argument("columns", type=Path)
    r.add_argument("nearest", type=Path)
    a = ap.parse_args(argv)
    synth(a) if a.cmd == "synth" else reg(a)


if __name__ == "__main__":
    main()
