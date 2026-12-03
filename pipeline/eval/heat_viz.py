"""Top-down heatmap figures: GT labels | baseline hard labels | entropy | p(background) over the first row, p(name k) per food on the second.

    python3 -m eval.heat_viz --field DIR --scenes s901000,s902000 --out DIR_PNG        (matplotlib; numpy / scipy)

Points are the region points (carve foreground at tau 0.5) drawn from low to high so the top surface wins the overlap; a sequential single-hue map for
probabilities (0..1, shared colour bar), a categorical set for labels.  GT panels use the diagnostics-only `<scene>.gtlab.npz`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

CAT = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00", "#56B4E9", "#F0E442", "#999999"]


def scene_fig(field: Path, scene: str, out: Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    Z = dict(np.load(field / f"{scene}.heat.npz"))
    V = dict(np.load(field / f"{scene}.vol.npz"))
    names = [str(x) for x in Z["names"]]
    fg = V["t0.5__fg_roi"].astype(bool)
    uv = Z["uv"][fg] * 100
    h = Z["h_plane"][fg]
    o = np.argsort(h)
    uv, p, ent = uv[o], Z["p"][fg][o], Z["entropy"][fg][o]
    K = len(names)
    G = np.load(field / f"{scene}.gtlab.npz") if (field / f"{scene}.gtlab.npz").exists() else None
    ncol = max(4, min(K, 4))
    fig, axes = plt.subplots(2, ncol, figsize=(3.3 * ncol, 6.9), constrained_layout=True)
    for ax in axes.ravel():
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

    def cat(ax, lab, title, nm):
        cm = ListedColormap(CAT[:max(len(nm), 1)] + ["#DDDDDD"])
        c = np.where((lab >= 0) & (lab < len(nm)), lab, len(nm))
        ax.scatter(uv[:, 0], uv[:, 1], c=c, cmap=cm, vmin=0, vmax=len(nm), s=1.2, linewidths=0, rasterized=True)
        ax.set_title(title, fontsize=9)
        ax.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=CAT[i], label=n) for i, n in enumerate(nm)], fontsize=6, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False)

    if G is not None:
        gn = {int(k): v for k, v in json.loads(str(G["names"])).items()}
        gl = G["label"][fg][o]
        y = np.full(len(gl), K)
        for i, n in gn.items():
            if n in names:
                y[gl == i] = names.index(n)
        cat(axes[0, 0], y, "GT name (grey = other / none)", names)
    lab0 = Z["h0_label"][fg][o]
    h0n = json.loads(str(Z["h0_names"]))
    y0 = np.full(len(lab0), K)
    for i in np.unique(lab0[(lab0 > 0) & (lab0 < 252)]):
        y0[lab0 == i] = names.index(h0n[str(i)]) if h0n.get(str(i)) in names else K
    cat(axes[0, 1], y0, "H0 hard lift (named instances)", names)
    sc = axes[0, 2].scatter(uv[:, 0], uv[:, 1], c=ent, cmap="viridis", vmin=0, vmax=float(np.log(K + 1)), s=1.2, linewidths=0, rasterized=True)
    axes[0, 2].set_title("entropy of p (nats)", fontsize=9)
    fig.colorbar(sc, ax=axes[0, 2], shrink=0.6)
    sc = axes[0, 3].scatter(uv[:, 0], uv[:, 1], c=p[:, -1], cmap="viridis", vmin=0, vmax=1, s=1.2, linewidths=0, rasterized=True)
    axes[0, 3].set_title("p(background / dish)", fontsize=9)
    fig.colorbar(sc, ax=axes[0, 3], shrink=0.6)
    for k in range(min(K, ncol)):
        sc = axes[1, k].scatter(uv[:, 0], uv[:, 1], c=p[:, k], cmap="viridis", vmin=0, vmax=1, s=1.2, linewidths=0, rasterized=True)
        axes[1, k].set_title(f"p({names[k]})", fontsize=9)
    fig.colorbar(sc, ax=axes[1, :], shrink=0.5, label="probability")
    for k in range(K, ncol):
        axes[1, k].axis("off")
    fig.suptitle(f"{scene}: top-down view of the region points (fused cloud, tau 0.5), same scale in every panel", fontsize=9)
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"{scene}_heat.png"
    fig.savefig(f, dpi=110)
    plt.close(fig)
    return f


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", type=Path, required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    for s in a.scenes.split(","):
        print(scene_fig(a.field, s, a.out))


if __name__ == "__main__":
    main()
