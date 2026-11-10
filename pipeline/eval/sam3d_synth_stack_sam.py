"""SAM 3D as a prior for the stacked (hidden-under-a-neighbour) cells of an item, vs the simple p10 height fill (condition G poses).

    python -m eval.sam3d_synth_stack_sam run SPLIT [--shard k n] [--scenes s ...]      (Slurm) -> $OUT/<split>/<scene>.json
    python -m eval.sam3d_synth_stack_sam report [OUT_MD]                               (CPU) train-tuned C, tables appended to OUT_MD

Per item (auto-carve gate on): visible footprint cells Fh (2 mm), convex hull, stacked cells S = hull cells without an item point where
another food item's fused points lie above the support (the amodal `old_p10` rule of sam3d_synth_stack_oracle, non-GT). hf = p10 of the
visible cell heights.
  base  auto carve k=1.0 (reproduces result.json)
  p10   carve with a point at hf in every S cell (the p10 fill; reproduces the oracle's `old_p10`)
  A     base + sum over S of the SAM 3D mesh thickness (top - bottom of the registered mesh, support-relative, clipped >= 0) where SAM covers
        the cell; where SAM is missing the p10 fill (carve increment over base)
  B     p10 + sum over S of max(0, SAM thickness - hf)  (per-cell max of the A and p10 contributions)
  C     p10 if sf < tau else A (tau and direction picked on train), sf = |S| / hull cells
SAM mesh = the item's median-volume view of up to 6 even views, registered exactly as sam3d_synth_eval (extent scale, ICP to the fused item
points) but with the G (GT) camera poses of the frame, so it lives in the G root's world. Hidden-point distance is the mean distance of the
GT hidden points (gt/underside.npz) to the surface of the height-field reconstruction (visible cells to the table + S cells as in each variant);
the carve itself has no surface, so `env` (visible cells only) stands in for the baseline.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay, cKDTree

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
DATA = P / "data"
GT_ROOT = {"val": DATA / "sam3d_synth_v3_drift/G", "test": DATA / "sam3d_synth_v3_drift/G", "train": DATA / "sam3d_synth_v3_drift_train/G"}
SAM_ROOT = {"val": DATA / "sam3d_synth_v3", "test": DATA / "sam3d_synth_v3", "train": DATA / "sam3d_synth_v3_stack_train"}
SYNTH = DATA / "synth/nvpilot_v3"
OUT = DATA / "sam3d_synth_v3_stack_sam_B2"        # carve code = repoB2 (12 mm auto gate)
SOFT = DATA / "sam3d_synth_v3/soft_items.json"
CELL, MAXV = 0.002, 6
food = lambda a: (np.asarray(a) > 0) & (np.asarray(a) < 252)                              # noqa: E731


def scenes_of(split):
    """scenes of `split` that have a G scan and SAM views."""
    sp = {q.name for q in (SYNTH / split / "scans").iterdir()}
    return sorted(s for s in sp if (GT_ROOT[split] / "scans" / s / "lift.npz").exists() and any((SAM_ROOT[split] / "views").glob(f"{s}__*")))


def run_scene(sc, split):
    from analyze_real import icp
    from baseline import baseline_row
    from common import Frame, Item
    import open3d as o3d
    import trimesh
    from pipeline.eval.hybrid_shape import raster
    from eval.sam3d_synth_eval import hf_points, hs_grid
    from eval.sam3d_synth_prep import gt_support
    from foodscan.loader import Scan
    from foodscan.volume import Plane, auto_carve, carve_item_volume, carve_margin, depth_noise_sigma, depth_views, make_owner

    root, sam_root = GT_ROOT[split], SAM_ROOT[split]
    sd, cl = SYNTH / split / "scans" / sc, root / "scans" / sc
    res = json.loads((cl / "result.json").read_text()); lz = np.load(cl / "lift.npz")
    gtj = json.loads((sd / "gt.json").read_text()); gt = {int(g["id"]): g for g in gtj["items"]}
    A_ = np.array(gtj["world_to_arkit"]); RA, tA = A_[:3, :3], A_[:3, 3]
    und = np.load(sd / "gt/underside.npz")
    pl = Plane(np.array(res["plane_normal"]), res["plane_d"]); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    sup = gt_support(sd, pl, (R, t)); ub, vb = pl.basis()
    xyz, lab = lz["xyz"], lz["lift_label"].astype(int)
    fl = np.where(lab >= 252, 0, lab)
    scan = Scan(cl, poses="arkit"); Tcw = {f.index: f.T_cw for f in scan.frames}
    views = depth_views(scan, stride=1, min_conf=1)
    sigma = depth_noise_sigma(views, pl); margin = carve_margin(sigma, 1.0, 1.0)
    ck = lambda Pt: [tuple(k) for k in np.floor(np.c_[Pt @ ub, Pt @ vb] / CELL).astype(int)]  # noqa: E731
    cell_of = lambda k: (np.array(k) + .5) * CELL                                          # noqa: E731
    ha = pl.height(xyz) - sup.height_at(xyz); af = {}
    for k, h, l in zip(ck(xyz), ha, lab):
        if h > 0.001:
            af.setdefault(k, []).append((h, l))
    owner0 = make_owner(xyz, fl)
    rows = []
    for it in res["items"]:
        i = it["id"]; g = gt.get(i)
        if g is None:
            continue
        ip = sup.points_above(xyz[lab == i], 0.001)
        pi = Plane(pl.normal, pl.d - float(np.median(sup.height_at(ip))))
        use, _ = auto_carve(views, sigma, ip.mean(0), pi)
        row = dict(scene=sc, split=split, id=i, name=it["name"], gt_ml=float(g["volume_ml"]), off_container=bool(g["off_container"]),
                   used=bool(use), res_auto_ml=it["auto"]["1.0"]["ml"], env_ml=it["volume_envelope_ml"])
        hid = (und[f"hidden_{i}"].astype(float) @ RA.T + tA - t) @ R
        Fh = {}
        for k, h in zip(ck(ip), pl.height(ip) - sup.height_at(ip)):
            Fh[k] = max(Fh.get(k, -9), h)
        S, n_in = [], 0
        if len(Fh) >= 3:
            ks = list(Fh); hv = np.array([Fh[k] for k in ks]); C = np.array([cell_of(k) for k in ks])
            try:
                dl = Delaunay(C)
            except Exception:                                                               # noqa: BLE001  collinear footprint
                dl = None
            if dl is not None:
                lo, hi = np.floor(C.min(0) / CELL).astype(int), np.floor(C.max(0) / CELL).astype(int)
                cand = [(a, b) for a in range(lo[0], hi[0] + 1) for b in range(lo[1], hi[1] + 1) if (a, b) not in Fh]
                if cand:
                    ins = dl.find_simplex(np.array([cell_of(k) for k in cand])) >= 0
                    n_in = int(ins.sum())
                    S = [k for k, s in zip(cand, ins) if s and any(food([l])[0] and l != i for _, l in af.get(k, []))]
            hf = float(np.percentile(hv, 10))
        row["n_vis"], row["n_S"] = len(Fh), len(S)
        row["n_hull"] = len(Fh) + n_in; row["sf"] = len(S) / max(row["n_hull"], 1)
        if not use:
            row.update({v: row["env_ml"] for v in ("base", "p10", "A", "B")}); rows.append(row); print(sc, i, "gate off", flush=True); continue

        def carve(cells):
            Pt = [(cell_of(k)[0] * ub + cell_of(k)[1] * vb - pl.d * pl.normal) for k in cells]
            Pt = [p + (float(sup.height_at(p[None])[0]) + hf) * pl.normal for p in Pt]
            if not Pt:
                owner = owner0; Q = ip
            else:
                owner = make_owner(np.vstack([xyz, Pt]), np.r_[fl, np.full(len(Pt), i)]); Q = np.vstack([ip, Pt])
            return float(carve_item_volume(Q[pi.height(Q) > 0.001], pi, views, owner, i, margin=margin)[0])

        row["base"] = carve([])
        if not S:
            row.update({v: row["base"] for v in ("p10", "A", "B")}); row["n_sam_cells"] = 0
        else:
            row["p10"] = carve(S)
            # ---- SAM 3D mesh of the item, G poses, registered like sam3d_synth_eval
            hs_med = float(np.median(sup.height_at(ip)))
            Pit = ip[(ip @ pl.normal + pl.d - hs_med) > 0.002]
            if len(Pit) >= 50:
                Pit = Pit[np.linalg.norm(Pit - np.median(Pit, 0), axis=1) < 0.15]
            item = Item(sc, f"i{i}", row["gt_ml"], None, pl.normal, pl.d - hs_med, Pit)
            vfs = sorted((sam_root / "views").glob(f"{sc}__i{i}__f*.npz"))
            vfs = [vfs[k] for k in sorted({int(round(x)) for x in np.linspace(0, len(vfs) - 1, MAXV)})] if len(vfs) > MAXV else vfs
            per = []
            for vf in vfs:
                if not (sam_root / "sam3d_out" / f"{vf.stem}__pm.npz").exists() or len(Pit) < 50:
                    continue
                f = Frame(vf.stem.split("__f")[-1], vf, sam_root / "sam3d_out")
                f.item = item
                if int(f.id) not in Tcw:
                    continue
                f.d["T_cw"] = Tcw[int(f.id)]                                                  # G (GT) pose in place of the view's stored one
                try:
                    s = f.sam("pm"); b = baseline_row(f, item, "pm"); Vm = s.mesh.vertices
                    Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
                    Qw = f.sam_to_world(Qs, s, b["conv"]); c = Qw.mean(0)
                    Vw = (f.sam_to_world(Vm, s, b["conv"]) - c) * b["ext_scale_rel"] + c
                    _, Ri, ti, resid = icp((Qw - c) * b["ext_scale_rel"] + c, None, Pit, pl.normal, pl.d - hs_med)
                    per.append((b["extent_matched"], Vw @ Ri.T + ti, s.mesh.faces, resid))
                except Exception as e:                                                       # noqa: BLE001
                    print("view fail", vf.stem, repr(e), flush=True)
            row["n_sam_views"] = len(per)
            cs = np.array([k for k in S]); thick = {}; sbot = {}; stop = {}
            if per:
                med = np.median([p[0] for p in per]); _, Va, Fc, resid = min(per, key=lambda p: abs(p[0] - med)); row["icp_resid_mm"] = float(resid * 1e3)
                Vt = np.c_[Va @ ub, Va @ vb, Va @ pl.normal + pl.d]
                lo2 = np.floor(Vt[:, :2].min(0) / CELL) * CELL - 0.01
                sh2 = tuple(np.ceil((Vt[:, :2].max(0) + 0.01 - lo2) / CELL).astype(int))
                sm = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(Vt), o3d.utility.Vector3iVector(Fc.astype(np.int32)))
                st, sb = raster(sm, lo2, sh2, CELL); hs2 = hs_grid(sup, pl, lo2, sh2); st, sb = st - hs2, sb - hs2
                o = np.round(lo2 / CELL).astype(int)
                for k in S:
                    a, b_ = k[0] - o[0], k[1] - o[1]
                    if 0 <= a < sh2[0] and 0 <= b_ < sh2[1] and np.isfinite(st[a, b_]) and np.isfinite(sb[a, b_]):
                        tp = max(float(st[a, b_]), 0.0); bt = min(max(float(sb[a, b_]), 0.0), tp)
                        thick[k], stop[k], sbot[k] = tp - bt, tp, bt
            row["n_sam_cells"] = len(thick)
            missing = [k for k in S if k not in thick]
            c2 = CELL * CELL * 1e6
            row["A"] = row["base"] + sum(thick.values()) * c2 + ((carve(missing) - row["base"]) if missing else 0.0)
            row["B"] = row["p10"] + sum(max(0.0, v - hf) for v in thick.values()) * c2
            row["sam_thick_ml"] = sum(thick.values()) * c2; row["fill_p10_ml"] = len(S) * hf * c2
            # ---- hidden-point distance of the height-field reconstructions
            if len(hid) >= 10:
                allk = list(Fh) + S; ij = np.array(allk); o0 = ij.min(0) - 3; shp = tuple(ij.max(0) - o0 + 4)
                lo0 = o0 * CELL; hs0 = hs_grid(sup, pl, lo0, shp)
                def surf(kind):
                    top = np.full(shp, np.nan); bot = np.zeros(shp)
                    for k, h in Fh.items():
                        top[k[0] - o0[0], k[1] - o0[1]] = h
                    if kind != "env":
                        for k in S:
                            a, b_ = k[0] - o0[0], k[1] - o0[1]
                            tp_, bt_ = hf, 0.0
                            if kind in ("A", "B") and k in thick and (kind == "A" or thick[k] > hf):
                                tp_, bt_ = stop[k], sbot[k]
                            top[a, b_], bot[a, b_] = tp_, bt_
                    return hf_points(top, bot, np.isfinite(top), lo0, pl, hs0)
                for kind in ("env", "p10", "A", "B"):
                    d = cKDTree(surf(kind)).query(hid)[0] * 1e3
                    row[f"hid_{kind}"] = float(d.mean()); row[f"hidmed_{kind}"] = float(np.median(d))
        rows.append(row)
        print(sc, i, round(row["gt_ml"], 1), {v: round(row[v], 1) for v in ("base", "p10", "A", "B")}, row["n_S"], row.get("n_sam_cells"), flush=True)
    return rows


# ------------------------------------------------------------------ report
def load(split):
    return [r for q in sorted((OUT / split).glob("s*.json")) for r in json.loads(q.read_text()) if r["gt_ml"] > 1 and not r["off_container"]]


def stats(sel, key):
    gt = np.array([r["gt_ml"] for r in sel]); s = 100 * (np.array([key(r) for r in sel]) / gt - 1)
    return np.median(abs(s)), np.mean(abs(s)), np.mean(s), np.median(s)


def choose_tau(rows):
    """train: C = A if (sf > tau) == dir else p10; grid tau in 0..0.6 step .025, both directions; lowest median APE, tie mean APE."""
    best = None
    for d in (True, False):
        for tau in np.arange(0, 0.625, 0.025):
            m, a, _, _ = stats(rows, lambda r: r["A"] if (r["sf"] > tau) == d else r["p10"])
            if best is None or (round(m, 2), a) < (round(best[0], 2), best[1]):
                best = (m, a, tau, d)
    return best


def pick_gate(rows, key):
    """train: fill applied only if sf >= t (else baseline); t in 0..0.5 step .025 minimising median APE of key(r) (tie: mean)."""
    best = None
    for t in np.arange(0, 0.525, 0.025):
        m, a, _, _ = stats(rows, lambda r: key(r) if r["sf"] >= t else r["base"])
        if best is None or (round(m, 2), a) < (round(best[0], 2), best[1]):
            best = (m, a, float(t))
    return best


def report(md):
    from eval.sam3d_synth_stack_oracle import LEAFY as LF
    soft = json.loads(SOFT.read_text())
    tr, ev = load("train"), load("val") + load("test")
    for r in tr + ev:
        r["soft"] = bool(soft.get(f"{r['scene']}:{r['id']}", {}).get("soft", False)); r["leafy"] = any(w in r["name"].lower() for w in LF)
    m, a, tau, d = choose_tau(tr)
    base_k = {"p10": lambda r: r["p10"], "A": lambda r: r["A"], "B": lambda r: r["B"], "C": lambda r: r["A"] if (r["sf"] > tau) == d else r["p10"]}
    gate = {k: pick_gate(tr, f) for k, f in base_k.items()}
    json.dump({k: v[2] for k, v in gate.items()}, open(OUT / "gates.json", "w"))
    gk = {k: (lambda r, k=k: base_k[k](r) if r["sf"] >= gate[k][2] else r["base"]) for k in base_k}
    names = {"p10": "p10 fill", "A": "A SAM stacked", "B": "B max(A, p10)", "C": "C selection"}
    cols = [("baseline auto (k=1.0, B2 gate)", lambda r: r["base"])] + [(names[k], f) for k, f in base_k.items()] + \
           [(f"{names[k]}, gated sf>={gate[k][2]:.3f}", gk[k]) for k in base_k]
    L = ["", "## SAM 3D stacked prior", "",
         "Code: pipeline/eval/sam3d_synth_stack_sam.py (+ .sbatch), carve code = repoB2 (12 mm auto gate). Condition G poses; val+test report; every threshold chosen on train only "
         f"({len(tr)} train items; SAM 3D was run on train views for this experiment).",
         "Stacked cells S: hull cells of the item's visible footprint with no item point where another food item's fused points lie above the support (non-GT, the `p10 fill` rule); "
         "sf = |S| / hull cells.",
         "A = auto carve + SAM 3D mesh thickness (registered mesh top - bottom, support-relative) in the S cells, p10 fill where SAM has no ray hit; "
         "B = p10 fill + per-cell max(0, SAM thickness - p10 height) over S; C = A if sf "
         f"{'>' if d else '<='} {tau:.3f} else p10 fill (rule and tau from train: median APE {m:.1f} / mean {a:.1f}). "
         "`gated` rows apply the variant only when sf >= t (else the baseline volume), t per variant from train: "
         + ", ".join(f"{k} {gate[k][2]:.3f}" for k in gate) + ".",
         "SAM mesh: the item's median-volume view of up to 6 even views, extent-scaled and ICP-registered to the fused item points (sam3d_synth_eval), with the frame's GT camera pose.", ""]
    for title, f in (("all", lambda r: True), ("soft", lambda r: r["soft"]), ("rigid", lambda r: not r["soft"]),
                     ("all, leafy greens excluded", lambda r: not r["leafy"]), ("soft, leafy excluded", lambda r: r["soft"] and not r["leafy"]),
                     ("rigid, leafy excluded", lambda r: not r["soft"] and not r["leafy"])):
        sel = [r for r in ev if f(r)]
        L += [f"### {title} (n={len(sel)})", "", "| variant | median APE % | mean APE % | signed bias % (mean / median) |", "|---|---|---|---|"]
        for nm, k in cols:
            m_, a_, sb, sm = stats(sel, k); L.append(f"| {nm} | {m_:.1f} | {a_:.1f} | {sb:+.1f} / {sm:+.1f} |")
        L.append("")
    sel = [r for r in ev if "hid_p10" in r]
    L += [f"### hidden-point distance (mm), items with S non-empty and hidden GT points (n={len(sel)})", "",
          "| reconstruction | mean of item means | median of item means | item-median of per-point medians |", "|---|---|---|---|"]
    for kk, nm in (("env", "visible cells only (stand-in for the carve baseline)"), ("p10", "p10 fill"), ("A", "A"), ("B", "B")):
        v = np.array([r[f"hid_{kk}"] for r in sel]); L.append(f"| {nm} | {v.mean():.2f} | {np.median(v):.2f} | {np.median([r[f'hidmed_{kk}'] for r in sel]):.2f} |")
    nS = [r for r in ev if r["used"]]
    L += ["", f"Items with the carve gate on: {len(nS)} of {len(ev)}; with S non-empty: {sum(r['n_S'] > 0 for r in nS)}; with SAM covering at least one S cell: {sum(r.get('n_sam_cells', 0) > 0 for r in nS)}; "
          f"S cells {sum(r['n_S'] for r in nS)}, of which SAM-covered {sum(r.get('n_sam_cells', 0) for r in nS)}.",
          f"Summed over those items: p10 fill volume over S {sum(r.get('fill_p10_ml', 0) for r in nS):.0f} mL vs SAM thickness over S {sum(r.get('sam_thick_ml', 0) for r in nS):.0f} mL.", ""]
    lo = [r for r in nS if r["sf"] < 0.10]
    L += [f"### volume added on weakly stacked items (sf < 0.10; n={len(lo)} of {len(nS)} gate-on items; base total {sum(r['base'] for r in lo):.0f} mL)", "",
          "| variant | total added (mL) | added as % of base total | median per-item change % | items changed (> 0.5 mL) |", "|---|---|---|---|---|"]
    for nm, k in cols[1:]:
        dv = np.array([k(r) - r["base"] for r in lo]); bs = np.array([r["base"] for r in lo])
        L.append(f"| {nm} | {dv.sum():+.1f} | {100 * dv.sum() / bs.sum():+.2f} | {np.median(100 * dv / bs):+.2f} | {int((abs(dv) > 0.5).sum())} |")
    L.append("")
    Path(md).write_text("\n".join(L) + "\n")
    print("\n".join(L))


def mf3d(root=DATA / "metafood3d/e2e_scans"):
    """MF3D scans (one item per scan): where would the gate (sf >= p10-gate t from gates.json) fire? Counts S from the lift cloud; no GT."""
    from foodscan.volume import fit_support_plane_info
    t = json.loads((OUT / "gates.json").read_text())
    n, fired, rows = 0, {k: 0 for k in t}, []
    for var in ("top1", "orbit"):
        for sc in sorted((root / var).iterdir()):
            if not (sc / "lift.npz").exists():
                continue
            z = np.load(sc / "lift.npz"); xyz, lab = z["xyz"], z["lift_label"].astype(int)
            pl, _ = fit_support_plane_info(xyz[np.isin(lab, [0, 253])], up_hint=np.array([0, 0, 1.0]))
            ub, vb = pl.basis(); ck = lambda Pt: [tuple(k) for k in np.floor(np.c_[Pt @ ub, Pt @ vb] / CELL).astype(int)]  # noqa: E731
            h = pl.height(xyz); other = {}
            for l in np.unique(lab[food(lab)]):
                Fh = set(ck(xyz[(lab == l) & (h > 0.001)]))
                if len(Fh) < 3:
                    continue
                C = np.array([(np.array(k) + .5) * CELL for k in Fh])
                try:
                    dl = Delaunay(C)
                except Exception:                                                               # noqa: BLE001
                    continue
                lo_, hi_ = np.floor(C.min(0) / CELL).astype(int), np.floor(C.max(0) / CELL).astype(int)
                cand = [(a, b) for a in range(lo_[0], hi_[0] + 1) for b in range(lo_[1], hi_[1] + 1) if (a, b) not in Fh]
                nbk = set(ck(xyz[food(lab) & (lab != l) & (h > 0.001)]))
                inside = dl.find_simplex(np.array([(np.array(k) + .5) * CELL for k in cand])) >= 0 if cand else []
                S = [k for k, i in zip(cand, inside) if i and k in nbk]
                sf = len(S) / max(len(Fh) + int(np.sum(inside)), 1)
                rows.append(dict(scan=sc.name, variant=var, label=int(l), n_S=len(S), sf=sf))
                n += 1
                for k in t:
                    fired[k] += sf >= t[k] and len(S) > 0
    print(json.dumps(dict(items=n, fired=fired, max_sf=max([r["sf"] for r in rows], default=0), n_with_S=sum(r["n_S"] > 0 for r in rows), gates=t)))
    (OUT / "mf3d_gate.json").write_text(json.dumps(dict(items=n, fired=fired, gates=t, rows=rows)))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("split"); r.add_argument("--shard", type=int, nargs=2, default=[0, 1]); r.add_argument("--scenes", nargs="*")
    p = sub.add_parser("report"); p.add_argument("md", nargs="?", default="stack_oracle.md")
    sub.add_parser("mf3d")
    a = ap.parse_args()
    if a.cmd == "mf3d":
        return mf3d()
    if a.cmd == "report":
        return report(a.md)
    sys.path[:0] = [str(Path(__file__).resolve().parent / x) for x in ("sam3d_real", "sam3d_real/improve", "sam3d_test")]
    (OUT / a.split).mkdir(parents=True, exist_ok=True)
    for n, sc in enumerate(a.scenes or scenes_of(a.split)):
        if n % a.shard[1] != a.shard[0] or (OUT / a.split / f"{sc}.json").exists():
            continue
        (OUT / a.split / f"{sc}.json").write_text(json.dumps(run_scene(sc, a.split), default=float))


if __name__ == "__main__":
    main()
