"""P4 (the fused surface, with the pipeline's refined poses and with the exported poses), P5 3-D (labels on the fused points: true masks lifted and the chain's masks lifted)
and P10 (fused surface of the owner's real scans).  All three work on the `intermediates.npz` / `summary.json` that `writeup_img_intermediates.py` writes (no data in this file).

    python3 pipeline/tools/writeup_img_recon.py p4  --refined DIR --exported DIR --out STEM
    python3 pipeline/tools/writeup_img_recon.py p5  --true-run DIR --chain-run DIR --scan SCAN --run-json RUN.json --rows-items CSV --arm FROZEN1 --scene s992220 --out STEM
    python3 pipeline/tools/writeup_img_recon.py p10 --run "label=DIR" --run "label=DIR" --out STEM

Orthographic splat renders (writeup_img_render.py): a scale bar is exact along the image x axis; the viewpoints are defined from the reconstruction itself (up = the fitted support plane's normal,
centre = the mean of the item points, azimuth = the direction of the first camera), so no ground truth is needed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import writeup_img_common as C
import writeup_img_render as RD

VIEWS = [("oblique, 50° above", 50.0, 0.0), ("low, 20° above", 20.0, 115.0), ("from above", 86.0, 0.0)]    # (title, elevation deg, azimuth offset deg from camera 0)
GREY = np.array([0.80, 0.80, 0.80])


def load_run(d):
    d = Path(d)
    z = np.load(d / "intermediates.npz", allow_pickle=True)
    return z, json.loads((d / "summary.json").read_text())


def item_points(z, summary):
    ks = [k for k in range(len(summary["items"]))]
    return np.concatenate([z[f"item{k}_pts"] for k in ks]).astype(float) if ks else None


def frame_of(z, summary, items_pts=None):
    """(centre, up, azimuth of camera 0 in degrees in the tangent basis of up). Up is the support plane's normal, the centre the mean of the item points (else of the cloud near the plane)."""
    up = RD.unit(z["plane_n"])
    pts = items_pts if items_pts is not None else item_points(z, summary)
    centre = pts.mean(0)
    e1, e2 = RD.tangent_basis(up)
    c0 = z["refined_T_arkit"][0][:3, 3] - centre
    return centre, up, float(np.degrees(np.arctan2(c0 @ e2, c0 @ e1)))


def crop_mask(P, centre, up, radius, hmax, plane_d):
    d = P - centre
    h = P @ up + plane_d
    horiz = d - np.outer(d @ up, up)
    return (np.linalg.norm(horiz, axis=1) <= radius) & (h <= hmax) & (h >= -0.03)


def make_view(centre, up, elev, azim, px_per_m, w_px, h_px):
    return RD.View(centre + 0.012 * up, up, elev, azim, px_per_m, w_px, h_px)


def render_panel(z, summary, vtitle, elev, aoff, radius, px_per_m, w_px, h_px, mode, labels=None, label_colours=None, mesh=True, radius_mm=1.3):
    """One rendered panel. mode 'rgb': mesh vertices with their RGB; mode 'labels': cloud points coloured by `labels` (colour dict id -> rgb), grey elsewhere."""
    centre, up, az0 = frame_of(z, summary)
    view = make_view(centre, up, elev, az0 + aoff, px_per_m, w_px, h_px)
    if mode == "rgb":
        V, Fc, rgb = z["mesh_v"].astype(float), z["mesh_f"], z["mesh_rgb"].astype(float) / 255
        m = crop_mask(V, centre, up, radius, 0.14, float(z["plane_d"]))
        N = RD.vertex_normals(V, Fc)
        img, _ = RD.splat(view, V[m], rgb[m], N[m], radius_mm=radius_mm, ambient=0.72)
        return img, view, centre, up
    P, N = z["pcd_xyz"].astype(float), z["pcd_nrm"].astype(float)
    m = crop_mask(P, centre, up, radius, 0.14, float(z["plane_d"]))
    col = np.tile(GREY, (len(P), 1))
    for lid, rgbc in label_colours.items():
        col[labels == lid] = rgbc
    img, _ = RD.splat(view, P[m], col[m], N[m], radius_mm=radius_mm, ambient=0.60)
    return img, view, centre, up


