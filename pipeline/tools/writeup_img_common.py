"""Shared helpers of the process-image scripts (`pipeline/tools/writeup_img_*.py`, list in docs/writeup/FIGURES.md).

No data in this file and no data path: every script takes its input and output paths as arguments. The images these scripts
make show renders of scanned food meshes (MetaFood3D, CC BY-NC 4.0) and are kept OUT of the repository.

Conventions of the scan folders read here (a synthetic scan is written like the capture app's):
  rgb/NNNNNN.jpg 1920x1440, depth/NNNNNN.f32 and smooth_depth/NNNNNN.f32 (float32 little endian, metres, 256x192), conf/NNNNNN.u8
  (0 low, 1 medium, 2 high; 256x192), frames.jsonl (one row per frame: ARKit camera-to-world `transform` as exported, i.e. with the
  simulated pose drift, and the intrinsics), gt.json, gt/depth_clean/NNNNNN.f32 (the clean render, same 256x192 grid),
  gt/masks (item id per pixel, 0 = none), gt/seg_ids (item ids and 254 = the plate), gt/container (255 = plate), gt/points.npz
  (xyz in the ARKit frame of the TRUE poses, label = item id, 254 plate, 252 table).
ARKit camera: +X right, +Y up, the camera looks along -Z; a pixel (u, v) has v pointing down.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------------------------------------------- style
# Okabe-Ito colour-blind-safe set without black, yellow and grey: the six hues pass the all-pairs palette validator of the
# dataviz skill (lightness band, chroma floor, normal-vision floor); the CVD separation of the worst pair (purple vs green,
# 7.6 deutan) is in the 6-8 band that is legal only with a secondary encoding, so every mask panel also carries outlines and
# item numbers. The colour belongs to the ITEM (its true id), never to its rank, and is the same in every panel.
ITEM_COLOURS = ["#E69F00", "#56B4E9", "#009E73", "#0072B2", "#D55E00", "#CC79A7"]   # orange, sky blue, green, blue, vermillion, purple
PLATE_COLOUR = "#8C8C8C"
TABLE_COLOUR = "#D9D9D9"
INK, MUTED, GRID = "#222222", "#666666", "#DDDDDD"
GROUP_COLOURS = {"ring": "#0072B2", "top": "#56B4E9", "low": "#D55E00"}   # capture groups (colour AND marker)
GROUP_MARKERS = {"ring": "o", "top": "s", "low": "^"}
DEPTH_CMAP = "viridis"          # perceptually uniform; near = dark, far = bright
PAGE_W = 6.5                    # inches: width of a thesis text block; every figure is designed at this width


def item_colour(item_id: int) -> str:
    """Colour of the item with true id `item_id` (1-based); the same item has the same colour in every panel and image."""
    return ITEM_COLOURS[(int(item_id) - 1) % len(ITEM_COLOURS)]


def hex_rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255.0


def mpl():
    """matplotlib.pyplot with the common style (Agg, 300 dpi, TrueType fonts in PDF, 7 pt text)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5, "lines.linewidth": 1.0, "axes.spines.top": False, "axes.spines.right": False,
        "figure.dpi": 100, "savefig.dpi": 300, "pdf.fonttype": 42, "ps.fonttype": 42, "figure.facecolor": "white",
        "axes.facecolor": "white", "legend.frameon": False, "image.interpolation": "nearest",
    })
    return plt


def diverging_cmap():
    """Blue - light grey - vermillion (Okabe-Ito blue and vermillion, neutral middle): for signed differences."""
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("bgv", ["#0072B2", "#F2F2F2", "#D55E00"])


def confidence_cmap():
    """Three ordinal steps of one hue (light = low, dark = high confidence)."""
    from matplotlib.colors import ListedColormap
    return ListedColormap(["#DCE9F4", "#6FA8D6", "#0B4F8A"])


def save(fig, out_stem, vector: bool = False) -> list[str]:
    """Write `<stem>.png` (300 dpi) and, for vector content, `<stem>.pdf`. Returns the paths written."""
    out_stem = Path(out_stem)
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    paths = []
    for ext in (["png", "pdf"] if vector else ["png"]):
        p = out_stem.with_suffix("." + ext)
        fig.savefig(p, dpi=300, facecolor="white")
        paths.append(str(p))
    return paths


def panel_label(ax, text, loc="tl", color="white", size=7.5, bg="#00000088"):
    """A small label inside an image panel (corner), on a translucent dark box so it reads on any picture."""
    x, y, ha, va = {"tl": (0.02, 0.98, "left", "top"), "tr": (0.98, 0.98, "right", "top"),
                    "bl": (0.02, 0.02, "left", "bottom"), "br": (0.98, 0.02, "right", "bottom")}[loc]
    ax.text(x, y, text, transform=ax.transAxes, ha=ha, va=va, color=color, fontsize=size,
            bbox=dict(boxstyle="round,pad=0.2", fc=bg, ec="none"))


# ----------------------------------------------------------------------------------------------------------- scan readers
def read_frames(scan_dir) -> list[dict]:
    return [json.loads(line) for line in (Path(scan_dir) / "frames.jsonl").read_text().splitlines() if line.strip()]


def read_json(path) -> dict:
    return json.loads(Path(path).read_text())


def read_f32(path, h: int = 192, w: int = 256) -> np.ndarray:
    return np.fromfile(path, dtype="<f4").reshape(h, w)


