"""Tables for results/sam3d_synth/v3/sam3d_bias.md from sam3d_bias_diag.py rows.

    python pipeline/eval/sam3d_bias_report.py ROWS_DIR_OR_GLOB soft_items.json rows_A_dir OUT.md
Filter as sam3d_synth_report_v3: gt_ml > 1, on container, SAM 3D ok.
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

rows_dir, soft_p, rowsA_dir, out = sys.argv[1:5]
K111 = set(json.load(open(sys.argv[5]))) if len(sys.argv) > 5 else None   # item keys of the 111-item report set (both v2 and v3 filters)
R = [r for p in sorted(glob.glob(f"{rows_dir}/rows_*.json")) for r in json.load(open(p))]
soft = json.load(open(soft_p))
A = {(r["scene"], r["item"]): r for p in sorted(glob.glob(f"{rowsA_dir}/rows_A_*.json")) for r in json.load(open(p)) if r["split"] in ("val", "test")}
is_soft = lambda r: bool(soft.get(f"{r['scene']}:{r['item']}", {}).get("soft") or soft.get(f"{r['scene']}:{r['item']}", {}).get("topping"))
g = lambda r, k: r.get(k, np.nan) if r.get(k) is not None else np.nan
ok = [r for r in R if g(r, "gt_ml") > 1 and not r["off_container"] and np.isfinite(g(r, "med_ext_ml")) and (K111 is None or f"{r['scene']}:{r['item']}" in K111)]
for r in ok:
    r["soft"] = is_soft(r)
    r["stacked"] = r["stk_cell_frac"] >= 0.10
    r["sz"] = "small <15 mL" if r["gt_ml"] < 15 else ("medium 15-60" if r["gt_ml"] < 60 else "large >=60")
    for k, a in (("ext", "med_ext_ml"), ("raw", "med_raw_ml"), ("gt2", "med_gt_ext2_ml"), ("gt3", "med_gt_ext3_ml"), ("gthull", "med_gthull_ml")):
        r[f"e_{k}"] = 100 * (g(r, a) / r["gt_ml"] - 1)
    fu = r.get("fusion") or {}
    for k in ("f", "d", "h", "placed_median", "vote50"):
        r[f"e_{k}"] = 100 * (fu.get(f"{k}_ml", np.nan) / r["gt_ml"] - 1) if fu.get(f"{k}_ml") is not None else np.nan
    r["e_solid"] = 100 * (g(r, "med_mesh_solidity") / (r["gt_ml"] / g(r, "gt_hull_ml")) - 1)   # shape-only bias at GT hull scale
    r["e_hmgt"] = 100 * (g(r, "gt_env_ml") / r["gt_ml"] - 1)
for r in ok:   # box fill: V / (h x L1 x L2 of the GT-axes OBB), mesh (raw pm scale) vs GT; rp1 recovered from s_gt3
    ff, gf = [], []
    for v in r.get("views", []):
        try:
            rp1 = v["s_gt3"] ** 3 * v["raw_L_ratio"] * v["raw_h_ratio"]
            mbox = (v["raw_h_ratio"] * r["hG_cm"]) * (v["raw_L_ratio"] * r["LG_cm"]) * (r["LG2_cm"] / rp1)
            ff.append(v["raw_ml"] / mbox)
        except Exception:
            pass
    r["mesh_fill"] = float(np.median(ff)) if ff else np.nan
    r["gt_fill"] = r["gt_ml"] / (r["hG_cm"] * r["LG_cm"] * r["LG2_cm"])
    r["fill_ratio"] = r["mesh_fill"] / r["gt_fill"]
# the 111-item set of the report: A rows with ext_ml, same filter (v3 side)
set_a = {(r["scene"], r["item"]) for r in ok}
L = []
P = L.append
tot = lambda rs, k: 100 * (np.nansum([g(r, {"e_ext": "med_ext_ml", "e_raw": "med_raw_ml", "e_gt2": "med_gt_ext2_ml", "e_gt3": "med_gt_ext3_ml", "e_gthull": "med_gthull_ml"}[k]) for r in rs]) / np.sum([r["gt_ml"] for r in rs]) - 1)


def stat(rs, k):
    e = np.array([r[k] for r in rs], float); e = e[np.isfinite(e)]
    if not len(e):
        return "-"
    return f"{np.median(e):+.1f} / {np.median(abs(e)):.1f} / {np.mean(e):+.1f}"


groups = {"all": ok, "rigid": [r for r in ok if not r["soft"]], "soft/topping": [r for r in ok if r["soft"]],
          "stacked >=10%": [r for r in ok if r["stacked"]], "not stacked": [r for r in ok if not r["stacked"]],
          "rigid, not stacked": [r for r in ok if not r["soft"] and not r["stacked"]],
          "rigid, not stacked, kind!=pile": [r for r in ok if not r["soft"] and not r["stacked"] and r["kind"] != "pile"],
          "rigid, stacked": [r for r in ok if not r["soft"] and r["stacked"]],
          "soft, not stacked": [r for r in ok if r["soft"] and not r["stacked"]], "soft, stacked": [r for r in ok if r["soft"] and r["stacked"]]}
for s in ("small <15 mL", "medium 15-60", "large >=60"):
    groups[f"size {s}"] = [r for r in ok if r["sz"] == s]
    groups[f"rigid, size {s}"] = [r for r in ok if r["sz"] == s and not r["soft"]]
    groups[f"soft, size {s}"] = [r for r in ok if r["sz"] == s and r["soft"]]
P(f"# SAM 3D volume bias on nvpilot_v3 (val+test): n = {len(ok)} items with SAM 3D output, gt_ml > 1, on container\n")
P("Cells are `median signed % / median APE % / mean signed %` (volume vs GT solid volume gt_ml), per-item median over its views. "
  "Total = sum(est)/sum(GT)-1.\n")
cols = [("raw (pm scale)", "e_raw"), ("ext (a, reported)", "e_ext"), ("ext, GT extents (gt2)", "e_gt2"), ("ext3, GT extents (gt3)", "e_gt3"),
        ("pm scaled to GT hull", "e_gthull")]
P("## Table 1. Bias by group and estimator (H1, H2)\n")
P("| group | n | " + " | ".join(c for c, _ in cols) + " | total bias ext | total bias gt2 |")
P("|---|---|" + "---|" * (len(cols) + 2))
for nm, rs in groups.items():
    if not rs:
        continue
    P(f"| {nm} | {len(rs)} | " + " | ".join(stat(rs, k) for _, k in cols) + f" | {tot(rs, 'e_ext'):+.1f} | {tot(rs, 'e_gt2'):+.1f} |")
P("\n## Table 2. Real-sprint variants on the synth items (H5)\n")
P("Variants (fusion.py / combine.py code, GT masks, same views and fused points as the synth eval): pm raw median; (a) pm/ext median (= the synth eval); "
  "(placed) per-view ext meshes re-seated on the support; (d) SDF fusion of the ext meshes; (f) hull_f10 x LiDAR height map; (h) mean(d, f).\n")
vcols = [("pm raw", "e_raw"), ("a pm/ext", "e_ext"), ("placed median", "e_placed_median"), ("d sdf fusion", "e_d"), ("f hull x hm", "e_f"), ("h mean(d,f)", "e_h")]
P("| group | n | " + " | ".join(c for c, _ in vcols) + " |")
P("|---|---|" + "---|" * len(vcols))
for nm in ("all", "rigid", "soft/topping", "stacked >=10%", "not stacked", "rigid, not stacked", "rigid, not stacked, kind!=pile", "rigid, stacked", "soft, not stacked"):
    rs = groups[nm]
    P(f"| {nm} | {len(rs)} | " + " | ".join(stat(rs, k) for _, k in vcols) + " |")
P("\nTotal bias (sum/sum - 1, items with the variant): " + "; ".join(
    f"{c} {100 * (np.nansum([ (r.get('fusion') or {}).get(k.replace('e_', '') + '_ml', np.nan) if k not in ('e_raw', 'e_ext') else g(r, 'med_raw_ml' if k == 'e_raw' else 'med_ext_ml') for r in ok]) / np.sum([r['gt_ml'] for r in ok if np.isfinite(r[k])]) - 1):+.1f}%"
    for c, k in vcols))
P("\n## Table 3. Correlation of per-item signed error of ext with candidate drivers (Spearman rho, p), all / rigid / soft\n")
drivers = [("cov_vol", "fused coverage of GT height-map volume"), ("cov_cells", "fused coverage of GT footprint cells"), ("stk_cell_frac", "stacked cell fraction"),
           ("vsf", "visible surface fraction"), ("ext_scale", "s_ext (median)"), ("raw_ratio", "raw/GT volume"), ("lidar_len_over_gt", "fused L / GT L"), ("lidar_h_over_gt", "fused h / GT h"),
           ("raw_h_ratio", "raw mesh h / GT h"), ("raw_L_ratio", "raw mesh L / GT L"), ("mesh_solidity_ratio", "mesh solidity / GT solidity"), ("fill_ratio", "mesh box-fill / GT box-fill"),
           ("clip_frac_sup", "ext mesh below support (frac)"), ("icp_rot_deg", "ICP rotation (deg)"), ("mask_px", "mask pixels"), ("vis_over_amodal", "visible / amodal mask area"), ("gt_ml", "GT volume")]
for r in ok:
    r["raw_ratio"] = g(r, "med_raw_ml") / r["gt_ml"]
    r["lidar_len_over_gt"] = g(r, "LP_cm") / g(r, "LG_cm"); r["lidar_h_over_gt"] = g(r, "hP_cm") / g(r, "hG_cm")
    r["mesh_solidity_ratio"] = g(r, "med_mesh_solidity") / (r["gt_ml"] / g(r, "gt_hull_ml"))
    r["ext_scale"] = g(r, "med_ext_scale"); r["clip_frac_sup"] = g(r, "med_clip_frac_sup"); r["icp_rot_deg"] = g(r, "med_icp_rot_deg")
    r["mask_px"] = g(r, "med_mask_px"); r["vis_over_amodal"] = g(r, "med_vis_over_amodal"); r["raw_h_ratio"] = g(r, "med_raw_h_ratio"); r["raw_L_ratio"] = g(r, "med_raw_L_ratio")
P("| driver | all | rigid | soft/topping |")
P("|---|---|---|---|")
for k, lab in drivers:
    cells = []
    for rs in (ok, groups["rigid"], groups["soft/topping"]):
        x = np.array([r.get(k, np.nan) if r.get(k) is not None else np.nan for r in rs], float); y = np.array([r["e_ext"] for r in rs], float)
        m = np.isfinite(x) & np.isfinite(y)
        if m.sum() < 8:
            cells.append("-"); continue
        rho, p = spearmanr(x[m], y[m]); cells.append(f"{rho:+.2f} (p={p:.3f}, n={m.sum()})")
    P(f"| {lab} | " + " | ".join(cells) + " |")
P("\n## Table 4. Medians of mechanism quantities by group\n")
mq = [("cov_vol", "coverage vol"), ("stk_cell_frac", "stacked frac"), ("ext_scale", "s_ext"), ("raw_ratio", "raw/GT"), ("lidar_len_over_gt", "L fused/GT"), ("lidar_h_over_gt", "h fused/GT"),
      ("raw_h_ratio", "mesh h/GT h (raw)"), ("raw_L_ratio", "mesh L/GT L (raw)"), ("mesh_solidity_ratio", "solidity mesh/GT"), ("fill_ratio", "box-fill mesh/GT"), ("clip_frac_sup", "clip frac"), ("icp_rot_deg", "ICP rot deg"),
      ("mask_px", "mask px"), ("vis_over_amodal", "vis/amodal")]
P("| group | n | " + " | ".join(l for _, l in mq) + " |")
P("|---|---|" + "---|" * len(mq))
for nm in ("all", "rigid", "soft/topping", "stacked >=10%", "not stacked", "rigid, not stacked", "rigid, not stacked, kind!=pile", "size small <15 mL", "size medium 15-60", "size large >=60"):
    rs = groups[nm]
    P(f"| {nm} | {len(rs)} | " + " | ".join(f"{np.nanmedian([r.get(k, np.nan) if r.get(k) is not None else np.nan for r in rs]):.2f}" for k, _ in mq) + " |")
# per kind table
P("\n## Table 5. By GT shape kind (rigid + soft)\n")
P("| kind | n | " + " | ".join(c for c, _ in cols) + " | gt hm env / gt solid (median) |")
P("|---|---|" + "---|" * (len(cols) + 1))
for kd in sorted({r["kind"] or "none" for r in ok}):
    rs = [r for r in ok if (r["kind"] or "none") == kd]
    P(f"| {kd} | {len(rs)} | " + " | ".join(stat(rs, k) for _, k in cols) + f" | {np.nanmedian([g(r,'gt_env_ml')/r['gt_ml'] for r in rs]):.2f} |")

# ---- decomposition raw/GT = (mesh OBB box / GT OBB box) x (mesh box-fill / GT box-fill)
for r in ok:
    r["box_ratio"] = r["raw_ml"] / r["gt_ml"] / r["fill_ratio"] if False else (g(r, "med_raw_ml") / r["gt_ml"]) / r["fill_ratio"]
P("\n## Table 6. Where the volume goes: raw pm volume / GT = (mesh box / GT box) x (mesh box-fill / GT box-fill)\n")
P("Box = h x L1 x L2 along the GT principal axes (2-98 pct / 0.96 for GT, ptp for the mesh). raw pm scale, per-item median over views.\n")
P("| group | n | raw/GT | box ratio (extents) | fill ratio (shape) | mesh solid / own hull | GT solid / GT hull |")
P("|---|---|---|---|---|---|---|")
for nm in ("all", "rigid", "soft/topping", "stacked >=10%", "not stacked", "rigid, not stacked", "rigid, not stacked, kind!=pile", "rigid, stacked", "soft, not stacked"):
    rs = groups[nm]
    P(f"| {nm} | {len(rs)} | {np.nanmedian([r['raw_ratio'] for r in rs]):.2f} | {np.nanmedian([r['box_ratio'] for r in rs]):.2f} | {np.nanmedian([r['fill_ratio'] for r in rs]):.2f} | "
      f"{np.nanmedian([g(r, 'med_mesh_solidity') for r in rs]):.2f} | {np.nanmedian([r['gt_ml'] / g(r, 'gt_hull_ml') for r in rs]):.2f} |")
# ---- mesh-volume measurement
import os
if len(sys.argv) > 6 and os.path.isdir(sys.argv[6]):
    mvd = sys.argv[6]
    mv = [x for q in sorted(glob.glob(f"{mvd}/mv_[0-9].json")) for x in json.load(open(q))]
    V = {}
    for x in mv:
        sc, it_, _ = x["view"].split("__"); V.setdefault((sc, int(it_[1:])), []).append(x)
    ms = [("loc", "loc (pitch ext/160, the reported volume)"), ("p1", "fill @ 1 mm"), ("p15", "fill @ 1.5 mm (fusion grid)"), ("p3", "fill @ 3 mm"), ("close", "loc after closing"), ("conv", "convex hull"), ("signed", "trimesh signed volume")]
    P("\n## Table 7. How the SAM 3D mesh volume is measured (same pm meshes, scale applied; per-item median over views)\n")
    P(f"{len(mv)} meshes. Watertight after merge: {100 * np.mean([x['wt'] for x in mv]):.0f} %; connected components median {np.median([x['ncomp'] for x in mv]):.0f} (SAM 3D meshes carry inner shells). "
      "A fixed-pitch voxel fill counts every boundary voxel, so it grows with pitch (about +A*pitch/2): it is an upper bound on the mesh volume, loc is the tightest.\n")
    P("| measure | median ratio to loc | raw signed % vs GT (median / APE) all | rigid | soft/topping |")
    P("|---|---|---|---|---|")
    for m, lab in ms:
        cells = []
        for rs in (ok, groups["rigid"], groups["soft/topping"]):
            e = [100 * (np.median([x[m] for x in V[(r["scene"], r["item"])]]) / r["gt_ml"] - 1) for r in rs if (r["scene"], r["item"]) in V]
            cells.append(f"{np.median(e):+.1f} / {np.median(abs(np.array(e))):.1f}")
        rt = [np.median([x[m] / x["loc"] for x in V[(r["scene"], r["item"])]]) for r in ok if (r["scene"], r["item"]) in V]
        P(f"| {lab} | {np.median(rt):.3f} | " + " | ".join(cells) + " |")
    realf = f"{mvd}/mv_real.json"
    if os.path.exists(realf):
        rv = json.load(open(realf)); truth = {"kiwi": 90.5, "sweet_potato": 252.0}
        P("\nReal-scan meshes (data/sam3d_real_more, 12 views each), same measures, vs measured volume (kiwi 90.5 mL, sweet potato 252 mL):\n")
        P("| item-scan | truth | loc | fill@1mm | fill@1.5mm | fill@3mm | convex hull | components |")
        P("|---|---|---|---|---|---|---|---|")
        for key in sorted({x["view"].rsplit("__f", 1)[0] for x in rv}):
            v = [x for x in rv if x["view"].startswith(key + "__f")]
            tr = truth["kiwi" if key.endswith("kiwi") else "sweet_potato"]
            P(f"| {key.replace('_scan__', ' ')} | {tr} | " + " | ".join(f"{np.median([x[m] for x in v]):.0f} ({100 * (np.median([x[m] for x in v]) / tr - 1):+.0f}%)" for m in ("loc", "p1", "p15", "p3", "conv"))
              + f" | {np.median([x['ncomp'] for x in v]):.0f} |")
    P("\nGT convex hull / GT solid volume (median): %.2f; SAM 3D convex hull / GT solid volume (median over items): %.2f" % (
        np.median([g(r, "gt_hull_ml") / r["gt_ml"] for r in ok]), np.median([np.median([x["conv"] for x in V[(r["scene"], r["item"])]]) / r["gt_ml"] for r in ok if (r["scene"], r["item"]) in V])))
# ---- real-scan look-alikes
P("\n## Table 8. Do the 4 real items resemble synth isolated rigid items?\n")
P("Real: kiwi 90.5 mL and sweet potato 252 mL, single compact solids, clear of other food, 200-300 LiDAR frames. combine_more signed % per item-scan (kiwi213105, sweet potato 213105, kiwi 212836, sweet potato 212836): "
  "a pm/ext median -11.2 / +2.2 / +8.6 / -4.0 (MAPE 6.5, bias -1.1); d SDF fusion -2.6 / +0.1 / +13.5 / +0.1; f hull x hm +7.9 / +6.0 / +4.7 / +1.6; h +2.7 / +3.0 / +9.1 / +0.8 (MAPE 3.9); pm raw +59.7 / -12.0 / +51.8 / +23.3.\n")
likes = {"rigid, not stacked": groups["rigid, not stacked"],
         "rigid, not stacked, kind single/piece": [r for r in groups["rigid, not stacked"] if r["kind"] in ("single", "piece")],
         "rigid, not stacked, GT >= 60 mL": [r for r in groups["rigid, not stacked"] if r["gt_ml"] >= 60],
         "rigid, not stacked, kind single/piece, GT >= 60 mL": [r for r in groups["rigid, not stacked"] if r["kind"] in ("single", "piece") and r["gt_ml"] >= 60],
         "rigid, not stacked, GT 60-300 mL, coverage vol >= 0.9": [r for r in groups["rigid, not stacked"] if 60 <= r["gt_ml"] <= 300 and r["cov_vol"] >= 0.9]}
P("| synth subset | n | raw | a pm/ext | gt2 (GT extents) | pm @ GT hull | d sdf | f hull x hm | h | median coverage | median s_ext |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for nm, rs in likes.items():
    if rs:
        P(f"| {nm} | {len(rs)} | " + " | ".join(stat(rs, k) for k in ("e_raw", "e_ext", "e_gt2", "e_gthull", "e_d", "e_f", "e_h")) + f" | {np.nanmedian([r['cov_vol'] for r in rs]):.2f} | {np.nanmedian([r['ext_scale'] for r in rs]):.2f} |")
P("\nItems in the strict look-alike set (GT >= 60 mL, single/piece, rigid, unstacked): " + ", ".join(f"{r['name']} {r['gt_ml']:.0f} mL ({r['e_ext']:+.0f}%)" for r in likes["rigid, not stacked, kind single/piece, GT >= 60 mL"]))


P("\n## Table 9. Extra checks\n")
nv = sum(r["n_views"] for r in ok); nok = sum(r["n_sam_ok"] for r in ok)
P(f"- Views with SAM 3D output that survived the eval (ICP onto the fused points did not fail): {nok} of {nv} ({100 * nok / nv:.0f} %). A failed ICP drops the view in the original eval too (same code path, reproduced exactly).")
# per-axis mesh/GT ratios (raw pm scale): h, L1 from the rows, L2 recovered from s_gt3
for r in ok:
    ax2 = []
    for v in r.get("views", []):
        try:
            ax2.append(1 / (v["s_gt3"] ** 3 * v["raw_L_ratio"] * v["raw_h_ratio"]))
        except Exception:
            pass
    r["raw_L2_ratio"] = float(np.median(ax2)) if ax2 else np.nan
P("\nRaw pm mesh / GT extent along each GT box axis (median over items): h, L1 (long), L2 (short)\n")
P("| group | n | h | L1 | L2 |")
P("|---|---|---|---|---|")
for nm in ("all", "rigid", "soft/topping", "stacked >=10%", "not stacked", "rigid, not stacked"):
    rs = groups[nm]
    P(f"| {nm} | {len(rs)} | {np.nanmedian([r['raw_h_ratio'] for r in rs]):.2f} | {np.nanmedian([r['raw_L_ratio'] for r in rs]):.2f} | {np.nanmedian([r['raw_L2_ratio'] for r in rs]):.2f} |")
# H4: low-visibility masks
lo_ = [r for r in ok if np.isfinite(r["vis_over_amodal"]) and r["vis_over_amodal"] < 0.6]
hi_ = [r for r in ok if np.isfinite(r["vis_over_amodal"]) and r["vis_over_amodal"] >= 0.9]
P(f"\nH4 mask visibility: items with visible/amodal < 0.6: n={len(lo_)}, ext {stat(lo_, 'e_ext')}, raw {stat(lo_, 'e_raw')}, gt2 {stat(lo_, 'e_gt2')}, box-fill ratio {np.nanmedian([r['fill_ratio'] for r in lo_]):.2f}; "
  f">= 0.9: n={len(hi_)}, ext {stat(hi_, 'e_ext')}, raw {stat(hi_, 'e_raw')}, gt2 {stat(hi_, 'e_gt2')}, box-fill ratio {np.nanmedian([r['fill_ratio'] for r in hi_]):.2f}.")
st_ = groups["stacked >=10%"]
x = np.array([r["vis_over_amodal"] for r in st_], float); y = np.array([r["e_ext"] for r in st_], float); m_ = np.isfinite(x)
P(f"Within stacked items, Spearman(error, visible/amodal) = {spearmanr(x[m_], y[m_])[0]:+.2f} (p={spearmanr(x[m_], y[m_])[1]:.3f}, n={m_.sum()}).")
# H5: why f fails on synth
hf = [(r["fusion"].get("hull_f10_ml") or np.nan) / r["gt_ml"] for r in ok if r.get("fusion")]
hm = [(r["fusion"].get("heightmap_lidar_ml") or np.nan) / r["gt_ml"] for r in ok if r.get("fusion")]
P(f"- Fusion variants: visual hull_f10 / GT median {np.nanmedian(hf):.2f} (real scans use 207-292 frames, synth 24 frames / 12 views per item, hull stays loose); plain LiDAR height map / GT median {np.nanmedian(hm):.2f}; "
  f"valid frames per item median {np.median([r['fusion'].get('n_valid_fr', np.nan) for r in ok if r.get('fusion')]):.0f}.")

# reproduction vs rows_A
rep = [(r["med_ext_ml"], A[(r["scene"], r["item"])]["ext_ml"]) for r in ok if (r["scene"], r["item"]) in A and np.isfinite(g(A[(r["scene"], r["item"])], "ext_ml"))]
if rep:
    d = np.array([a / b - 1 for a, b in rep])
    P(f"\nReproduction check vs rows_A ext_ml: {len(rep)} items, median |diff| {100 * np.median(abs(d)):.2f}%, max {100 * abs(d).max():.2f}%.")
Path(out).write_text("\n".join(L) + "\n")
print("\n".join(L))
json.dump(ok, open(Path(out).with_suffix(".rows.json"), "w"), default=float)
