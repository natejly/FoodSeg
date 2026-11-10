"""Headroom of stack / edge / cross-label repairs on the synthetic pilot (condition G = GT poses + GT 2D masks), auto volume estimator.

    python -m eval.sam3d_synth_stack_oracle run ROOT_G SYNTH_ROOT OUT [--shard k n]     (Slurm; writes OUT/<scene>.json)
    python -m eval.sam3d_synth_stack_oracle report OUT SOFT_JSON OUT_MD

Per item the lost GT height-map cells (2 mm cells of the item's GT top surface with no fused point labelled as the item; the
sam3d_synth_leakage / diag9 definition) are classified as stacked (another item's GT surface higher in the cell), edge sampling
(visible, returned, no fused point near the height) or cross-label (returned points near the height carry another food label).
The estimator is the --volume auto carve (carve_item_volume, margin = max(1 mm, sigma_hat), auto_carve gate), re-run on the item's
points plus the repair:
  stacked / edge / cross   oracle: GT top point of every lost cell of that class is added as an item point (cross also relabels the
                           mislabelled fused points of the cell, so the carve ownership test keeps the voxels);  all = union of the three
  amodal                   non-oracle: amodal footprint = convex hull of the item's visible footprint cells; hull cells without an item point
                           that hold another food item's fused points (observed neighbour above) get the item's lowest observed top height
                           (amodal_p10: its 10th percentile), i.e. the column is extended from that height down to the table.
Items whose auto gate is off use the envelope (not carvable) and are unchanged by every repair.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay

CELL = 0.002
food = lambda a: (np.asarray(a) > 0) & (np.asarray(a) < 252)                              # noqa: E731
VARIANTS = ("base", "stacked", "edge", "cross", "all", "amodal", "amodal_p10")


def run_scene(root, sdroot, sc, split, configs=None, oracle=True):
    from foodscan.labels import project
    from foodscan.loader import Scan
    from foodscan.volume import (Plane, auto_carve, carve_item_volume, carve_margin, depth_noise_sigma, depth_views, make_owner)
    from eval.sam3d_synth_prep import gt_support
    sd, cl = sdroot / split / "scans" / sc, root / "scans" / sc
    res = json.loads((cl / "result.json").read_text()); lz = np.load(cl / "lift.npz")
    gt = {int(g["id"]): g for g in json.loads((sd / "gt.json").read_text())["items"]}
    pl = Plane(np.array(res["plane_normal"]), res["plane_d"]); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    sup = gt_support(sd, pl, (R, t)); ub, vb = pl.basis()
    z = np.load(sd / "gt/points.npz"); X, L = (z["xyz"].astype(float) - t) @ R, z["label"].astype(int)
    xyz, lab = lz["xyz"], lz["lift_label"].astype(int)
    fl = np.where(lab >= 252, 0, lab)
    scan = Scan(cl, poses="arkit")
    clean = [np.fromfile(sd / "gt/depth_clean" / f"{f.index:06d}.f32", dtype="<f4").reshape(192, 256) for f in scan.frames]
    obs = [f.masked_depth(min_conf=1) for f in scan.frames]
    views = depth_views(scan, stride=1, min_conf=1)
    sigma = depth_noise_sigma(views, pl)
    margin = carve_margin(sigma, 1.0, 1.0)
    ck = lambda P: [tuple(k) for k in np.floor(np.c_[P @ ub, P @ vb] / CELL).astype(int)]  # noqa: E731

    H = pl.height(X) - sup.height_at(X); cellmax = {}
    for k, h, l in zip(ck(X), H, L):
        if 0 < l < 252:
            m = cellmax.setdefault(k, {}); m[l] = max(m.get(l, -9), h)
    ha = pl.height(xyz) - sup.height_at(xyz); af = {}                                      # fused points above the support, per cell
    for n, (k, h) in enumerate(zip(ck(xyz), ha)):
        if h > 0.001:
            af.setdefault(k, []).append((h, lab[n], n))
    owner0 = make_owner(xyz, fl)
    cell_of = lambda k: (np.array(k) + .5) * CELL                                          # noqa: E731  (u, v) of a cell centre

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

        def carve(extra, relabel=None, cells_relabel=()):
            """carve volume of ip + extra points, ownership tree with `extra` labelled i and the mislabelled points of cells_relabel -> i."""
            P = np.vstack([ip] + ([np.array(extra)] if len(extra) else []))
            if not len(extra) and not cells_relabel:
                owner = owner0
            else:
                lab2 = fl.copy()
                for k, h in cells_relabel:
                    for hh, l, n in af.get(k, []):
                        if food([l])[0] and l != i and abs(hh - h) < 0.01:
                            lab2[n] = i
                Q = np.vstack([xyz] + ([np.array(extra)] if len(extra) else [])); lq = np.r_[lab2, np.full(len(extra), i)]
                owner = make_owner(Q, lq)
            ipi = pi.height(P) > 0.001
            return float(carve_item_volume(P[ipi], pi, views, owner, i, margin=margin)[0])

        Gi = X[L == i]; hG = pl.height(Gi) - sup.height_at(Gi); top = {}
        for k, h, idx in zip(ck(Gi), hG, range(len(Gi))):
            if k not in top or h > top[k][0]:
                top[k] = (h, idx)
        tf = set(ck(sup.points_above(xyz[lab == i], 0.001)))
        miss = [(k, h, idx) for k, (h, idx) in top.items() if h > 0.001 and k not in tf]
        cls = {c: [] for c in ("stacked", "edge", "cross", "other")}
        if miss:
            P0 = Gi[[m[2] for m in miss]]
            sc_ = np.zeros(len(miss), bool); so_ = np.zeros(len(miss), bool)
            for fr, c, o in zip(scan.frames, clean, obs):
                u, v, zc = project(P0, fr.K_depth, fr.T_wc)
                ui, vi = np.floor(u + .5).astype(int), np.floor(v + .5).astype(int)
                ok = (zc > .05) & (ui >= 0) & (ui < 256) & (vi >= 0) & (vi < 192)
                uc, vc = np.clip(ui, 0, 255), np.clip(vi, 0, 191)
                sc_ |= ok & (np.abs(c[vc, uc] - zc) < .012)
                so_ |= ok & sc_ & (o[vc, uc] > 0) & (np.abs(o[vc, uc] - zc) < .012)
            for (k, h, idx), s_clean, s_obs in zip(miss, sc_, so_):
                stacked = any(l != i and hm > cellmax[k][i] + 0.001 for l, hm in cellmax[k].items())
                near = [l for hh, l, _ in af.get(k, []) if abs(hh - h) < .01]
                if stacked: c = "stacked"
                elif not s_clean: c = "other"
                elif s_obs and near and any(food([l])[0] and l != i for l in near): c = "cross"
                elif s_obs and not near: c = "edge"
                else: c = "other"
                cls[c].append((k, h, idx))
        row["lost_ml"] = {c: sum(h for _, h, _ in v) * CELL * CELL * 1e6 for c, v in cls.items()}
        row["lost_cells"] = {c: len(v) for c, v in cls.items()}
        # amodal (non-oracle): hull of the visible footprint cells
        am, am_p10, n_am, n_am_true = [], [], 0, 0
        Fh = {}
        for k, h in zip(ck(ip), pl.height(ip) - sup.height_at(ip)):
            Fh[k] = max(Fh.get(k, -9), h)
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
                    inside = dl.find_simplex(np.array([cell_of(k) for k in cand])) >= 0
                    stk_true = {k for k, _, _ in cls["stacked"]}
                    for k, ins in zip(cand, inside):
                        if ins and any(food([l])[0] and l != i for _, l, _ in af.get(k, [])):
                            n_am += 1; n_am_true += k in stk_true
                            p0 = cell_of(k)[0] * ub + cell_of(k)[1] * vb - pl.d * pl.normal
                            s = float(sup.height_at(p0[None])[0])
                            am.append((p0 + (s + hv.min()) * pl.normal)); am_p10.append(p0 + (s + np.percentile(hv, 10)) * pl.normal)
        if configs:    # iteration 2: precision-tuned amodal fill, configs = [dict(name, h='min'|'p10'|'p25', d=mm|None, t=frac, old=bool)]
            stk_true = {k for k, _, _ in cls["stacked"]}
            row["n_stacked_lost"] = len(stk_true)
            cands = []                                                                      # (cell, nb_above_visible_height?, any_nb, dist_mm)
            if len(Fh) >= 3:
                ks = list(Fh); hv = np.array([Fh[k] for k in ks]); C = np.array([cell_of(k) for k in ks])
                try:
                    dl = Delaunay(C)
                except Exception:                                                           # noqa: BLE001
                    dl = None
                if dl is not None:
                    from scipy.spatial import cKDTree
                    tv = cKDTree(C)
                    lo, hi = np.floor(C.min(0) / CELL).astype(int), np.floor(C.max(0) / CELL).astype(int)
                    cand = [(a_, b_) for a_ in range(lo[0], hi[0] + 1) for b_ in range(lo[1], hi[1] + 1) if (a_, b_) not in Fh]
                    if cand:
                        cc = np.array([cell_of(k) for k in cand]); inside = dl.find_simplex(cc) >= 0
                        dist = tv.query(cc)[0] * 1e3
                        n_hull = len(Fh) + int(inside.sum())
                        for k, ins, dd in zip(cand, inside, dist):
                            if not ins:
                                continue
                            nb = [(hh, l) for hh, l, _ in af.get(k, []) if food([l])[0] and l != i]
                            cands.append((k, nb, dd))
            row["cfg"] = {}
            for cf in configs:
                hf = {"min": hv.min(), "p10": np.percentile(hv, 10), "p25": np.percentile(hv, 25)}[cf["h"]] if len(Fh) >= 3 and cands else 0.0
                sel = []
                for k, nb, dd in cands:
                    if cf.get("old"):
                        ok = bool(nb)                                                       # earlier rule: any other-food point in the cell
                    else:                                                                   # (a): another item's observed point above the fill height
                        ok = any(hh > hf + 0.001 for hh, _ in nb)
                        ok = ok and (cf.get("d") is None or dd <= cf["d"])                  # (b)
                    if ok: sel.append(k)
                if not cf.get("old") and cf.get("t", 0) > 0:                                # (d) hull coverage gate: covered candidates / hull cells
                    cov = sum(any(hh > hf + 0.001 for hh, _ in nb) for _, nb, _ in cands) / max(len(Fh) + len(cands), 1)
                    if cov <= cf["t"]: sel = []
                pts_ = []
                for k in sel:
                    p0 = cell_of(k)[0] * ub + cell_of(k)[1] * vb - pl.d * pl.normal
                    pts_.append(p0 + (float(sup.height_at(p0[None])[0]) + hf) * pl.normal)
                r_ = dict(n=len(sel), tp=sum(k in stk_true for k in sel))
                r_["ml"] = (carve(pts_) if sel else carve([])) if use else row["env_ml"]
                row["cfg"][cf["name"]] = r_
            if not use:
                row["base"] = row["env_ml"]
            else:
                row["base"] = carve([])
            rows.append(row); print(sc, i, row["gt_ml"], round(row["base"], 1), {k: round(v["ml"], 1) for k, v in list(row["cfg"].items())[:3]}, flush=True)
            continue
        row["amodal_cells"], row["amodal_cells_true_stacked"] = n_am, n_am_true
        row["hull_cells_visible"] = len(Fh)
        if not use:
            row.update({v: row["env_ml"] for v in VARIANTS})
        else:
            add = lambda c: [Gi[idx] for _, _, idx in cls[c]]                                # noqa: E731
            row["base"] = carve([])
            row["stacked"] = carve(add("stacked")); row["edge"] = carve(add("edge"))
            row["cross"] = carve(add("cross"), cells_relabel=[(k, h) for k, h, _ in cls["cross"]])
            row["all"] = carve(add("stacked") + add("edge") + add("cross"), cells_relabel=[(k, h) for k, h, _ in cls["cross"]])
            row["amodal"] = carve(am); row["amodal_p10"] = carve(am_p10)
        rows.append(row)
        print(sc, i, row["gt_ml"], {v: round(row[v], 1) for v in VARIANTS if v in row}, flush=True)
    return rows


def report(out, soft_json, md):
    rows = [r for p in sorted(out.glob("s*.json")) for r in json.loads(p.read_text())]
    soft = json.loads(Path(soft_json).read_text())
    keep = [r for r in rows if r["gt_ml"] > 1 and not r["off_container"]]
    for r in keep:
        r["soft"] = bool(soft.get(f"{r['scene']}:{r['id']}", {}).get("soft", False))
    lines = [f"Items: {len(keep)} of {len(rows)} (gt_ml > 1 mL, on the dish); {sum(r['soft'] for r in keep)} soft, {sum(not r['soft'] for r in keep)} rigid; "
             f"auto gate on for {sum(r['used'] for r in keep)} (others stay at the envelope in every column).",
             "Baseline reproduction: max |recomputed base - result.json auto1.0| over carved items = "
             f"{max((abs(r['base'] - r['res_auto_ml']) for r in keep if r['used']), default=0):.3f} mL.", ""]
    names = dict(base="baseline G", stacked="1 stacked restored (oracle)", edge="2 edge restored (oracle)", cross="3 cross-label restored (oracle)",
                 all="4 all three (oracle)", amodal="amodal hull, lowest height (non-oracle)", amodal_p10="amodal hull, p10 height (non-oracle)")
    for title, sel in (("all items", keep), ("soft (MPM-deformed)", [r for r in keep if r["soft"]]), ("rigid", [r for r in keep if not r["soft"]])):
        lines += [f"### {title} (n={len(sel)})", "", "| variant | median APE % | mean APE % | signed bias % (mean / median) | volume change vs base (mL, total) |", "|---|---|---|---|---|"]
        gt = np.array([r["gt_ml"] for r in sel])
        b0 = np.array([r["base"] for r in sel])
        for v in VARIANTS:
            e = np.array([r[v] for r in sel]); s = 100 * (e / gt - 1)
            lines.append(f"| {names[v]} | {np.median(abs(s)):.1f} | {np.mean(abs(s)):.1f} | {np.mean(s):+.1f} / {np.median(s):+.1f} | {np.sum(e - b0):+.0f} |")
        lines.append("")
    lost = {c: sum(r["lost_ml"][c] for r in keep) for c in ("stacked", "edge", "cross", "other")}
    lines += ["Lost footprint volume (mL, 2 mm height-map cells) over the same items: " + ", ".join(f"{c} {v:.0f}" for c, v in lost.items()) + f", total {sum(lost.values()):.0f}.",
              f"Amodal fill: {sum(r['amodal_cells'] for r in keep)} cells added, of which {sum(r['amodal_cells_true_stacked'] for r in keep)} are GT-stacked lost cells "
              f"(of {sum(r['lost_cells']['stacked'] for r in keep)} stacked lost cells)."]
    Path(md).write_text("\n".join(lines) + "\n"); print("\n".join(lines))


LEAFY = ("lettuce", "greens", "spinach", "kale", "arugula", "radicchio", "chard", "cabbage", "romaine", "leaf", "leaves", "salad", "endive", "watercress", "bok choy", "collard")


def _load(out):
    rows = [r for q in sorted(out.glob("s*.json")) for r in json.loads(q.read_text())]
    return [r for r in rows if r["gt_ml"] > 1 and not r["off_container"]]


def _stats(sel, key):
    gt = np.array([r["gt_ml"] for r in sel]); e = np.array([key(r) for r in sel]); s = 100 * (e / gt - 1)
    return np.median(abs(s)), np.mean(abs(s)), np.mean(s), np.median(s)


def tune(out, jout):
    """train: pick the config with the lowest median APE (tie: mean APE); also the best per family."""
    rows = _load(out); names = list(rows[0]["cfg"])
    tab = []
    for n in names:
        m, a, sb, sm = _stats(rows, lambda r: r["cfg"][n]["ml"])
        npd = sum(r["cfg"][n]["n"] for r in rows); tp = sum(r["cfg"][n]["tp"] for r in rows); st = sum(r["n_stacked_lost"] for r in rows)
        tab.append(dict(name=n, med=m, mean=a, bias=sb, prec=tp / max(npd, 1), rec=tp / max(st, 1), n_added=npd))
    b = _stats(rows, lambda r: r["base"])
    for t in sorted(tab, key=lambda t: (round(t["med"], 2), t["mean"])):
        print(t)
    print("base", b, "n_items", len(rows))
    best = min((t for t in tab if t["name"] != "old_p10"), key=lambda t: (round(t["med"], 2), t["mean"]))
    Path(jout).write_text(json.dumps(dict(best=best, table=tab, base=b, n=len(rows)), indent=1, default=float))


def report2(out, soft_json, md, train_json, cfgs_json):
    rows = _load(out); soft = json.loads(Path(soft_json).read_text()); tr = json.loads(Path(train_json).read_text())
    best = tr["best"]["name"]
    for r in rows:
        r["soft"] = bool(soft.get(f"{r['scene']}:{r['id']}", {}).get("soft", False)); r["leafy"] = any(w in r["name"].lower() for w in LEAFY)
    L = ["", "## Iteration 2: precision-tuned amodal fill (tuned on nvpilot_v3 train, reported once on val+test)", "",
         f"Train scenes: {tr['n']} items. Train-selected config (lowest median APE, tie mean APE): `{best}` "
         f"(h = fill height, d = max mm from the visible footprint, t = hull-coverage gate; prec {tr['best']['prec']:.2f}, rec {tr['best']['rec']:.2f} on train).",
         "Rule: hull cells of the visible footprint with no item point are filled only if another food item's fused point lies above the fill height (a); "
         "optionally only within d mm of the visible footprint (b); height min/p10/p25 (c); gate: fill nothing unless (neighbour-covered candidate cells) / (hull cells) > t (d). "
         "The earlier fill is `old_p10` (any other-food point in the cell, any height). Fill precision = added cells that are GT stacked lost cells / added cells; "
         "recall = those cells / all GT stacked lost cells.", "",
         f"Leafy-green items excluded in the last block: {sum(r['leafy'] for r in rows)} of {len(rows)} (name contains " + ", ".join(LEAFY[:9]) + ", ...).", ""]
    cols = [("baseline G", lambda r: r["base"], None), ("earlier p10 fill", lambda r: r["cfg"]["old_p10"]["ml"], "old_p10"), (f"tuned `{best}`", lambda r: r["cfg"][best]["ml"], best)]
    for title, sel in (("all", rows), ("soft", [r for r in rows if r["soft"]]), ("rigid", [r for r in rows if not r["soft"]]),
                       ("all, leafy greens excluded", [r for r in rows if not r["leafy"]]), ("soft, leafy excluded", [r for r in rows if r["soft"] and not r["leafy"]]),
                       ("rigid, leafy excluded", [r for r in rows if not r["soft"] and not r["leafy"]])):
        L += [f"### {title} (n={len(sel)})", "", "| variant | median APE % | mean APE % | signed bias % (mean / median) | fill precision | fill recall | cells added |", "|---|---|---|---|---|---|---|"]
        for nm, f, c in cols:
            m, a, sb, sm = _stats(sel, f)
            if c:
                n_ = sum(r["cfg"][c]["n"] for r in sel); tp = sum(r["cfg"][c]["tp"] for r in sel); st = sum(r["n_stacked_lost"] for r in sel)
                pr = f"{tp / max(n_, 1):.2f} | {tp / max(st, 1):.2f} | {n_}"
            else:
                pr = "- | - | 0"
            L.append(f"| {nm} | {m:.1f} | {a:.1f} | {sb:+.1f} / {sm:+.1f} | {pr} |")
        L.append("")
    with open(md, "a") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("root", type=Path); r.add_argument("synth", type=Path); r.add_argument("out", type=Path)
    r.add_argument("--shard", type=int, nargs=2, default=[0, 1]); r.add_argument("--configs", type=Path)
    p = sub.add_parser("report"); p.add_argument("out", type=Path); p.add_argument("soft"); p.add_argument("md")
    t = sub.add_parser("tune"); t.add_argument("out", type=Path); t.add_argument("json")
    q = sub.add_parser("report2"); [q.add_argument(x) for x in ("out", "soft", "md", "train_json")]
    a = ap.parse_args()
    if a.cmd == "tune":
        return tune(a.out, a.json)
    if a.cmd == "report2":
        return report2(Path(a.out), a.soft, a.md, a.train_json, None)
    if a.cmd == "report":
        return report(a.out, a.soft, a.md)
    a.out.mkdir(parents=True, exist_ok=True)
    cfgs = json.loads(a.configs.read_text()) if a.configs else None
    scs = sorted(q.name for q in (a.root / "scans").iterdir() if (q / "lift.npz").exists())
    for n, sc in enumerate(scs):
        if n % a.shard[1] != a.shard[0] or (a.out / f"{sc}.json").exists():
            continue
        split = next(s for s in ("train", "val", "test") if (a.synth / s / "scans" / sc).exists())
        (a.out / f"{sc}.json").write_text(json.dumps(run_scene(a.root, a.synth, sc, split, cfgs, not cfgs), default=float))


if __name__ == "__main__":
    main()