def read_u8(path, h: int = 192, w: int = 256) -> np.ndarray:
    return np.fromfile(path, dtype=np.uint8).reshape(h, w)


def rgb_image(scan_dir, idx: int, size: tuple[int, int] | None = None) -> np.ndarray:
    from PIL import Image
    im = Image.open(Path(scan_dir) / "rgb" / f"{idx:06d}.jpg").convert("RGB")
    if size is not None:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im)


def poses_exported(rows) -> np.ndarray:
    """(N, 4, 4) ARKit camera-to-world as exported (with the simulated drift)."""
    return np.array([r["transform"] for r in rows], float)


def poses_true(scan_dir, rows) -> np.ndarray:
    """(N, 4, 4) ARKit camera-to-world of the TRUE render poses of a synthetic scan, in the frame of the exported ones.

    Not stored in the scan folder: regenerated by the repository's `eval.sam3d_synth_drift.gt_poses` (the drift is a seeded random walk whose
    parameters are in gt.json; checked equal to the generator spec's camera path to 1e-12 m for the standard capture). Needs the repository
    on PYTHONPATH (`PYTHONPATH=pipeline:.`)."""
    from eval.sam3d_synth_drift import gt_poses
    return np.array(gt_poses(Path(scan_dir), rows), float)


def project_arkit(T_c2w, K, pts, w: int, h: int):
    """Pixel coordinates (u, v) and depth z (m, along the optical axis) of world points in a camera of the ARKit convention."""
    Ti = np.linalg.inv(T_c2w)
    pc = pts @ Ti[:3, :3].T + Ti[:3, 3]
    z = -pc[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = K[0][0] * pc[:, 0] / z + K[0][2]
        v = -K[1][1] * pc[:, 1] / z + K[1][2]
    return u, v, z


def camera_elevation_azimuth(centres: np.ndarray, target: np.ndarray):
    """Elevation (deg above the horizontal plane through `target`), azimuth (deg) and distance (m) of camera centres seen from `target` (ARKit y up)."""
    d = centres - target
    hd = np.hypot(d[:, 0], d[:, 2])
    return np.degrees(np.arctan2(d[:, 1], hd)), np.degrees(np.arctan2(d[:, 2], d[:, 0])), np.linalg.norm(d, axis=1)


def capture_groups(n_frames: int, n_standard: int = 24, n_ring: int = 20) -> list[str]:
    """Group of each frame of the capture: the first 20 frames are the ring (about 40-55 deg), frames 20-23 look from above (75-90 deg),
    frames 24 and on are the low ring (about 20 deg and lower) added by the low-ring capture."""
    return ["ring" if i < n_ring else "top" if i < n_standard else "low" for i in range(n_frames)]


def plate_geometry(gt: dict):
    """(centre xyz at the table in the ARKit frame, plate radius m) from gt.json."""
    return np.array(gt["table_plane_arkit"]["point"], float), float(gt["container"]["R"])


def item_table(gt: dict) -> list[dict]:
    """The scene's true items: id, name, volume (mL), mass (g), kcal."""
    return [{"id": int(i["id"]), "name": i["name"], "volume_ml": float(i["volume_ml"]), "mass_g": float(i.get("mass_g", float("nan"))),
             "kcal": float(i.get("kcal", float("nan")))} for i in gt["items"]]


def outline(mask: np.ndarray) -> np.ndarray:
    """One-pixel inner outline of a boolean mask (no scipy needed)."""
    m = mask.astype(bool)
    p = np.pad(m, 1)
    inner = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m & ~inner


def overlay_items(rgb: np.ndarray, label: np.ndarray, ids=None, alpha: float = 0.45, draw_outline: bool = True,
                  plate_label: int | None = None) -> np.ndarray:
    """RGB (uint8, HxWx3) with each item id in `label` tinted in its item colour and outlined in white-over-dark; ids absent from `ids` are skipped.
    `plate_label` (e.g. 254) is tinted grey with a lower alpha."""
    out = rgb.astype(float) / 255.0
    uniq = [int(i) for i in np.unique(label) if i != 0] if ids is None else [int(i) for i in ids]
    for i in uniq:
        m = label == i
        if not m.any():
            continue
        c = hex_rgb(PLATE_COLOUR) if (plate_label is not None and i == plate_label) else hex_rgb(item_colour(i))
        a = alpha * 0.5 if (plate_label is not None and i == plate_label) else alpha
        out[m] = out[m] * (1 - a) + c * a
    if draw_outline:
        for i in uniq:
            if plate_label is not None and i == plate_label:
                continue
            m = label == i
            if m.any():
                o = outline(m)
                out[o] = hex_rgb(item_colour(i)) * 0.55
                o2 = outline(m & ~o)
                out[o2] = 1.0
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def number_items(ax, label: np.ndarray, ids=None, scale=1.0, size=6.5):
    """Item numbers at the centre of mass of each mask (secondary encoding next to the colour); `scale` converts mask pixels to axes pixels."""
    uniq = [int(i) for i in np.unique(label) if 0 < i < 200] if ids is None else [int(i) for i in ids]
    for i in uniq:
        yy, xx = np.nonzero(label == i)
        if len(xx) < 20:
            continue
        ax.text(np.median(xx) * scale, np.median(yy) * scale, str(i), ha="center", va="center", fontsize=size, color="white",
                fontweight="bold", bbox=dict(boxstyle="circle,pad=0.12", fc="#000000AA", ec="none"))


def tidy_image_axis(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
