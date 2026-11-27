"""Part 1 diagnostic: GT items merged cross-name under the default but alone under a freeing variant (e.g. --merge none).

    python -m eval.samlift_freed overlap --runs ROOT --variant mn --list dev.txt --out DIR      # cluster: per scene GT x pipeline-label point overlap (needs scene dirs)
    python -m eval.samlift_freed report  --runs ROOT --ov DIR --sets gtrain,gval,v3train,v3val [--base default --var mn] [--out FILE.md]

Buckets for a freed GT item g under the freeing variant (owner label L; shared = lift points within 5 mm of g after ICP to the GT frame):
  fragmented   >= 2 kept pipeline items each hold >= FRAG_SHARE of g's lifted points (g split across instances: the merge was also re-joining fragments)
  contaminated owner L holds < PURE of its own points on g (L spills onto neighbours: 2D mask bleed, not a clean freed item)
  clean        neither: error is the volume of the freed piece itself (occlusion / underside / contact surface)
Scorer check: under the default a merged blob is scored once against the SUM of the covered GT volumes and shared back by GT proportion (oracle), so every covered item
gets the blob's group error and over/under-estimates of the members cancel.  We compare per-item APE with the same GT items' group-sum APE under the freeing variant.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.samlift_report import check_sets, gt_rows, load, pct

FRAG_SHARE, PURE = 0.15, 0.8


def overlap(runs: Path, variant: str, lst: Path, out: Path, strict: bool = False) -> None:
    """strict (benchmark): a missing or errored run / lift file for any listed scene is a hard error instead of a skip."""
    from scipy.spatial import cKDTree
    from synth_learn.rm_match import MATCH_MM, reg_icp
    for ln in lst.read_text().splitlines():
        if not ln.strip():
            continue
        sset, d = ln.split("\t")
        sd = Path(d)
        f = out / sset / f"{sd.name}.json"
        rj, lp = runs / variant / sset / f"{sd.name}.json", runs / variant / sset / f"{sd.name}.lift.npz"
        if f.exists():
            continue
        if not rj.exists() or not lp.exists():
            if strict:
                raise SystemExit(f"overlap: run or lift file missing for {sset}/{sd.name} ({rj}, {lp})")
            continue
        res = json.loads(rj.read_text())
        if "error" in res:
            if strict:
                raise SystemExit(f"overlap: errored run for {sset}/{sd.name}: {res['error'][:200]}")
            continue
        z = np.load(lp)
        xyz, lab = z["xyz"].astype(float), z["lift_label"].astype(int)
        mp = {int(k): int(v) for k, v in (((res.get("support") or {}).get("merge") or {}).get("merged") or {}).items()}
        lab0 = lab.copy()
        for s_, d_ in mp.items():
            lab[lab0 == s_] = d_
        pz = np.load(sd / "gt/points.npz")
        gxyz, glab = pz["xyz"].astype(float), pz["label"].astype(int)
        keep = np.flatnonzero((lab > 0) & (lab < 252))
        gfood = np.flatnonzero((glab > 0) & (glab < 252))
        if len(keep) < 50 or len(gfood) < 50:
            continue
        rng = np.random.default_rng(0)
        R, t = reg_icp(xyz[rng.choice(keep, min(len(keep), 8000), replace=False)], gxyz[rng.choice(gfood, min(len(gfood), 8000), replace=False)])
        d_, j = cKDTree(gxyz[gfood]).query(xyz[keep] @ R.T + t, distance_upper_bound=MATCH_MM * 1e-3)
        ok = np.isfinite(d_) & (j < len(gfood))
        gl = glab[gfood][np.minimum(j, len(gfood) - 1)][ok]
        L = lab[keep][ok]
        cnt: dict = {}
        for g, l in zip(gl.tolist(), L.tolist()):
            cnt[f"{g},{l}"] = cnt.get(f"{g},{l}", 0) + 1
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"cnt": cnt}))


def buckets(ov: dict, gid: int, owner: int) -> tuple[str, int, float]:
    cnt = {tuple(map(int, k.split(","))): n for k, n in ov["cnt"].items()}
    ng = sum(n for (g, _), n in cnt.items() if g == gid)
    nl = sum(n for (_, l), n in cnt.items() if l == owner)
    frag = sum(1 for (g, l), n in cnt.items() if g == gid and ng and n / ng >= FRAG_SHARE)
    pure = cnt.get((gid, owner), 0) / nl if nl else 0.0
    return ("fragmented" if frag >= 2 else "contaminated" if pure < PURE else "clean"), frag, pure


def report(a) -> str:
    sets = a.sets.split(",")
    check_sets(sets)
    RB, RV = load(a.runs, a.base, sets), load(a.runs, a.var, sets)
    rows = []
    for sc in sorted(set(RB) & set(RV)):
        b, v = RB[sc], RV[sc]
        gb = {r["gid"]: r for r in gt_rows(b, sc)}
        gv = {r["gid"]: r for r in gt_rows(v, sc)}
        ib, iv = b["gt_match"]["items"], v["gt_match"]["items"]
        ovf = Path(a.ov) / sc.split(":")[0] / (sc.split(":")[1] + ".json")
        ov = json.loads(ovf.read_text()) if ovf.exists() else None
        for g, rb in gb.items():
            rv = gv.get(g)
            if rb["status"] != "merged" or rv is None or rv["status"] != "matched" or rb["est"] is None or rv["est"] is None:
                continue
            if len({x.lower() for x in ib[str(rb["item"])]["gt_names"]}) < 2:
                continue                                               # same-name merge: by design, not a freed cross-name item
            bk = buckets(ov, g, rv["item"]) if ov else ("n/a", 0, 0.0)
            rows.append({"sc": sc, "gid": g, "vol": rb["vol"], "grp": rb["item"], "b_est": rb["est"], "v_est": rv["est"], "bucket": bk[0], "nfrag": bk[1], "pure": bk[2],
                         "v_n": iv[str(rv["item"])]["n_gt"]})
    out = [f"# freed items: merged cross-name under {a.base}, alone under {a.var} ({len(rows)} GT items, {len({r['sc'] for r in rows})} scenes)\n"]
    if not rows:
        return "\n".join(out)
    ape_b = np.abs(pct([r["b_est"] for r in rows], [r["vol"] for r in rows]))
    ape_v = np.abs(pct([r["v_est"] for r in rows], [r["vol"] for r in rows]))
    # group-sum APE under the freeing variant: sum of that variant's item estimates over the GT items of one default blob vs the sum of their GT volumes
    grp: dict = {}
    for r in rows:
        grp.setdefault((r["sc"], r["grp"]), []).append(r)
    gsum = {k: abs(100 * (sum(x["v_est"] for x in v) / sum(x["vol"] for x in v) - 1)) for k, v in grp.items()}
    ape_g = np.array([gsum[(r["sc"], r["grp"])] for r in rows])
    gb_sum = np.array([abs(100 * (v[0]["b_est"] * sum(x["vol"] for x in v) / v[0]["vol"] / sum(x["vol"] for x in v) - 1)) for v in grp.values()])
    out.append("| measure | n | median APE | mean APE |\n|---|---|---|---|")
    out.append(f"| {a.base}: item share of blob (as scored) | {len(rows)} | {np.median(ape_b):.1f} | {ape_b.mean():.1f} |")
    out.append(f"| {a.var}: own item APE | {len(rows)} | {np.median(ape_v):.1f} | {ape_v.mean():.1f} |")
    out.append(f"| {a.var}: group-sum APE of the same items (cancellation allowed, as the blob is scored) | {len(rows)} | {np.median(ape_g):.1f} | {ape_g.mean():.1f} |")
    d = ape_v - ape_b
    out.append(f"\nPaired per-item |APE| difference ({a.var} - {a.base}): median {np.median(d):+.1f}, mean {d.mean():+.1f}; {a.var} better for {100 * np.mean(d < 0):.0f}% of items. "
               f"Blobs: {len(grp)} (median {np.median([len(v) for v in grp.values()]):.0f} GT items each); blob APE median {np.median(gb_sum):.1f}.\n")
    out.append("| bucket | n | median APE default | median APE freed | median signed freed | group-sum APE freed | median share of owner pts on g |\n|---|---|---|---|---|---|---|")
    for bk in ("fragmented", "contaminated", "clean", "n/a"):
        m = np.array([r["bucket"] == bk for r in rows])
        if not m.any():
            continue
        sg = pct([r["v_est"] for r in np.array(rows, object)[m]], [r["vol"] for r in np.array(rows, object)[m]])
        out.append(f"| {bk} | {int(m.sum())} | {np.median(ape_b[m]):.1f} | {np.median(ape_v[m]):.1f} | {np.median(sg):+.1f} | {np.median(ape_g[m]):.1f} | {np.median([r['pure'] for r in np.array(rows, object)[m]]):.2f} |")
    # freed variant: signed error split for clean items
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["overlap", "report"])
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--variant", default="mn")
    ap.add_argument("--list", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--ov")
    ap.add_argument("--strict", action="store_true", help="overlap: missing / errored run or lift file is an error (benchmark)")
    ap.add_argument("--sets", default="gtrain,gval,v3train,v3val")
    ap.add_argument("--base", default="default")
    ap.add_argument("--var", default="mn")
    a = ap.parse_args(argv)
    if a.cmd == "overlap":
        overlap(a.runs, a.variant, a.list, a.out, a.strict)
    else:
        t = report(a)
        print(t)
        if a.out:
            a.out.write_text(t)


if __name__ == "__main__":
    main()
