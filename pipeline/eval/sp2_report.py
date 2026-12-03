"""samprompt2: assemble the arm table from the scoring outputs (local, numpy).

    python -m eval.sp2_report --res DIR --tags P0,p1,p3,... [--ref P0] [--boot 5000] [--out report.md]

DIR holds per tag (written by scripts/bouchet/sp2_score.sbatch): TAG.m2d.json, TAG.names.json, TAG.segb/summary.json, TAG.vol.md/report.json.
Deltas are paired vs the ref arm, scene-clustered bootstrap.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import sp2_metrics2d as M
from eval import sp2_names as NM


def f3(t, pct=False):
    if t is None:
        return "n/a"
    k = 100.0 if pct else 1.0
    return f"{t[0] * k:.1f} [{t[1] * k:.1f}, {t[2] * k:.1f}]" if pct else f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]"


def load(res: Path, tag: str) -> dict:
    d = {}
    for k, p in (("m2d", f"{tag}.m2d.json"), ("names", f"{tag}.names.json"), ("segb", f"{tag}.segb/summary.json"), ("vol", f"{tag}.vol.md/report.json")):
        f = res / p
        d[k] = json.loads(f.read_text()) if f.exists() else None
    return d


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=Path, required=True)
    ap.add_argument("--tags", required=True)
    ap.add_argument("--ref", default="P0")
    ap.add_argument("--boot", type=int, default=5000)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    tags = a.tags.split(",")
    R = {t: load(a.res, t) for t in set(tags) | {a.ref}}
    ref = R[a.ref]
    L = []
    # 2D
    L += ["### 2D (generic masks score 0.3+, names 0.2+, paired delta vs %s)" % a.ref, "",
          "| arm | merged items % | clean items % | mean best IoU | FP masks / item | name wrong-area share % | d name wrong-area (pp) | top-1 det wrong % | n items |", "|---|---|---|---|---|---|---|---|---|"]
    for t in tags:
        m = R[t]["m2d"]
        if m is None:
            L.append(f"| {t} | not scored |")
            continue
        s = m["summary"]
        fp = M.ratio(m["per_scene"], sorted(m["per_scene"]), "masks_fp", "items")
        d = M.paired(ref["m2d"]["per_scene"], m["per_scene"], a.boot)["name_wrong_area_share"] if t != a.ref else None
        L.append(f"| {t} | {f3(s['merged_item_share'], True)} | {f3(s['clean_share'], True)} | {f3(s['mean_best_iou'])} | {fp:.3f} | {f3(s['name_wrong_area_share'], True)} | "
                 f"{'ref' if d is None else f'{d[0] * 100:+.1f} [{d[1] * 100:+.1f}, {d[2] * 100:+.1f}]'} | {f3(s['top1_wrong_major_share'], True)} | {int(s['n_items'])} |")
    # names
    L += ["", "### Name-to-instance accuracy and per-name volume (raw volume, learned correction off)", "",
          "| arm | own-names acc % | d own acc vs ref (pp) | A1 acc % | d A1 acc vs ref (pp) | own per-name APE med % | A1 per-name APE med % | d A1 name APE vs ref | oracle acc % | n scenes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tags:
        n = R[t]["names"]
        if n is None:
            L.append(f"| {t} | not scored |")
            continue
        sc = sorted(n["units"]["own"]["acc"])
        rows = []
        for k in ("own", "A1"):
            acc = NM.stat(n["units"][k]["acc"], sc, a.boot, np.mean)
            nm = NM.stat(n["units"][k]["name"], sc, a.boot, np.median)
            if t != a.ref and ref["names"] is not None:
                scc = sorted(set(sc) & set(ref["names"]["units"][k]["acc"]))
                da = NM.pstat(ref["names"]["units"][k]["acc"], n["units"][k]["acc"], scc, a.boot, np.mean)
                dn = NM.pstat(ref["names"]["units"][k]["name"], n["units"][k]["name"], scc, a.boot, np.median)
                da, dn = f"{da[0]:+.1f} [{da[1]:+.1f}, {da[2]:+.1f}]", f"{dn[0]:+.1f} [{dn[1]:+.1f}, {dn[2]:+.1f}]"
            else:
                da = dn = "ref"
            rows.append((acc, nm, da, dn))
        oa = NM.stat(n["units"]["oracle"]["acc"], sc, a.boot, np.mean)
        L.append(f"| {t} | {rows[0][0][0]:.1f} [{rows[0][0][1]:.1f}, {rows[0][0][2]:.1f}] | {rows[0][2]} | {rows[1][0][0]:.1f} [{rows[1][0][1]:.1f}, {rows[1][0][2]:.1f}] | {rows[1][2]} | "
                 f"{rows[0][1][0]:.1f} | {rows[1][1][0]:.1f} [{rows[1][1][1]:.1f}, {rows[1][1][2]:.1f}] | {rows[1][3]} | {oa[0]:.1f} | {len(sc)} |")
    # 3D
    L += ["", "### 3D instance segmentation after the standard lift (segbench_score, --gt-visible --align translation, ref lift = %s)" % a.ref, "",
          "| arm | mIoU | d mIoU vs ref | clean rate | merged rate | split rate | pair_separated | extras / scene | name_acc (matched) | scenes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tags:
        s = R[t]["segb"]
        if s is None:
            L.append(f"| {t} | not scored |")
            continue
        o = s["arm"]["groups"]["overall"]
        g = lambda k: f"{o[k]['est']:.3f} [{o[k]['lo']:.3f}, {o[k]['hi']:.3f}]" if k in o and o[k]["est"] == o[k]["est"] else "n/a"   # noqa: E731
        pd = (s.get("paired_vs_baseline") or {}).get("diff", {}).get("mIoU")
        dd = "ref" if t == a.ref or pd is None else f"{pd['est']:+.3f} [{pd['lo']:+.3f}, {pd['hi']:+.3f}]"
        L.append(f"| {t} | {g('mIoU')} | {dd} | {g('clean_rate')} | {g('merged_rate')} | {g('split_rate')} | {g('pair_separated')} | {g('extras_per_scene')} | {g('name_acc')} | {s['arm']['n_scenes']} |")
    # volume
    L += ["", "### Volume through the unchanged stage (median APE %, raw, [95 % CI], delta vs ref)", "",
          "| arm | per-item strict | d item | per-name (owner-named) | d name | per-name (pipeline names) | d nameP | per-scan | d scan | n items |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tags:
        v = R[t]["vol"]
        if v is None:
            L.append(f"| {t} | not scored |")
            continue
        arm = v["arms"].get(t) or next(iter(v["arms"].values()))
        fm = lambda x: "n/a" if not x else f"{x[0]:.1f} [{x[1]:.1f}, {x[2]:.1f}]"                                     # noqa: E731
        fd = lambda x: "ref" if not x else f"{x[0]:+.1f} [{x[1]:+.1f}, {x[2]:+.1f}]"                                  # noqa: E731
        L.append(f"| {t} | {fm(arm['item'])} | {fd(arm['d_item'])} | {fm(arm['name'])} | {fd(arm['d_name'])} | {fm(arm['nameP'])} | {fd(arm['d_nameP'])} | {fm(arm['scan'])} | {fd(arm['d_scan'])} | {arm['item'][3]} |")
    out = "\n".join(L) + "\n"
    print(out)
    if a.out:
        a.out.write_text(out)


if __name__ == "__main__":
    main()
