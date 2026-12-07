"""P3 Pose drift: the exported (drifting) camera path of a simulated scan against the true one, and the per-frame pose error.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_pose.py --scan SCAN_DIR --out OUT_STEM [--run RUN_JSON]

SCAN_DIR is a synthetic scan folder (frames.jsonl = the exported poses with the simulated drift; the true poses are regenerated from gt.json and the
seeded drift, see writeup_img_common.poses_true). The error numbers come from the repository's `eval.sam3d_synth_drift.pose_err`: "raw" = the exported pose
against the true one with frame 0 as the anchor (frame 0 has no drift), "after rigid alignment" = after the best rigid motion of the camera centres onto the true
ones (what a global shift or rotation of the whole scan would remove; it does not change the shape of a reconstruction). RUN_JSON (optional) is a run record of
the pipeline on the same scan: its `support.pose_correct.refine` block holds the depth residual before and after the pipeline's own pose refinement; the refined
poses themselves are NOT stored, so the per-frame pose error after refinement is not drawn here.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

import writeup_img_common as C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run", default=None)
    ap.add_argument("--refined", default=None, help="intermediates.npz of writeup_img_intermediates.py on the same scan: its refined_T_arkit gives the error after the pipeline's own pose refinement")
    a = ap.parse_args()
    plt = C.mpl()
    from eval.sam3d_synth_drift import pose_err
    rows = C.read_frames(a.scan)
    gt = C.read_json(f"{a.scan}/gt.json")
    n = len(rows)
    P, G = C.poses_exported(rows), C.poses_true(a.scan, rows)
    err = pose_err(P, G)
    c0, R = C.plate_geometry(gt)
    dP, dG = (P[:, :3, 3] - c0) * 100, (G[:, :3, 3] - c0) * 100
    groups = C.capture_groups(n)
    fi = np.arange(n)

    fig = plt.figure(figsize=(C.PAGE_W, 4.75))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.55, wspace=0.28, left=0.08, right=0.985, top=0.94, bottom=0.19)
    # a: top view of the two paths
    ax = fig.add_subplot(gs[0, 0])
    th = np.linspace(0, 2 * np.pi, 200)
    ax.plot(R * 100 * np.cos(th), R * 100 * np.sin(th), color=C.PLATE_COLOUR, lw=1.0)
    for i in range(n):
        ax.plot([dG[i, 0], dP[i, 0]], [dG[i, 2], dP[i, 2]], color="#999999", lw=0.5, zorder=1)
    ax.plot(dG[:, 0], dG[:, 2], color="#0072B2", lw=1.0, marker="o", ms=2.2, zorder=3)
    ax.plot(dP[:, 0], dP[:, 2], color="#D55E00", lw=1.0, ls="--", marker="^", ms=2.6, zorder=4)
    ax.scatter([dG[0, 0]], [dG[0, 2]], s=30, facecolor="none", edgecolor=C.INK, lw=0.8, zorder=5)
    ax.annotate("frame 0", (dG[0, 0], dG[0, 2]), textcoords="offset points", xytext=(6, -10), ha="left", fontsize=6, color=C.MUTED, bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.85))
    ax.set_aspect("equal"); ax.set_xlabel("x (cm)"); ax.set_ylabel("z (cm)")
    ax.set_title("camera path, top view (plate = grey circle)", loc="left")
    # b: height above the table over the frames
    ax = fig.add_subplot(gs[0, 1])
    ax.plot(fi, dG[:, 1], color="#0072B2", marker="o", ms=2.2)
    ax.plot(fi, dP[:, 1], color="#D55E00", ls="--", marker="^", ms=2.6)
    ax.set_xlabel("frame"); ax.set_ylabel("height above the table (cm)")
    ax.set_title("camera height", loc="left")
    # c, d: error over the frames. "raw" = the exported pose against the true one, frame 0 as anchor; "rigid" = after the best rigid motion of the camera centres onto the
    # true ones (the gauge-free measure: a shifted or turned scan is the same scan), for the exported poses and, if given, for the refined poses
    err_ref = None
    if a.refined:
        z = np.load(a.refined)
        idx = z["refined_index"].astype(int)
        err_ref = pose_err(z["refined_T_arkit"], G[idx])
    curves = [("raw_t_mm", "raw_r_deg", "exported, anchored at frame 0", "#D55E00", "-", "^", err), ("al_t_mm", "al_r_deg", "exported, after the best rigid motion", "#222222", "--", "o", err)]
    if err_ref is not None:
        curves.append(("al_t_mm", "al_r_deg", "after the pipeline's pose refinement, best rigid motion", "#009E73", "-", "s", err_ref))
    for k, (unit, lab, ik) in enumerate([("mm", "position error", 0), ("degrees", "rotation error", 1)]):
        ax = fig.add_subplot(gs[1, k])
        for g, (s0, s1) in {"ring": (-0.5, 19.5), "top": (19.5, 23.5), "low": (23.5, n - 0.5)}.items():
            ax.axvspan(s0, s1, color=C.GROUP_COLOURS[g], alpha=0.10, lw=0)
        for kt, kr, name, col, ls, mk, e in curves:
            y = np.asarray(e[(kt, kr)[ik]])
            x = fi if len(y) == n else np.arange(len(y))
            ax.plot(x, y, color=col, ls=ls, marker=mk, ms=2.3, lw=1.0, label=name)
        ax.set_xlabel("frame"); ax.set_ylabel(unit); ax.set_title(lab + " against the true pose", loc="left", fontsize=7); ax.set_ylim(bottom=0)
        top = ax.get_ylim()[1]
        for x, t, g in ((10, "ring", "ring"), (21.5, "top", "top"), (27.5, "low ring", "low")):
            ax.text(x, top * 0.98, t, ha="center", va="top", fontsize=6, color=C.GROUP_COLOURS[g])
    from matplotlib.lines import Line2D
    axb = fig.axes[1]
    axb.legend(handles=[Line2D([], [], color="#0072B2", marker="o", ms=3, label="true path"), Line2D([], [], color="#D55E00", ls="--", marker="^", ms=3.2, label="exported path (with drift)"),
                        Line2D([], [], color="#999999", lw=0.8, label="same frame (panel a)")],
               loc="center left", bbox_to_anchor=(0.0, 0.22), fontsize=6.3, handlelength=2.2, borderaxespad=0.2)
    axc = fig.axes[2]
    axc.legend(handles=[Line2D([], [], color=c[3], ls=c[4], marker=c[5], ms=3, label=c[2]) for c in curves], loc="upper left", bbox_to_anchor=(0.0, 0.88), fontsize=6.3, handlelength=2.2, borderaxespad=0.2)
    note = "Frame 0 has no drift; the drift is a seeded random walk added to the true pose.\nThe best rigid motion removes a shift and turn of the whole scan (it does not change the scan's shape)."
    if err_ref is not None:
        import json as _json
        from pathlib import Path as _P
        sm = _P(a.refined).with_name("summary.json")
        rr = (_json.loads(sm.read_text()).get("pose_refine_info") or {}).get("refine") if sm.exists() else None
        note += ("\nRefined poses: the pipeline's own refinement recomputed here (depth only: no masks, no true pose)" +
                 (f"; hold-out depth residual {rr['hold_rms0_mm']:.1f} to {rr['hold_rms1_mm']:.1f} mm." if rr else "."))
    else:
        rr = json.loads(open(a.run).read())["support"]["pose_correct"].get("refine") if a.run else None
        if rr:
            note += ("\nThe pipeline's refinement lowers the hold-out depth residual from %.1f to %.1f mm; refined poses are not stored." % (rr["hold_rms0_mm"], rr["hold_rms1_mm"]))
    fig.text(0.015, 0.004, note, fontsize=5.8, color=C.MUTED, va="bottom", ha="left", linespacing=1.35)
    out = C.save(fig, a.out, vector=True)
    print("wrote", out, "| exported: raw position error median %.1f max %.1f mm; rotation median %.2f max %.2f deg; rigid-aligned median %.1f mm, %.2f deg"
          % (np.median(err["raw_t_mm"]), np.max(err["raw_t_mm"]), np.median(err["raw_r_deg"]), np.max(err["raw_r_deg"]), np.median(err["al_t_mm"]), np.median(err["al_r_deg"])))
    if err_ref is not None:
        print("  refined (rigid-aligned): position median %.1f max %.1f mm; rotation median %.2f max %.2f deg" % (np.median(err_ref["al_t_mm"]), np.max(err_ref["al_t_mm"]), np.median(err_ref["al_r_deg"]), np.max(err_ref["al_r_deg"])))


if __name__ == "__main__":
    main()