def gt_distance_stats(z, summary, scan):
    """Distance (mm) from the fused item points to the true surface samples of the same item (visible, hidden and contact samples of gt/), after the best rigid motion that takes the run's camera path onto
    the true one (the cameras only: no scene geometry is used for the fit). Returns (median, 90th percentile, number of points, camera-centre residual median mm, rotation residual median deg)."""
    from scipy.spatial import cKDTree
    scan = Path(scan)
    rows = C.read_frames(scan)
    Tt = C.poses_true(scan, rows)
    idx = [int(i) for i in z["refined_index"]]
    R, t, ce, re_ = RD.register_cameras(z["refined_T_arkit"], Tt[idx])
    g, u = np.load(scan / "gt/points.npz"), np.load(scan / "gt/underside.npz")
    gt = C.read_json(scan / "gt.json")
    ids = {it["name"]: int(it["id"]) for it in gt["items"]}
    W2A = np.array(gt["world_to_arkit"], float)               # gt/underside.npz is in the generator's world frame, gt/points.npz in the ARKit frame
    d_all = []
    for k, it in enumerate(summary["items"]):
        iid = ids.get(it["name"], k + 1)
        S = np.concatenate([g["xyz"][g["label"] == iid]] + [u[f"{q}_{iid}"] @ W2A[:3, :3].T + W2A[:3, 3] for q in ("hidden", "contact") if f"{q}_{iid}" in u.files])
        X = z[f"item{k}_pts"].astype(float) @ R.T + t
        d_all.append(cKDTree(S).query(X)[0])
    d = np.concatenate(d_all) * 1e3
    return float(np.median(d)), float(np.percentile(d, 90)), int(len(d)), float(np.median(ce)), float(np.median(re_))


def p4(a):
    plt = C.mpl()
    runs = [("poses refined by the pipeline\n(depth consistency only)", load_run(a.refined)), ("exported poses\n(no refinement)", load_run(a.exported))]
    px_per_m, W, H = a.px_per_m, a.panel_w, a.panel_h
    fig, axes = plt.subplots(2, 3, figsize=(C.PAGE_W, C.PAGE_W * (2 * H / W / 3) + 0.80), gridspec_kw=dict(wspace=0.02, hspace=0.09, left=0.085, right=0.995, top=0.935, bottom=0.05))
    stats = []
    for r, (rtitle, (z, s)) in enumerate(runs):
        stats.append((rtitle.split("\n")[0],) + gt_distance_stats(z, s, a.scan))
        for c, (vt, el, ao) in enumerate(VIEWS):
            img, view, _, _ = render_panel(z, s, vt, el, ao, a.radius, px_per_m, W, H, "rgb")
            ax = axes[r, c]
            ax.imshow(img, interpolation="nearest")
            ax.axis("off")
            if r == 0:
                ax.set_title(vt, fontsize=7.5, pad=3)
            if c == 0:
                ax.text(-0.04, 0.5, rtitle, transform=ax.transAxes, rotation=90, ha="right", va="center", fontsize=7.5)
            if c == 0 and r == 1:
                RD.scale_bar(ax, view, 0.05, "5 cm")
            ax.text(0.02, 0.97, "abcdef"[r * 3 + c], transform=ax.transAxes, ha="left", va="top", fontsize=8, fontweight="bold")
    for r, (t, med, p90, n, cm, rm) in enumerate(stats):
        pos = axes[r, 1].get_position()
        fig.text(0.5 * (0.085 + 0.995), pos.y0 - 0.004, f"fused item surface against the true surface, after the best rigid motion of the camera path:\nmedian {med:.1f} mm, 90th percentile {p90:.1f} mm (camera path residual after that motion: {cm:.1f} mm, {rm:.2f}\u00b0)",
                 ha="center", va="top", fontsize=6.2, color=C.MUTED, linespacing=1.3)
    out = C.save(fig, a.out)
    for t, med, p90, n, cm, rm in stats:
        print(f"{t}: fused item points to the true item surface samples, after the best rigid motion of the camera path (camera residual median {cm:.2f} mm, {rm:.2f} deg): median {med:.2f} mm, p90 {p90:.2f} mm ({n} points)")
    print("written", out)


def true_to_chain_map(rows_csv, arm, scene):
    import pandas as pd
    d = pd.read_csv(rows_csv)
    d = d[(d.arm == arm) & (d.scene == scene) & (d.found == 1)]
    return {int(r.row_item): int(r.gid) for r in d.itertuples()}                  # run item id -> true item id


