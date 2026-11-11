"""MF3D floor audit tables (local).  python -m eval.errbudget_floor_mf3d_report FLOORDIR

Needs FLOORDIR/{defA_all.csv, gateoff_125.csv, mesh_audit_*.csv, render_mf3d/floor_render.csv}. Writes FLOORDIR/mf3d_objects.csv, prints tables.
"""
from __future__ import annotations

import csv
import glob
import re
import sys
from pathlib import Path

import numpy as np

D = Path(sys.argv[1])
f = lambda x: float(x) if x not in ("", "None", "nan", "NaN", None) else np.nan      # noqa: E731
rng = np.random.default_rng(0)


def boot_diff(a, b, n=10000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    da = np.median(a[rng.integers(0, len(a), (n, len(a)))], 1)
    db = np.median(b[rng.integers(0, len(b), (n, len(b)))], 1)
    d = db - da
    return float(np.median(b) - np.median(a)), *np.percentile(d, [2.5, 97.5])


def med(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(np.median(x)) if len(x) else np.nan


A = {r["key"]: r for r in csv.DictReader(open(D / "defA_all.csv"))}
G = {r["key"]: r for r in csv.DictReader(open(D / "gateoff_125.csv"))}
M = {}
for p in sorted(glob.glob(str(D / "mesh_audit_*.csv"))):
    for r in csv.DictReader(open(p)):
        M[r["key"]] = r
print(f"default run: {len(A)} scans; gate OFF run (headline): {len(G)}; mesh audit rows {len(M)}")

# 1. reproduce headline
same = [abs(f(A[k]["est_ml"]) - f(G[k]["est_ml"])) for k in G]
print(f"reproduction: {len(G)} keys; max |est difference| between my default run and resume_gate/out/off = {max(same):.4g} mL; identical for {sum(s == 0 for s in same)}")
wt_keys = [k for k, r in A.items() if r["watertight"] == "True" and r["bowl"] != "True"]
cats = {k: re.sub(r"\(bowl\)", "", A[k]["category"]).strip().lower() for k in A}
uc = sorted({cats[k] for k in G})
dev = {c for i, c in enumerate(uc) if i % 2 == 0}
held = {k for k in G if cats[k] not in dev}
signed = {k: 100 * (f(A[k]["est_ml"]) / f(A[k]["mesh_ml"]) - 1) for k in wt_keys}
for lab, ks in (("all watertight non-bowl", [k for k in G]), ("held-out", sorted(held))):
    s = np.array([signed[k] for k in ks])
    print(f"headline {lab}: n={len(ks)} median APE {np.median(abs(s)):.2f}% signed {np.median(s):+.2f}% mean APE {np.mean(abs(s)):.2f}%")

# 2. counts
rows = []
for k, r in A.items():
    row = dict(key=k, category=cats[k], bowl=r["bowl"] == "True", watertight=r["watertight"] == "True", sheet=f(r["sheet_ml"]), mesh=f(r["mesh_ml"]),
               est=f(r["est_ml"]), carve_used=r["carve_used"], sigma=f(r["sigma_mm"]), ext=(f(r["ext_x"]), f(r["ext_y"]), f(r["ext_z"])), weight=f(r["weight_g"]))
    m = M.get(k, {})
    row.update({c: f(m.get(c)) for c in ("hull_vol_ml", "obb_vol_ml", "vox_fill_ml", "repair_vol_ml", "signed_vol_ml", "abs_vol_ml", "comp_pos_ml", "comp_neg_ml",
                                         "boundary_frac", "n_boundary_edges", "n_nonmanifold_edges", "n_wind_inconsistent_edges", "n_duplicate_faces",
                                         "n_components", "n_zero_area", "slice_bottom_over_next", "raw_ptp", "density_implied", "area_cm2", "euler")})
    row["repair_wt"] = m.get("repair_watertight") == "True"
    row["tm_is_volume"] = m.get("tm_is_volume") == "True"
    row["ape_sheet"] = 100 * abs(row["est"] / row["sheet"] - 1)
    row["sgn_sheet"] = 100 * (row["est"] / row["sheet"] - 1)
    row["ape_mesh"] = 100 * abs(row["est"] / row["mesh"] - 1) if row["watertight"] else np.nan
    rows.append(row)
nb = [r for r in rows if not r["bowl"]]
W = [r for r in nb if r["watertight"]]
N = [r for r in nb if not r["watertight"]]
bw = [r for r in rows if r["bowl"]]
print(f"\nobjects {len(rows)}: non-bowl {len(nb)} (watertight {len(W)}, not {len(N)}), bowl {len(bw)} (watertight {sum(r['watertight'] for r in bw)})")
print(f"categories: watertight non-bowl {len({r['category'] for r in W})}, non-watertight non-bowl {len({r['category'] for r in N})}, all {len({r['category'] for r in nb})}")
wh = [r for r in W if r['key'] in held]
print(f"held-out (odd categories of the headline set): watertight n={len(wh)}; of the {len(held)} keys; non-watertight objects in the held-out categories: {sum(1 for r in N if r['category'] not in dev)} (categories not in dev) ")

# 3. default APE: watertight vs not
print("\nDEFAULT (shipped) APE vs sheet volume, non-bowl:")
for lab, S in (("watertight (headline set; sheet=mesh)", W), ("non-watertight", N), ("all non-bowl", nb)):
    a = np.array([r["ape_sheet"] for r in S])
    s = np.array([r["sgn_sheet"] for r in S])
    print(f"  {lab:40s} n={len(S):3d} median APE {np.median(a):5.2f}%  signed {np.median(s):+6.2f}%  mean APE {np.mean(a):6.2f}%  p90 {np.percentile(a, 90):6.1f}%  frac APE>5%: {np.mean(a > 5):.2f}")
d, lo, hi = boot_diff([r["ape_sheet"] for r in W], [r["ape_sheet"] for r in N])
print(f"  median APE difference non-watertight minus watertight: {d:+.2f} pp, bootstrap 95% CI [{lo:+.2f}, {hi:+.2f}] (independent resamples)")
print("  carve used:", {lab: sum(1 for r in S if r["carve_used"] == "True") for lab, S in (("W", W), ("N", N))}, " sigma_hat median W/N", med([r["sigma"] for r in W]), med([r["sigma"] for r in N]))

# 4. shape-class comparison
def feats(r):
    e = sorted(r["ext"])
    return dict(vol=r["sheet"], flat=e[0] / e[2], obbfill=r["sheet"] / (np.prod(e) * 1) if np.prod(e) else np.nan, hullratio=r["sheet"] / r["hull_vol_ml"] if r["hull_vol_ml"] else np.nan,
                maxext=e[2], area_per_vol=r["area_cm2"] / r["sheet"] if r["area_cm2"] else np.nan, density=r["weight"] / r["sheet"])
print("\nshape-class mix (medians), non-bowl:")
for lab, S in (("watertight", W), ("non-watertight", N)):
    F = [feats(r) for r in S]
    print(f"  {lab:15s} " + "  ".join(f"{k} {np.nanmedian([x[k] for x in F]):.3g}" for k in F[0]))
# APE vs shape features, pooled over all non-bowl
for k in ("vol", "flat", "hullratio", "maxext"):
    x = np.array([feats(r)[k] for r in nb])
    y = np.array([r["ape_sheet"] for r in nb])
    ok = np.isfinite(x) & np.isfinite(y)
    q = np.quantile(x[ok], [0, 1 / 3, 2 / 3, 1])
    print(f"  APE by {k} tercile ({q.round(3)}): " + ", ".join(f"{np.median(y[ok][(x[ok] >= q[i]) & (x[ok] <= q[i + 1])]):.1f}%" for i in range(3)))
# matched comparison: within category present in both groups
cw = {r["category"] for r in W}
cn = {r["category"] for r in N}
both = cw & cn
if both:
    a = [r["ape_sheet"] for r in W if r["category"] in both]
    b = [r["ape_sheet"] for r in N if r["category"] in both]
    print(f"  categories with both kinds: {len(both)}; median APE watertight {np.median(a):.1f}% (n={len(a)}) vs non-watertight {np.median(b):.1f}% (n={len(b)})")
print("  non-watertight categories (count):", {c: sum(1 for r in N if r['category'] == c) for c in sorted(cn)})

# 5. why non-watertight, and how reliable is the sheet volume there
if M:
    print("\nnon-watertight objects: cause and sheet reliability")
    n_open = sum(1 for r in N if r["n_boundary_edges"] > 0)
    n_nm = sum(1 for r in N if r["n_nonmanifold_edges"] > 0)
    print(f"  with boundary (open) edges {n_open}/{len(N)}; with non-manifold edges {n_nm}/{len(N)}; both {sum(1 for r in N if r['n_boundary_edges'] > 0 and r['n_nonmanifold_edges'] > 0)}")
    bf = np.array([r["boundary_frac"] for r in N])
    print(f"  boundary-edge fraction: median {np.nanmedian(bf):.4f} p90 {np.nanpercentile(bf, 90):.4f}")
    wr = [r for r in N if r["repair_wt"]]
    print(f"  trimesh merge+fill_holes+fix_normals closes {len(wr)}/{len(N)}; repaired volume vs sheet: median |diff| {np.nanmedian([100 * abs(r['repair_vol_ml'] / r['sheet'] - 1) for r in wr]):.2f}%  frac >2%: {np.mean([abs(r['repair_vol_ml'] / r['sheet'] - 1) > 0.02 for r in wr]):.2f}  signed median {np.nanmedian([100 * (r['repair_vol_ml'] / r['sheet'] - 1) for r in wr]):+.2f}%")
    # voxel fill bias calibrated on watertight
    cb = np.array([r["vox_fill_ml"] / r["mesh"] for r in W if np.isfinite(r["vox_fill_ml"])])
    print(f"  voxel-fill/mesh-volume on watertight objects (pitch = max extent/120): median {np.median(cb):.3f} IQR [{np.percentile(cb, 25):.3f}, {np.percentile(cb, 75):.3f}]")
    cbm = np.median(cb)
    vn = np.array([r["vox_fill_ml"] / (cbm * r["sheet"]) for r in N if np.isfinite(r["vox_fill_ml"])])
    print(f"  non-watertight: bias-corrected voxel fill / sheet: median {np.median(vn):.3f}, frac |.-1|>5%: {np.mean(abs(vn - 1) > 0.05):.2f}, >10%: {np.mean(abs(vn - 1) > 0.10):.2f}, >20%: {np.mean(abs(vn - 1) > 0.2):.2f}")
    hn = np.array([r["sheet"] / r["hull_vol_ml"] for r in N])
    print(f"  sheet/hull volume: non-watertight median {np.nanmedian(hn):.3f}; watertight {np.nanmedian([r['sheet'] / r['hull_vol_ml'] for r in W]):.3f}")
    # 6. GT quality among watertight: cavities etc
    print("\nGT-volume quality on the 126 watertight objects (non-bowl %d):" % len(W))
    sm = np.array([100 * abs(r["sheet"] / r["mesh"] - 1) for r in W])
    print(f"  |sheet vs mesh volume|: median {np.median(sm):.4f}% p99 {np.percentile(sm, 99):.3f}% max {sm.max():.3f}%; n>2%: {(sm > 2).sum()}")
    neg = np.array([r["comp_neg_ml"] / max(r["comp_pos_ml"], 1e-9) for r in W])
    print(f"  inner shells / inside-out components: n with comp_neg > 0.5% of comp_pos: {(neg > 0.005).sum()}, >2%: {(neg > 0.02).sum()}  (max {neg.max() * 100:.2f}%)")
    sg = np.array([r["signed_vol_ml"] for r in W])
    print(f"  signed volume negative (globally inside-out): {(sg < 0).sum()}; multi-component meshes: {sum(1 for r in W if r['n_components'] > 1)}; duplicate faces>0: {sum(1 for r in W if r['n_duplicate_faces'] > 0)}; "
          f"inconsistent winding edges>0: {sum(1 for r in W if r['n_wind_inconsistent_edges'] > 0)}; zero-area faces>0: {sum(1 for r in W if r['n_zero_area'] > 0)}")
    vv = np.array([r["vox_fill_ml"] / (cbm * r["mesh"]) for r in W if np.isfinite(r["vox_fill_ml"])])
    print(f"  voxel outer-fill (bias-corrected) vs mesh volume: |.-1| >2%: {np.mean(abs(vv - 1) > 0.02):.2f}, >5%: {np.mean(abs(vv - 1) > 0.05):.2f}  (voxel noise floor; cavity detector only if large)")
    print(f"  mesh volume vs convex hull: watertight median {np.median([r['mesh'] / r['hull_vol_ml'] for r in W]):.3f}, p10 {np.percentile([r['mesh'] / r['hull_vol_ml'] for r in W], 10):.3f}")
    raw = [r for r in nb if np.isfinite(r["raw_ptp"]) and r["raw_ptp"] > 2.0]
    print(f"  meshes whose raw extent > 2 (loaded as mm, x1e-3): {len(raw)} / {len(nb)}")
    ex = np.array([max(r["ext"]) for r in nb])
    print(f"  max extent cm: min {ex.min():.1f} p10 {np.percentile(ex, 10):.1f} median {np.median(ex):.1f} p90 {np.percentile(ex, 90):.1f} max {ex.max():.1f}")
    dn = np.array([r["weight"] / r["sheet"] for r in nb])
    print(f"  implied density g/mL (sheet weight/vol): median {np.median(dn):.2f}; frac <0.3: {np.mean(dn < 0.3):.3f}; >1.5: {np.mean(dn > 1.5):.3f}")
    pl = [r for r in nb if np.isfinite(r["slice_bottom_over_next"]) and r["slice_bottom_over_next"] > 1.8]
    print(f"  base-plate-like (bottom 3 mm slice area > 1.8x the 5-15 mm slices): {len(pl)} objects: " + ", ".join(r["key"] for r in pl[:20]))
    # fraction disagreement >2% between GT volume and a watertight outer-hull volume
    dis = []
    for r in W:
        outer = r["comp_pos_ml"] if np.isfinite(r["comp_pos_ml"]) else r["mesh"]
        dis.append(100 * abs(r["sheet"] / outer - 1))
    print(f"  GT vs outer-shell volume (positive components only): n>2%: {sum(d > 2 for d in dis)}/{len(W)}")
    # bowls
    print("\nbowl (X) objects, mesh includes bowl:")
    for r in bw:
        print(f"  {r['key']:34s} wt={r['watertight']} sheet {r['sheet']:.0f} mesh {r['mesh']:.0f} hull {r['hull_vol_ml']:.0f} est {r['est']:.0f}  est/sheet {r['est'] / r['sheet']:.2f}  comps {r['n_components']:.0f}")

# 7. render floor reproduction + decomposition
rf = D / "render_mf3d" / "floor_render.csv"
if rf.exists():
    R = list(csv.DictReader(open(rf)))
    s2 = {r["key"]: r for r in R if f(r["sigma_mm"]) == 2.0}
    dd = []
    for k, r in s2.items():
        if k in A and f(r["auto_pct"]) == f(r["auto_pct"]):
            ref = 100 * (f(A[k]["est_ml"]) / f(A[k]["mesh_ml"]) - 1)
            dd.append(f(r["auto_pct"]) - ref)
    print(f"\nrender floor: sigma 2 mm re-render + run vs the existing default run, same keys: n={len(dd)} max |difference| {np.max(abs(np.array(dd))):.3g} pct-points (0 = bit-identical scan+pipeline)")
import json
json.dump([{k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in r.items()} for r in rows], open(D / "mf3d_objects.json", "w"), default=str)
