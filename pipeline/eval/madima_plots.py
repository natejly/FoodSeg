"""madima track: the few small plots of docs/MADIMA23.md (matplotlib; run in an env that has it, e.g. /home/nate/venvs/splat310).

    python -I -m eval.madima_plots --depth DEPTH_DIR --twin TWIN_DIR --out ../results/madima/plots [--root DATA_ROOT]

fig_residual_maps.png  range error (real depth minus GT, after the per-view affine + rigid alignment) for four views (plastic / real food, 40 / 60 cm); diverging, gray = 0
fig_bias_strip.png     low-frequency bias after plane removal, expressed as the simulator's persistent-field amplitude, one dot per view, with the simulated levels as reference lines
Colours: blue / orange diverging pair with a gray midpoint; single-hue points; text in neutral ink (docs: dataviz skill, method only).
Only derived error maps are plotted (no RGB, no depth, no mesh).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

INK, GRID = "#0b0b0b", "#d9d8d4"
BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#b8b7b2"


def main(argv=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=Path, required=True)
    ap.add_argument("--twin", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    cm = LinearSegmentedColormap.from_list("div", [BLUE, "#e6e5e1", ORANGE])
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": GRAY, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
    views = [("Meal03", "40"), ("Meal05", "60"), ("Meal12", "40"), ("Meal13", "60")]
    fig, axs = plt.subplots(1, 4, figsize=(11, 4.4))
    for ax, (m, d) in zip(axs, views):
        z = np.load(a.depth / "maps" / f"{m}_{d}.npz")
        e = z["err"].astype(np.float32)
        e[e < -900] = np.nan
        e[z["regions"] == 0] = np.nan                    # only the evaluated regions (food, plate, RGB-detected table surface); the floor beside the 60 cm table has no valid GT
        im = ax.imshow(e, cmap=cm, vmin=-15, vmax=15)
        ax.set_xticks([])
        ax.set_yticks([])
        g = json.loads((a.depth / f"{m}_{d}.json").read_text())["group"]
        ax.set_title(f"{m} ({g}), {d} cm", fontsize=9)
    cb = fig.colorbar(im, ax=axs, shrink=0.8, pad=0.01)
    cb.set_label("range error (mm)\norange: farther than GT\nblue: nearer than GT", fontsize=8)
    fig.savefig(a.out / "fig_residual_maps.png", dpi=110, bbox_inches="tight")
    plt.close(fig)

    # bias strip: amplitude-equivalent per view
    rows = {"table": [], "plate": []}
    for f in sorted(a.twin.glob("*.json")):
        t = json.loads(f.read_text())
        r = json.loads((a.depth / f.name).read_text())
        if "error" in t or "error" in r:
            continue
        for k in rows:
            x = r["real"]["bias_lowfreq"][k]["rms_mm"]
            fac = t["bias_factor"][k]
            if x is not None and np.isfinite(x) and fac and fac > 0:
                rows[k].append((x / fac, r["group"], r["dist"]))
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    rng = np.random.default_rng(0)
    for i, k in enumerate(("plate", "table")):
        v = np.array([x[0] for x in rows[k]])
        ax.scatter(v, i + rng.uniform(-0.18, 0.18, len(v)), s=22, color=BLUE, edgecolor="white", linewidth=0.8, zorder=3)
        ax.plot([np.median(v)] * 2, [i - 0.3, i + 0.3], color=INK, lw=2, zorder=4)
        ax.text(np.median(v), i + 0.36, f"median {np.median(v):.1f} mm", ha="center", fontsize=8.5)
    for lvl, lab in ((0.5, "v3b low 0.5"), (1.5, "v3b nominal 1.5"), (4.8, "v3b high 4.8")):
        ax.axvline(lvl, color=GRAY, lw=1, zorder=1)
        ax.text(lvl + 0.15, 1.66, lab, rotation=90, ha="left", va="top", fontsize=8, color="#52514e")
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["white plate (food ring)", "black table"])
    ax.set_ylim(-0.6, 1.7)
    ax.set_xlabel("low-frequency range error as simulator amplitude (mm rms)\none dot per view; gray lines: simulated levels")
    ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.savefig(a.out / "fig_bias_strip.png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("wrote", sorted(p.name for p in a.out.glob("*.png")))


if __name__ == "__main__":
    main()