def p5(a):
    plt = C.mpl()
    from matplotlib.patches import Patch
    zt, st = load_run(a.true_run)
    zc, sc = load_run(a.chain_run)
    same = len(zt["pcd_xyz"]) == len(zc["pcd_xyz"]) and float(np.abs(zt["pcd_xyz"] - zc["pcd_xyz"]).max()) < 1e-5
    print("same fused cloud in the two runs:", same, len(zt["pcd_xyz"]), len(zc["pcd_xyz"]))
    gt = C.read_json(Path(a.scan) / "gt.json")
    items = C.item_table(gt)
    run = C.read_json(a.run_json)
    cmap = true_to_chain_map(a.rows_items, a.arm, a.scene)
    cname = {int(i["id"]): i["name"] for i in run["items"]}
    true2chain = {t: r for r, t in cmap.items()}
    lab_true = zt["lift_label"].astype(int)
    lab_chain = np.zeros(len(zc["lift_label"]), int)
    for rid, tid in cmap.items():
        lab_chain[zc["lift_label"] == rid] = tid
    cols = {it["id"]: C.hex_rgb(C.item_colour(it["id"])) for it in items}
    px_per_m, W, H = a.px_per_m, a.panel_w, a.panel_h
    fh = C.PAGE_W * (2 * H / W / 3) + 1.30
    fig = plt.figure(figsize=(C.PAGE_W, fh))
    gs = fig.add_gridspec(2, 3, wspace=0.02, hspace=0.04, left=0.085, right=0.995, top=0.935, bottom=1.27 / fh)
    rows = [("true masks\nlifted to 3-D", zt, st, lab_true), ("chain's SAM 3 masks\nlifted to 3-D", zc, sc, lab_chain)]
    for r, (rtitle, z, s, lab) in enumerate(rows):
        for c, (vt, el, ao) in enumerate(VIEWS):
            img, view, centre, up = render_panel(zc if same else z, sc if same else s, vt, el, ao, a.radius, px_per_m, W, H, "labels", labels=lab, label_colours=cols)
            ax = fig.add_subplot(gs[r, c])
            ax.imshow(img, interpolation="nearest")
            ax.axis("off")
            P = (zc if same else z)["pcd_xyz"].astype(float)
            for tid in cols:
                m = lab == tid
                if m.sum() < 20:
                    continue
                x, y, _ = view.project(P[m])
                cx, cy = float(np.median(x)), float(np.median(y))
                if 0 < cx < view.w and 0 < cy < view.h:
                    ax.text(cx, cy, str(tid), color="white", fontsize=6.5, fontweight="bold", ha="center", va="center",
                            bbox=dict(boxstyle="circle,pad=0.22", fc="#222222", ec="white", lw=0.5, alpha=0.9))
            if r == 0:
                ax.set_title(vt, fontsize=7.5, pad=3)
            if c == 0:
                ax.text(-0.04, 0.5, rtitle, transform=ax.transAxes, rotation=90, ha="right", va="center", fontsize=7.5)
            if c == 0 and r == 1:
                RD.scale_bar(ax, view, 0.05, "5 cm")
    lax = fig.add_axes([0.0, 0.0, 1.0, 1.20 / fh])
    lax.axis("off")
    lax.text(0.5, 0.90, "colour and number = true item (the chain's item takes the colour of the true item it was matched to)", ha="center", va="center", fontsize=6.8)
    lax.text(0.5, 0.74, "grey = plate, table, points without an item label", ha="center", va="center", fontsize=6.8, color=C.MUTED)
    n = len(items)
    for i, it in enumerate(items):
        x0 = 0.02 + i * (0.96 / n)
        lax.add_patch(plt.Rectangle((x0, 0.34), 0.022, 0.16, fc=C.item_colour(it["id"]), ec="none", transform=lax.transAxes))
        lax.text(x0 + 0.03, 0.42, f"{it['id']} {it['name']}", ha="left", va="center", fontsize=6.8, transform=lax.transAxes)
        lax.text(x0 + 0.03, 0.22, f"(chain: {cname.get(true2chain.get(it['id']), 'not found')})", ha="left", va="center", fontsize=6, color=C.MUTED, transform=lax.transAxes)
    lab_ok = (lab_true > 0) & (lab_true < 250)
    both = lab_ok & (lab_chain > 0)
    lax.text(0.5, 0.04, f"points with an item label: {int(lab_ok.sum()):,} (true masks), {int(((lab_chain > 0) & (lab_chain < 250)).sum()):,} (chain); same item where both label a point: {100 * float((lab_true[both] == lab_chain[both]).mean()):.1f} %",
             ha="center", va="center", fontsize=6.3, color=C.MUTED)
    out = C.save(fig, a.out)
    print("points with a true item label:", int(lab_ok.sum()), "chain item label:", int(((lab_chain > 0) & (lab_chain < 250)).sum()), "both:", int(both.sum()),
          "same item where both:", f"{100 * float((lab_true[both] == lab_chain[both]).mean()):.1f} %")
    for it in items:
        t, c_ = int((lab_true == it["id"]).sum()), int((lab_chain == it["id"]).sum())
        print(f"  item {it['id']} {it['name']}: true-mask points {t}, chain points {c_}")
    print("written", out)


