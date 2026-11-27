"""Cluster side, stdlib only: carve-stack default check (scripts/bouchet/resume_default_run.sbatch).  python resume_default_compare.py
Per set: median APE of new/legacy on the verified subsets, and per-item (volume_ml, envelope) comparison against the reference runs
(new vs verify/out/<set>/fAC, legacy vs detfix r1_default and verify default).  Tolerance: exact equality, then max relative diff."""
import json
import statistics
from pathlib import Path

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
R = P / "resume_default"
SETS = {"mf3d": P / "data/metafood3d/e2e_scans", "nvc": P / "data/nv3d_e2e/scans"}
HELD = set((R / "keys_mf3d_heldout.txt").read_text().strip().split(","))
REF = {"new": [("verify_fAC", "verify/out/{s}/fAC")],
       "legacy": [("detfix_r1_default", "detfix/out/{s}/r1_default"), ("verify_default", "verify/out/{s}/default")]}


def items(d, k):
    f = d / "A/orbit" / f"{k}.json"
    if not f.exists():
        return None
    j = json.loads(f.read_text())
    return None if "error" in j else [(i.get("volume_ml"), i.get("volume_envelope_ml")) for i in j["result"].get("items", [])]


def est(it):
    pos = [v for v, e in it if e and e > 0]
    return sum(pos) if pos else None


def truth(g):
    return g["mesh_vol"] if g.get("watertight") and g.get("mesh_vol") == g.get("mesh_vol") else g.get("vol_gt")


for s, sc in SETS.items():
    gts = {d.name: json.loads((d / "gt.json").read_text()) for d in sorted((sc / "orbit").iterdir()) if (d / "gt.json").exists()}
    subs = ({"MF3D watertight 125": lambda k, g: not g.get("bowl") and g.get("watertight"),
             "MF3D held-out 63": lambda k, g: not g.get("bowl") and g.get("watertight") and k in HELD}
            if s == "mf3d" else {"NV-3D 99": lambda k, g: g.get("truth_src") != "ref"})
    for var in ("new", "legacy"):
        its = {k: items(R / "out" / s / var, k) for k in gts}
        print(f"\n== {s} {var}: {sum(v is not None for v in its.values())}/{len(its)} scans present")
        for nm, f in subs.items():
            ape = [abs(100 * (est(its[k]) / truth(g) - 1)) for k, g in gts.items()
                   if f(k, g) and its[k] and est(its[k]) and truth(g) and truth(g) > 0]
            print(f"  {nm}: n={len(ape)} median APE {statistics.median(ape):.4f}%  (<5%: {100 * sum(a < 5 for a in ape) / len(ape):.1f}%)")
        for lab, rd in REF[var]:
            rd = P / rd.format(s=s)
            same = diff = miss = 0
            mx, bad = 0.0, []
            for k in gts:
                a, b = its[k], items(rd, k)
                if a is None or b is None:
                    miss += 1
                    continue
                if a == b:
                    same += 1
                    continue
                diff += 1
                rel = max([abs(x[0] - y[0]) / max(abs(y[0]), 1e-9) for x, y in zip(a, b) if x[0] is not None and y[0] is not None]
                          + [0 if len(a) == len(b) else 9.9])
                mx = max(mx, rel)
                bad.append((k, rel))
            print(f"  vs {lab}: bit-identical {same}, differ {diff} (max rel diff {mx:.3g}), missing {miss}; worst {sorted(bad, key=lambda t: -t[1])[:5]}")
