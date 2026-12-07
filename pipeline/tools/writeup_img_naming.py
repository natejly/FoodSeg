"""P8: from the item crops to the calories of one plate, as one table figure. No recomputation: the numbers are the committed rows of the frozen configuration (results/frozen/val/rows_items.csv,
rows_scenes.csv) and the run record of the same run (density, mass, energy per item), the true values are the scene's ground truth (gt.json).

    python3 pipeline/tools/writeup_img_naming.py --scan SCAN --run-json RUN.json --masks RUN.masks --rows-items rows_items.csv --rows-scenes rows_scenes.csv --arm FROZEN1 --scene s992220 --frame 10 --out STEM

The crop of an item is the bounding box (plus a margin) of the chain's mask of that item in one RGB frame; the chain's per-view mask ids are mapped to the run's items through the run record
(`support.lift.merged_ids`) and the run's items to the true items through the scorer's matching (`row_item` -> `gid` of rows_items.csv).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import writeup_img_common as C


def item_crop(scan, masks, run, frame, run_item_id, margin=0.14):
    from PIL import Image
    lab = np.asarray(Image.open(Path(masks) / f"{frame:06d}.png"))
    merged = {int(k): int(v) for k, v in run["support"]["lift"]["merged_ids"].items()}
    m = np.zeros(lab.shape, bool)
    for raw in np.unique(lab):
        if raw not in (0, 253, 254) and merged.get(int(raw), int(raw)) == run_item_id:      # a raw id that is not merged is already the run's item id
            m |= lab == raw
    ys, xs = np.nonzero(m)
    rgb = C.rgb_image(scan, frame)
    sy, sx = rgb.shape[0] / lab.shape[0], rgb.shape[1] / lab.shape[1]
    h, w = (ys.max() - ys.min() + 1), (xs.max() - xs.min() + 1)
    side = max(h, w) * (1 + 2 * margin)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    y0, y1 = int(max(0, (cy - side / 2) * sy)), int(min(rgb.shape[0], (cy + side / 2) * sy))
    x0, x1 = int(max(0, (cx - side / 2) * sx)), int(min(rgb.shape[1], (cx + side / 2) * sx))
    return rgb[y0:y1, x0:x1], int(m.sum())


def main():
    ap = argparse.ArgumentParser()
    for k in ("scan", "run-json", "masks", "rows-items", "rows-scenes", "arm", "scene", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--frame", type=int, default=10)
    a = ap.parse_args()
    import pandas as pd
    plt = C.mpl()
    gt = C.read_json(Path(a.scan) / "gt.json")
    true_items = {int(i["id"]): i for i in gt["items"]}
    run = C.read_json(a.run_json)
    ri = pd.read_csv(a.rows_items)
    ri = ri[(ri.arm == a.arm) & (ri.scene == a.scene)].sort_values("gid")
    sc = pd.read_csv(a.rows_scenes)
    sc = sc[(sc.arm == a.arm) & (sc.scene == a.scene)].iloc[0]
    run_items = {int(i["id"]): i for i in run["items"]}
    rows = []
    for r in ri.itertuples():
        t, ch = true_items[int(r.gid)], run_items[int(r.row_item)]
        crop, npx = item_crop(a.scan, a.masks, run, a.frame, int(r.row_item))
        rows.append(dict(gid=int(r.gid), crop=crop, true_name=r.true_name, chain_name=ch["name"], exact=int(r.exact), v_est=float(r.V_hat), v_true=float(r.V_g),
                         dens_est=float(ch["density_g_per_ml"]), dens_true=float(t["mass_g"]) / float(t["volume_ml"]), m_est=float(ch["mass_g"]), m_true=float(t["mass_g"]),
                         k_est=float(r.pred_kcal), k_true=float(r.true_kcal), src=str(ch.get("nutrition_source", ""))))
        print(f"item {r.gid} {r.true_name}: chain '{ch['name']}', volume {r.V_hat:.2f} ({r.V_g:.2f}), density {ch['density_g_per_ml']} ({rows[-1]['dens_true']:.3f}), mass {ch['mass_g']:.1f} ({t['mass_g']:.1f}), kcal {r.pred_kcal:.1f} ({r.true_kcal:.1f}); crop {crop.shape[:2]}, mask pixels {npx}")
    tot = {q: sum(x[q] for x in rows) for q in ("v_est", "v_true", "m_est", "m_true", "k_est", "k_true")}
    print("totals", {k: round(v, 2) for k, v in tot.items()}, "scene row: total volume error %.2f %%, energy error %.2f %% (signed %.2f)" % (sc.tot_v_ape, sc.tot_k_ape, sc.tot_k_sgn))
    print("run record total kcal", run["totals"]["kcal"], "mass", run["totals"]["mass_g"])

    rh, top, wcol = 0.68, 0.62, [0.66, 1.02, 0.92, 0.98, 0.94, 0.86, 0.98]       # inches
    xs = np.cumsum([0.1] + wcol)
    H = top + rh * len(rows) + 0.55 + 0.80
    fig = plt.figure(figsize=(C.PAGE_W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, C.PAGE_W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    heads = ["crop", "true item", "chain's name", "volume (mL)\nchain (true)", "density (g/mL)\nchain (true)", "mass (g)\nchain (true)", "energy (kcal)\nchain (true)"]
    ax.plot([0.1, xs[-1]], [0.22, 0.22], color=C.INK, lw=0.9)
    for j, hd in enumerate(heads):
        ax.text(xs[j] + (0.0 if j < 3 else wcol[j] - 0.06), 0.43, hd, fontsize=6.8, fontweight="bold", va="center", ha="left" if j < 3 else "right")
    ax.plot([0.1, xs[-1]], [top - 0.02, top - 0.02], color=C.INK, lw=0.5)

    def err(e, t):
        return f"{100 * (e - t) / t:+.0f} %"

    for i, r in enumerate(rows):
        y = top + i * rh
        sub = fig.add_axes([xs[0] / C.PAGE_W, 1 - (y + rh - 0.04) / H, (wcol[0] - 0.08) / C.PAGE_W, (rh - 0.08) / H])
        sub.imshow(r["crop"]); sub.axis("off")
        ax.add_patch(plt.Rectangle((xs[1], y + 0.1), 0.07, rh - 0.2, fc=C.item_colour(r["gid"]), ec="none"))
        ax.text(xs[1] + 0.13, y + rh / 2, f"{r['gid']}  {r['true_name']}", fontsize=7.2, va="center")
        ax.text(xs[2], y + rh / 2 - 0.08, r["chain_name"], fontsize=7.2, va="center")
        ax.text(xs[2], y + rh / 2 + 0.11, "exact match" if r["exact"] else "not the true name", fontsize=5.8, va="center", color=C.MUTED)
        kfmt = "{:.1f}" if max(r["k_est"], r["k_true"]) < 10 else "{:.0f}"                                   # one decimal for the small energies
        for j, (e, t, fmt, show_err) in enumerate([(r["v_est"], r["v_true"], "{:.1f}", True), (r["dens_est"], r["dens_true"], "{:.2f}", False), (r["m_est"], r["m_true"], "{:.1f}", True), (r["k_est"], r["k_true"], kfmt, True)]):
            xr = xs[3 + j] + wcol[3 + j] - 0.06
            ax.text(xr, y + rh / 2 - (0.08 if show_err else 0.0), (fmt + "  (" + fmt + ")").format(e, t), fontsize=7.2, va="center", ha="right")
            if show_err:
                ax.text(xr, y + rh / 2 + 0.11, err(e, t), fontsize=5.8, va="center", ha="right", color=C.MUTED)
        if i < len(rows) - 1:
            ax.plot([0.1, xs[-1]], [y + rh, y + rh], color="#DDDDDD", lw=0.5)
    y = top + len(rows) * rh
    ax.plot([0.1, xs[-1]], [y, y], color=C.INK, lw=0.5)
    ax.text(xs[1], y + 0.22, "plate total", fontsize=7.2, fontweight="bold", va="center")
    for j, (e, t, fmt) in enumerate([(tot["v_est"], tot["v_true"], "{:.1f}"), (None, None, ""), (tot["m_est"], tot["m_true"], "{:.1f}"), (tot["k_est"], tot["k_true"], "{:.0f}")]):
        if e is None:
            continue
        xr = xs[3 + j] + wcol[3 + j] - 0.06
        ax.text(xr, y + 0.17, (fmt + "  (" + fmt + ")").format(e, t), fontsize=7.2, fontweight="bold", va="center", ha="right")
        ax.text(xr, y + 0.37, err(e, t), fontsize=5.8, va="center", ha="right", color=C.MUTED)
    ax.plot([0.1, xs[-1]], [y + 0.5, y + 0.5], color=C.INK, lw=0.9)
    notes = [f"Chain = the frozen configuration of the full pipeline (arm {a.arm}); true = the scene's ground truth. Plate {a.scene}, low-ring capture, simulated scan.",
             f"Crops: the bounding box of the chain's mask of each item in frame {a.frame}. Numbers: results/frozen/val/rows_items.csv (volume, energy, name match) and the",
             "run record of the same run (density, mass); true density = true mass / true volume. Percentages: chain minus true, in percent of the true value.",
             f"The scene row of rows_scenes.csv gives the plate's volume error {sc.tot_v_sgn:+.1f} % and energy error {sc.tot_k_sgn:+.1f} %. The chain's name picks the density and the energy per gram:",
             "a wrong name changes the energy even when the volume is right."]
    for k, t in enumerate(notes):
        ax.text(0.1, y + 0.60 + 0.115 * k, t, fontsize=5.6, va="top", color=C.MUTED)
    print("written", C.save(fig, a.out, vector=True))


if __name__ == "__main__":
    main()