def p10(a):
    plt = C.mpl()
    runs = []
    for spec in a.run:
        lab, d = spec.split("=", 1)
        runs.append((lab, load_run(d)))
    px_per_m, W, H = a.px_per_m, a.panel_w, a.panel_h
    fig, axes = plt.subplots(len(runs), 2, figsize=(C.PAGE_W, C.PAGE_W * 0.9 * (len(runs) * H / W / 2) + 0.35), gridspec_kw=dict(wspace=0.02, hspace=0.05, left=0.10, right=0.995, top=0.94, bottom=0.01))
    axes = np.atleast_2d(axes)
    vws = [VIEWS[0], ("from above", 86.0, 0.0)]
    for r, (lab, (z, s)) in enumerate(runs):
        for c, (vt, el, ao) in enumerate(vws):
            img, view, _, _ = render_panel(z, s, vt, el, ao, a.radius, px_per_m, W, H, "rgb")
            ax = axes[r, c]
            ax.imshow(img, interpolation="nearest")
            ax.axis("off")
            if r == 0:
                ax.set_title(vt, fontsize=7.5, pad=3)
            if c == 0:
                ax.text(-0.04, 0.5, lab, transform=ax.transAxes, rotation=90, ha="right", va="center", fontsize=7.5)
            if c == 0 and r == len(runs) - 1:
                RD.scale_bar(ax, view, 0.05, "5 cm")
            if c == 1:
                items_k = [(float(s["items"][k]["result"]["volume_ml"]), k) for k in range(len(s["items"]))]
                names = {max(items_k)[1]: "sweet potato (270 g)", min(items_k)[1]: "kiwi (95 g)"}            # the two weighed foods; the larger one is the sweet potato
                import matplotlib.patheffects as pe
                for k, nm in names.items():
                    x, y, _ = view.project(z[f"item{k}_pts"].astype(float).mean(0))
                    ax.annotate(nm, (x, y), xytext=(0, 26 if nm.startswith("sweet") else -24), textcoords="offset points", ha="center", fontsize=6.3, color=C.INK,
                                arrowprops=dict(arrowstyle="-", color=C.INK, lw=0.5), path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
            ax.text(0.02, 0.97, "abcd"[r * 2 + c], transform=ax.transAxes, ha="left", va="top", fontsize=8, fontweight="bold")
    print("written", C.save(fig, a.out))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("p4", "p5", "p10"):
        p = sub.add_parser(name)
        p.add_argument("--out", required=True)
        p.add_argument("--radius", type=float, default=0.145, help="crop radius around the item centre, metres")
        p.add_argument("--px-per-m", type=float, default=2000.0, help="pixels per metre at the final resolution of a panel (2000 = 0.5 mm per pixel)")
        p.add_argument("--panel-w", type=int, default=640)
        p.add_argument("--panel-h", type=int, default=600)
        if name == "p4":
            p.add_argument("--refined", required=True)
            p.add_argument("--exported", required=True)
            p.add_argument("--scan", required=True, help="the scan folder (gt/ is read for the distance to the true surface)")
        if name == "p5":
            for k in ("true-run", "chain-run", "scan", "run-json", "rows-items", "arm", "scene"):
                p.add_argument("--" + k, required=True)
        if name == "p10":
            p.add_argument("--run", action="append", required=True)
    a = ap.parse_args()
    {"p4": p4, "p5": p5, "p10": p10}[a.cmd](a)


if __name__ == "__main__":
    main()
