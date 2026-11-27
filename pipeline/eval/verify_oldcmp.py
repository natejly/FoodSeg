"""Old code (commit a1bad820, before the deterministic fusion order / seeded plane fit / food-centred gate) vs HEAD 88aab05a, default config, clean sets.
Cluster side, stdlib only:  python3 verify_oldcmp.py   (reads $PROJ/verify/out and $PROJ/verify/old_a1bad820/out)
Per scan: summed item volume (envelope > 0) old vs new; counts of identical / different scans, relative differences, and median APE of both against the
same GT (MF3D: mesh volume for watertight non-bowl, NV-3D: vol_gt, 'ref' scans excluded)."""
import json
import statistics as st
from pathlib import Path

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
SC = {"mf3d": P / "data/metafood3d/e2e_scans", "nvc": P / "data/nv3d_e2e/scans"}
HELD = set((P / "resume_hull/out/keys_mf3d_heldout.txt").read_text().strip().split(","))


def est(p):
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    if "error" in j:
        return None
    its = [i for i in j["result"].get("items", []) if i.get("volume_envelope_ml", 0) > 0]
    return sum(i["volume_ml"] for i in its) if its else None


for name in ("mf3d", "nvc"):
    rows = []
    for d in sorted((SC[name] / "orbit").iterdir()):
        g = json.loads((d / "gt.json").read_text())
        if name == "mf3d":
            if g["bowl"] or not g["watertight"]:
                continue
            gt = g["mesh_vol"]
        else:
            if g["truth_src"] == "ref":
                continue
            gt = g["vol_gt"]
        a = est(P / "verify/old_a1bad820/out" / name / "default/A/orbit" / f"{d.name}.json")
        b = est(P / "verify/out" / name / "default/A/orbit" / f"{d.name}.json")
        rows.append((d.name, gt, a, b))
    ok = [r for r in rows if r[2] and r[3]]
    diff = [r for r in ok if r[2] != r[3]]
    rel = [abs(r[3] / r[2] - 1) for r in diff]
    print(f"{name}: scored rows {len(rows)}, both present {len(ok)}, identical {len(ok) - len(diff)}, differ {len(diff)}"
          + (f", rel diff median {st.median(rel):.2e} max {max(rel):.2e}" if diff else ""))
    mape = lambda sel, k: st.median(abs(100 * (r[k] / r[1] - 1)) for r in sel)
    print(f"   median APE old {mape(ok, 2):.3f}  new {mape(ok, 3):.3f}  (n={len(ok)})")
    if name == "mf3d":
        h = [r for r in ok if r[0] in HELD]
        print(f"   held-out {len(h)}: old {mape(h, 2):.3f} new {mape(h, 3):.3f}; differing scans: {[(r[0], round(r[3] / r[2] - 1, 5)) for r in diff][:10]}")
    else:
        print(f"   differing scans: {[(r[0], round(r[3] / r[2] - 1, 5)) for r in diff][:10]}")
