#!/usr/bin/env python3
"""Charts of the writeup kit (docs/writeup/FIGURES.md, section "Charts").

One script, one sub-command per chart (c1 ... c12), ``all``, ``data`` (only the
plotted numbers, no matplotlib needed) and ``sources`` (every source file with its
last commit). Each chart is written as PDF and PNG (300 dpi, 15 cm wide, one thesis
column) into docs/writeup/figures/, with <name>.data.csv: every plotted number with
the file, the row selector and the column it came from. The test
pipeline/tests/test_writeup_figs.py re-reads those sources with plain pandas and
compares.

Only committed files are read (the kit's table CSVs first; a study's own result file
only where no kit table holds the numbers). The script refuses to run when a source
file has uncommitted changes.

The colour of a series is fixed once, here, and used by every chart: the estimators
of the volume stage (ESTIMATOR_COLOUR), the arms of the first sealed test
(ARM_COLOUR), the terms of the calorie decomposition (TERM_COLOUR) and the ordered
quantities (RAMP3, RAMP5, one hue, light to dark). Sets have no colour of their own:
they are told apart by position and labels.

Run from the repository root with an environment that has numpy, pandas and
matplotlib (on the development machine: the venv with the matplotlib shim, see
docs/writeup/FIGURES.md):

    PYTHONPATH=pipeline:pipeline/tools:. python3 pipeline/tools/writeup_figs.py all
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
FIGDIR = REPO / "docs" / "writeup" / "figures"
TAB = "docs/writeup/tables/"
NOISE = "results/fullplates/noise/"
WIDTH_IN = 5.9  # 15 cm, one thesis column
DPI = 300
ROW_IN = 0.16  # height of one row of a forest plot, inches

# ------------------------------------------------------------------ fixed mappings
INK = "#222222"
MUTED = "#6B6B6B"
GRID = "#E4E4E4"
ZEBRA = "#F5F5F5"
AXIS = "#9A9A9A"

# estimators of the volume stage: reader's name -> internal label of the source tables
ESTIMATORS = ("shipped gate", "space carving", "plane closing", "the blend")
ESTIMATOR_CODE = {"shipped gate": "R0", "space carving": "CV", "plane closing": "C2", "the blend": "C1"}
ESTIMATOR_COLOUR = {  # Okabe-Ito; the shipped gate is the neutral reference
    "shipped gate": "#5E5E5E",
    "space carving": "#E69F00",
    "plane closing": "#0072B2",
    "the blend": "#009E73",
}
# arms of the first sealed test (chart 7): shipped package grey, new package vermilion,
# new package with the shipped namer sky blue; filled marker = low-ring capture
ARMS = ("shipped pipeline", "capture only", "package only", "frozen configuration 1",
        "frozen configuration 1 with the shipped namer")
ARM_CODE = {"shipped pipeline": "BASE", "capture only": "CAP", "package only": "SEG",
            "frozen configuration 1": "FROZEN1", "frozen configuration 1 with the shipped namer": "NAM8"}
ARM_COLOUR = {"shipped pipeline": "#5E5E5E", "capture only": "#5E5E5E", "package only": "#D55E00",
              "frozen configuration 1": "#D55E00", "frozen configuration 1 with the shipped namer": "#56B4E9"}
ARM_LOW_RING = {"shipped pipeline": False, "capture only": True, "package only": False,
                "frozen configuration 1": True, "frozen configuration 1 with the shipped namer": True}
# terms of the calorie decomposition (chart 8)
TERM_COLOUR = {"volume term": "#56B4E9", "calories-per-millilitre term": "#CC79A7",
               "cross term": "#D55E00", "signed error of the plate": INK}
# ordered quantities: one hue (purple), light to dark
RAMP3 = ("#9E9AC8", "#6A51A3", "#3F007D")
RAMP5 = ("#A39EC9", "#8579B8", "#6A51A3", "#53288F", "#3F007D")
# evidence label -> marker shape (a label is also in every panel title)
LABEL_MARKER = {"sealed test": "s", "development": "o", "exploratory": "^"}


# ------------------------------------------------------------------ sources and data
@dataclass(frozen=True)
class Num:
    """A number with the place it came from: file, row selector, column."""

    v: float
    path: str
    filt: str
    col: str


class Sources:
    def __init__(self):
        self._df: dict[str, pd.DataFrame] = {}

    def frame(self, path: str) -> pd.DataFrame:
        if path not in self._df:
            self._df[path] = pd.read_csv(REPO / path)
        return self._df[path]

    def num(self, path: str, col: str, **filt) -> Num:
        d = self.frame(path)
        m = np.ones(len(d), dtype=bool)
        for k, v in filt.items():
            m &= (d[k].astype(str) == str(v)).to_numpy()
        if int(m.sum()) != 1:
            raise KeyError(f"{path}: {filt} selects {int(m.sum())} rows")
        return Num(float(d.loc[m, col].iloc[0]), path, ";".join(f"{k}={v}" for k, v in filt.items()), col)


@dataclass
class Mark:
    panel: str
    row: str
    series: str
    nums: dict
    colour: str = ""
    marker: str = ""
    label: str = ""
    flag: str = ""  # e.g. "held-out" for a family of the held-out set


@dataclass
class Chart:
    name: str
    label: str  # evidence label of the whole chart
    marks: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def add(self, panel, row, series, colour="", marker="", label=None, flag="", **nums) -> Mark:
        m = Mark(panel, row, series, {k: v for k, v in nums.items() if v is not None}, colour, marker,
                 label or self.label, flag)
        self.marks.append(m)
        return m

    def rows(self) -> list[dict]:
        out = []
        for m in self.marks:
            for q, n in m.nums.items():
                out.append(dict(figure=self.name, panel=m.panel, row=m.row, series=m.series, quantity=q,
                                value=n.v, source_file=n.path, source_filter=n.filt, source_col=n.col,
                                colour=m.colour, marker=m.marker, label=m.label, flag=m.flag))
        return out

    def sources(self) -> list[str]:
        return sorted({n.path for m in self.marks for n in m.nums.values()} | set(self.meta.get("extra_sources", [])))

    def index(self) -> dict:
        return {(m.panel, m.row, m.series): m for m in self.marks}


def check_committed(paths, repo: Path = REPO) -> None:
    """Refuse to go on when a source has uncommitted changes or is not tracked."""
    paths = sorted(set(paths))
    out = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--", *paths],
                         capture_output=True, text=True, check=True).stdout
    if out.strip():
        raise SystemExit("refusing to run: uncommitted changes in sources:\n" + out)
    tracked = set(subprocess.run(["git", "-C", str(repo), "ls-files", "--", *paths], capture_output=True,
                                 text=True, check=True).stdout.split())
    missing = [p for p in paths if p not in tracked]
    if missing:
        raise SystemExit("refusing to run: sources not tracked by git: " + ", ".join(missing))


def last_commit(path: str, repo: Path = REPO) -> str:
    return subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%h", "--", path], capture_output=True,
                          text=True, check=True).stdout.strip()


# ------------------------------------------------------------------ drawing helpers
def _mpl():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.labelsize": 8.5, "axes.titlesize": 9,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 3, "ytick.major.size": 3, "grid.color": GRID, "grid.linewidth": 0.6,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": DPI, "figure.dpi": 100,
        "axes.spines.top": False, "axes.spines.right": False,
    })
    return plt


def _fig(ax_h, left, right=0.2, top=0.15, bottom=0.8):
    """A figure of the column width with one axes placed in inches."""
    plt = _mpl()
    fig_h = ax_h + top + bottom
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    ax = fig.add_axes([left / WIDTH_IN, bottom / fig_h, (WIDTH_IN - left - right) / WIDTH_IN, ax_h / fig_h])
    return fig, ax


def _style_forest(ax, xlim, xlabel):
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    ax.set_axisbelow(True)
    ax.xaxis.grid(True)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)


def _hpoint(ax, y, m, ms=5.0, hollow=False, lw=1.3, zorder=4, v_key="value", lo_key="lo", hi_key="hi"):
    """A dot with its interval on row y (x = value)."""
    v = m.nums[v_key].v
    lo, hi = m.nums.get(lo_key), m.nums.get(hi_key)
    if lo is not None and hi is not None and np.isfinite(lo.v) and np.isfinite(hi.v):
        ax.hlines(y, lo.v, hi.v, colors=m.colour, linewidth=lw, zorder=zorder - 1)
    ax.plot([v], [y], linestyle="none", marker=m.marker or "o", markersize=ms,
            markerfacecolor="white" if hollow else m.colour, markeredgecolor=m.colour if hollow else "white",
            markeredgewidth=1.2 if hollow else 0.7, zorder=zorder)


def _row_y(gi, k, n_series):
    return -(gi * (n_series + 1) + k)


def _group_frame(ax, n_groups, n_series, titles, label_x=-0.02, zebra=True):
    """Zebra bands and the left-hand labels (bold title, muted subtitle) of the groups of a forest plot."""
    for gi, (title, sub) in enumerate(titles):
        top = _row_y(gi, 0, n_series) + 0.6
        bot = _row_y(gi, n_series - 1, n_series) - 0.6
        if zebra and gi % 2 == 1:
            ax.axhspan(bot, top, facecolor=ZEBRA, edgecolor="none", zorder=0)
        if label_x is not None:
            yc = (top + bot) / 2
            ax.text(label_x, yc + 0.05, title, transform=ax.get_yaxis_transform(), ha="right", va="bottom",
                    fontsize=8, fontweight="bold", linespacing=1.1)
            ax.text(label_x, yc - 0.05, sub, transform=ax.get_yaxis_transform(), ha="right", va="top",
                    fontsize=8, color=MUTED, linespacing=1.1)
    rows_total = n_groups * (n_series + 1) - 1
    ax.set_ylim(-(rows_total - 1) - 0.7, 0.7)


def _estimator_legend(fig, x=0.5, y=1.0, loc="upper center"):
    from matplotlib.lines import Line2D

    h = [Line2D([], [], linestyle="none", marker="o", markersize=5.5, markerfacecolor=ESTIMATOR_COLOUR[e],
                markeredgecolor="white", label=e) for e in ESTIMATORS]
    fig.legend(handles=h, loc=loc, bbox_to_anchor=(x, y), ncol=4, frameon=False, handletextpad=0.2,
               columnspacing=1.4)


def save_figure(fig, name: str, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.png", dpi=DPI)
    fig.savefig(out / f"{name}.pdf")
    _mpl().close(fig)


# ------------------------------------------------------------------ chart 1
T1 = TAB + "volume_t1_true_masks_T2.csv"
C1_GROUPS = [  # cell, title, sensor model
    ("A_T2_ip", "First sealed set,\nheld-out families excluded", "iPhone model"),
    ("A_T2_v3b", "First sealed set,\nheld-out families excluded", "second sensor model"),
    ("B_T2_ip", "Train development plates", "iPhone model"),
    ("B_T2_v3b", "Train development plates", "second sensor model"),
    ("C_T2_ip", "Validation plates", "iPhone model"),
    ("D_T2_ip", "Older development plates", "iPhone model"),
]


def _est_nums(S, path, cell, code, v_col, lo_col, hi_col, key="cell"):
    f = {key: cell, "arm": code}
    return dict(value=S.num(path, v_col, **f), lo=S.num(path, lo_col, **f), hi=S.num(path, hi_col, **f))


def build_c1(S: Sources) -> Chart:
    ch = Chart("c01_estimators_true_masks", "development")
    gate = {c: S.num(T1, "median_error_pct", cell=c, arm="R0").v for c, _, _ in C1_GROUPS}
    order = sorted(C1_GROUPS, key=lambda g: gate[g[0]])
    for cell, title, sensor in order:
        for est in ESTIMATORS:
            nums = _est_nums(S, T1, cell, ESTIMATOR_CODE[est], "median_error_pct", "median_error_scene_lo",
                             "median_error_scene_hi")
            if est == "shipped gate":
                nums["n_plates"] = S.num(T1, "n_plates", cell=cell, arm="R0")
                nums["n_items"] = S.num(T1, "n_items", cell=cell, arm="R0")
            ch.add("main", cell, est, ESTIMATOR_COLOUR[est], LABEL_MARKER["development"], **nums)
    ch.meta["groups"] = order
    return ch


def _group_titles(ch, groups, panel="main"):
    idx = ch.index()
    out = []
    for cell, title, sensor in groups:
        g = idx[(panel, cell, "shipped gate")]
        out.append((title, f"{sensor}\n{int(g.nums['n_plates'].v)} plates · {int(g.nums['n_items'].v)} items"))
    return out


def draw_c1(ch: Chart):
    groups, S = ch.meta["groups"], len(ESTIMATORS)
    idx = ch.index()
    rows_total = len(groups) * (S + 1) - 1
    fig, ax = _fig(rows_total * ROW_IN, left=2.1, right=0.15, top=0.15, bottom=0.95)
    _style_forest(ax, (0, 36), "Median per-item volume error, %")
    ax.set_xticks(range(0, 36, 5))
    _group_frame(ax, len(groups), S, _group_titles(ch, groups))
    for gi, (cell, _, _) in enumerate(groups):
        for k, est in enumerate(ESTIMATORS):
            m = idx[("main", cell, est)]
            y = _row_y(gi, k, S)
            _hpoint(ax, y, m)
            if gi == 0:  # direct labels on the first group; the other groups keep the order and colours
                right = max(m.nums["value"].v, m.nums["hi"].v if "hi" in m.nums and np.isfinite(m.nums["hi"].v) else 0)
                ax.text(right + 0.9, y, est, va="center", ha="left", fontsize=8, bbox=dict(facecolor="white", edgecolor="none", pad=1.0), zorder=6)
    fig.text(0.012, 0.012, "True masks, low-ring capture. Dot = median of the items; bar = 95 % interval\n"
             "(plates as clusters, scene-clustered). Space carving: no interval in the source.",
             fontsize=8, color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 2
T2C = TAB + "volume_t2_chain_masks.csv"
T2H = TAB + "volume_t2_hold.csv"
C2_ROWS = [  # row key, dev cell, hold cell, title, sensor
    ("iphone", "FIT_main", "HOLD_main", "iPhone model"),
    ("second", "FIT_v3b_nom", "HOLD_v3b_nom", "Second sensor model"),
    ("val", "VAL", None, "Validation plates,\niPhone model"),
]


def build_c2(S: Sources) -> Chart:
    ch = Chart("c02_estimators_chain_masks", "development")
    for key, dev, hold, _ in C2_ROWS:
        for panel, cell, path in (("development families", dev, T2C), ("held-out families", hold, T2H)):
            if cell is None:
                continue
            for est in ESTIMATORS:
                nums = _est_nums(S, path, cell, ESTIMATOR_CODE[est], "median_error_pct", "median_error_scene_lo",
                                 "median_error_scene_hi")
                if est == "shipped gate":
                    for q in ("n_plates", "n_items", "n_found"):
                        nums[q] = S.num(path, q, cell=cell, arm="R0")
                ch.add(panel, key, est, ESTIMATOR_COLOUR[est], LABEL_MARKER["development"], **nums)
    return ch


def draw_c2(ch: Chart):
    S = len(ESTIMATORS)
    idx = ch.index()
    n_groups = len(C2_ROWS)
    rows_total = n_groups * (S + 1) - 1
    plt = _mpl()
    left, gap, right, top, bottom = 1.55, 0.3, 0.12, 0.95, 0.78
    ax_h = rows_total * ROW_IN
    fig_h = ax_h + top + bottom
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    w = (WIDTH_IN - left - gap - right) / 2
    axes = []
    for j in range(2):
        x0 = left + j * (w + gap)
        axes.append(fig.add_axes([x0 / WIDTH_IN, bottom / fig_h, w / WIDTH_IN, ax_h / fig_h]))
    titles = {
        "development families": ("Development families", "first sealed set minus the held-out\nfamilies, and validation plates"),
        "held-out families": ("Held-out families", "scored once after the decision"),
    }
    for j, panel in enumerate(("development families", "held-out families")):
        ax = axes[j]
        _style_forest(ax, (0, 36), "Median per-item volume error, %")
        ax.set_xticks(range(0, 36, 10))
        labels = []
        for key, dev, hold, t in C2_ROWS:
            g = idx.get((panel, key, "shipped gate"))
            labels.append((t, "" if g is None else f"{int(g.nums['n_plates'].v)} plates · {int(g.nums['n_items'].v)} items"))
        _group_frame(ax, n_groups, S, labels, label_x=-0.03 if j == 0 else None)
        t, s = titles[panel]
        if panel == "held-out families":
            g = idx[(panel, "iphone", "shipped gate")]
            s += f"\n{int(g.nums['n_plates'].v)} plates · {int(g.nums['n_items'].v)} items"
        ax.text(0, 1.17, t, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom")
        ax.text(0, 1.155, s, transform=ax.transAxes, fontsize=8, color=MUTED, va="top", linespacing=1.1)
        for gi, (key, _, _, _) in enumerate(C2_ROWS):
            if (panel, key, "shipped gate") not in idx:
                ax.text(0.5, _row_y(gi, (S - 1) / 2, S), "none on the\nvalidation plates", ha="center",
                        va="center", fontsize=8, color=MUTED, transform=ax.get_yaxis_transform())
                continue
            gate = idx[(panel, key, "shipped gate")].nums["value"].v
            ax.vlines(gate, _row_y(gi, S - 1, S) - 0.45, _row_y(gi, 0, S) + 0.45, colors=ESTIMATOR_COLOUR["shipped gate"],
                      linewidth=0.9, zorder=2)
            for k, est in enumerate(ESTIMATORS):
                _hpoint(ax, _row_y(gi, k, S), idx[(panel, key, est)])
    _estimator_legend(fig, x=0.5, y=1.0)
    fig.text(0.012, 0.012, "Chain's own masks, low-ring capture. Vertical line = the shipped gate's median\n"
             "of the same plates. Bar = 95 % interval, scene-clustered; none for space carving.",
             fontsize=8, color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 3
T3B = TAB + "volume_t3_band_true_masks.csv"
BANDS = ("<10", "10-20", "20-40", "40-80", ">=80")
BAND_TEXT = {"<10": "below 10 mL", "10-20": "10 to 20 mL", "20-40": "20 to 40 mL", "40-80": "40 to 80 mL",
             ">=80": "80 mL and above"}
POOL_SUB = "first sealed set without the held-out families + train development plates"
C3_PANELS = (("FIT_T2_ip", "Pooled decision plates, iPhone model", POOL_SUB),
             ("FIT_T2_v3b", "Pooled decision plates, second sensor model", POOL_SUB),
             ("C_T2_ip", "Validation plates, iPhone model", "no item below 10 mL"))


def build_c3(S: Sources) -> Chart:
    ch = Chart("c03_error_by_volume_band", "development")
    d = S.frame(T3B)
    for cell, _, _ in C3_PANELS:
        for band in BANDS:
            if not ((d["cell"] == cell) & (d["band_ml"].astype(str) == band)).any():
                continue
            for est in ESTIMATORS:
                code = ESTIMATOR_CODE[est]
                f = dict(cell=cell, band_ml=band)
                nums = dict(value=S.num(T3B, f"{code}_median_error_pct", **f), lo=S.num(T3B, f"{code}_scene_lo", **f),
                            hi=S.num(T3B, f"{code}_scene_hi", **f))
                if est == "shipped gate":
                    nums["n_items"] = S.num(T3B, "n_items", **f)
                    nums["n_plates"] = S.num(T3B, "n_plates", **f)
                ch.add(cell, band, est, ESTIMATOR_COLOUR[est], LABEL_MARKER["development"], **nums)
    return ch


def draw_c3(ch: Chart):
    plt = _mpl()
    from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

    idx = ch.index()
    n_p, ph, gap = len(C3_PANELS), 1.5, 0.78
    top, bottom, left, right = 0.85, 1.3, 0.7, 0.15
    fig_h = top + bottom + n_p * ph + (n_p - 1) * gap
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    offs = np.array([-0.27, -0.09, 0.09, 0.27])
    for pi, (cell, title, sub) in enumerate(C3_PANELS):
        y0 = bottom + (n_p - 1 - pi) * (ph + gap)
        ax = fig.add_axes([left / WIDTH_IN, y0 / fig_h, (WIDTH_IN - left - right) / WIDTH_IN, ph / fig_h])
        ax.set_yscale("log")
        ax.set_ylim(4, 300)
        ax.set_xlim(-0.55, 4.55)
        ax.yaxis.set_major_locator(FixedLocator([5, 10, 20, 50, 100, 200]))
        ax.yaxis.set_major_formatter(FixedFormatter(["5", "10", "20", "50", "100", "200"]))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_axisbelow(True)
        ax.yaxis.grid(True)
        ticks = []
        for band in BANDS:
            g = idx.get((cell, band, "shipped gate"))
            ticks.append(f"{BAND_TEXT[band]}\n" + ("no items" if g is None else f"{int(g.nums['n_items'].v)} items"))
        ax.set_xticks(range(len(BANDS)))
        ax.set_xticklabels(ticks)
        for k, est in enumerate(ESTIMATORS):
            xs, vs = [], []
            for bi, band in enumerate(BANDS):
                m = idx.get((cell, band, est))
                if m is not None:
                    xs.append(bi + offs[k])
                    vs.append(m.nums["value"].v)
            ax.plot(xs, vs, color=ESTIMATOR_COLOUR[est], linewidth=0.9, alpha=0.7, zorder=2)
            for bi, band in enumerate(BANDS):
                m = idx.get((cell, band, est))
                if m is None:
                    continue
                x = bi + offs[k]
                lo, hi = m.nums["lo"], m.nums["hi"]
                if np.isfinite(lo.v) and np.isfinite(hi.v):
                    ax.vlines(x, lo.v, hi.v, colors=m.colour, linewidth=1.1, zorder=3)
                ax.plot([x], [m.nums["value"].v], linestyle="none", marker=m.marker, markersize=4.6,
                        markerfacecolor=m.colour, markeredgecolor="white", markeredgewidth=0.6, zorder=4)
        ax.text(0, 1.17, title, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom")
        ax.text(0, 1.04, sub, transform=ax.transAxes, fontsize=8, color=MUTED, va="bottom")
    fig.text(0.02, (bottom + (n_p * ph + (n_p - 1) * gap) / 2) / fig_h, "Median per-item volume error, % (log scale)",
             rotation=90, va="center", ha="center", fontsize=8.5)
    fig.text(left / WIDTH_IN + (WIDTH_IN - left - right) / WIDTH_IN / 2, 0.66 / fig_h, "True volume of the item",
             ha="center", va="center", fontsize=8.5)
    _estimator_legend(fig, x=0.5, y=1.0)
    fig.text(0.012, 0.012, "True masks, low-ring capture. Dot = median of the items; bar = 95 % interval (plates as clusters);\n"
             "space carving has none in the source. Lines join the same estimator across bands.", fontsize=8,
             color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 4
T3F = TAB + "volume_t3_confirm_by_family.csv"
HOLD_FILE = "results/frozen2/hold_families.txt"
FAMILY_SHORT = {
    "Chicken Nugget / Chicken breast / Chicken tender / Chicken thighs / Chicken wings": "Chicken (five cuts)",
    "Peanut butter and jelly sandwiches / Sandwich": "Sandwiches",
    "Cereal bars / Nutrition bars": "Cereal and nutrition bars",
    "Green Bean / Green beans": "Green beans",
}
FROZEN = "frozen configuration 1"


def _norm_family(s: str) -> str:
    return s.lower().replace("_", " ").replace(" / ", "+").replace("/", "+").strip()


def _family_label(name: str) -> str:
    return FAMILY_SHORT.get(name, name[:1].upper() + name[1:].lower())


def build_c4(S: Sources) -> Chart:
    ch = Chart("c04_error_by_family", "exploratory")
    hold = {_norm_family(x) for x in (REPO / HOLD_FILE).read_text().splitlines() if x.strip()}
    vals = {}
    for fam in S.frame(T3F)["family"]:
        f = dict(family=fam)
        flag = "held-out" if _norm_family(fam) in hold else ""
        v = S.num(T3F, "FROZEN1_median_ape", **f)
        vals[fam] = v.v
        ch.add("median error", fam, FROZEN, ARM_COLOUR[FROZEN], LABEL_MARKER["exploratory"], flag=flag, value=v,
               lo=S.num(T3F, "FROZEN1_median_ape_lo", **f), hi=S.num(T3F, "FROZEN1_median_ape_hi", **f),
               n_items=S.num(T3F, "items", **f))
        ch.add("share of summed error", fam, FROZEN, ARM_COLOUR[FROZEN], LABEL_MARKER["exploratory"], flag=flag,
               value=S.num(T3F, "FROZEN1_share_of_sum_ape", **f))
    n_hold = sum(1 for m in ch.marks if m.panel == "median error" and m.flag)
    if n_hold != len(hold):
        raise SystemExit(f"{n_hold} held-out families found in the table, {len(hold)} in {HOLD_FILE}")
    ch.meta["order"] = sorted(vals, key=lambda k: -vals[k])
    ch.meta["extra_sources"] = [HOLD_FILE]
    return ch


def draw_c4(ch: Chart):
    plt = _mpl()
    from matplotlib.lines import Line2D

    idx, order = ch.index(), ch.meta["order"]
    n = len(order)
    colour = ARM_COLOUR[FROZEN]
    row_in, ax_h = 0.185, n * 0.185
    left, w1, gap, w2, top, bottom = 1.95, 2.2, 0.2, 1.3, 0.55, 1.0
    fig_h = ax_h + top + bottom
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    ax1 = fig.add_axes([left / WIDTH_IN, bottom / fig_h, w1 / WIDTH_IN, ax_h / fig_h])
    ax2 = fig.add_axes([(left + w1 + gap) / WIDTH_IN, bottom / fig_h, w2 / WIDTH_IN, ax_h / fig_h], sharey=ax1)
    ys = {fam: -i for i, fam in enumerate(order)}
    for ax in (ax1, ax2):
        ax.set_ylim(-(n - 1) - 0.7, 0.7)
        ax.set_axisbelow(True)
        ax.xaxis.grid(True)
        ax.spines["left"].set_visible(False)
    ax1.set_xlim(0, 200)
    ax1.set_xticks([0, 50, 100, 150, 200])
    ax1.set_xlabel("Median per-item error, %")
    ax2.set_xlim(0, 20)
    ax2.set_xticks([0, 5, 10, 15, 20])
    ax2.set_xlabel("Share of summed error, %")
    ax1.set_yticks([ys[f] for f in order])
    ax1.set_yticklabels([f"{_family_label(f)} ({int(idx[('median error', f, FROZEN)].nums['n_items'].v)})"
                         for f in order])
    ax1.tick_params(axis="y", length=0)
    ax2.tick_params(axis="y", left=False, labelleft=False)
    for fam in order:
        m = idx[("median error", fam, FROZEN)]
        hollow = bool(m.flag)
        _hpoint(ax1, ys[fam], m, hollow=hollow, ms=5.6)
        v = idx[("share of summed error", fam, FROZEN)].nums["value"].v
        ax2.barh(ys[fam], v, height=0.62, facecolor="white" if hollow else colour, edgecolor=colour,
                 linewidth=1.0 if hollow else 0, zorder=3)
    top_fam = order[0]
    v = idx[("share of summed error", top_fam, FROZEN)].nums["value"].v
    ax2.text(v + 0.4, ys[top_fam], f"{v:.1f}", va="center", ha="left", fontsize=8)
    ax1.text(0, 1.02, "Median error of the family", transform=ax1.transAxes, fontsize=9, fontweight="bold", va="bottom")
    ax2.text(0, 1.02, "Share of the sum", transform=ax2.transAxes, fontsize=9, fontweight="bold", va="bottom")
    h = [Line2D([], [], linestyle="none", marker="^", markersize=7, markerfacecolor=colour, markeredgecolor="white",
                label="family used in development"),
         Line2D([], [], linestyle="none", marker="^", markersize=6.5, markerfacecolor="white", markeredgecolor=colour,
                markeredgewidth=1.2, label="held-out family (row quoted from the source)")]
    fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.012, 1.0), ncol=2, frameon=False, handletextpad=0.2,
               columnspacing=1.2)
    fig.text(0.012, 0.012, "Frozen configuration 1 on the first sealed set (iPhone model, the chain's own masks, 27 family\n"
             "units). Bar = 95 % interval, plates as clusters. In brackets: items of the family.\n"
             "Share of the sum = share of the summed absolute percentage errors of the items.", fontsize=8,
             color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 5
DEC = NOISE + "t3b_sigma_deciles.csv"
REAL = NOISE + "t6_real_cells.csv"
SLP = NOISE + "t5_slopes.csv"
HEAD = NOISE + "t4_headroom.csv"
C5_SETS = (("FIT T2 iphone_v2", "iPhone model"), ("FIT T2 lidar_v3b", "second sensor model"))
C5_COL = {"space carving": ("d_c_mm", "d_c"), "plane closing": ("d_p_mm", "d_p")}


def build_c5(S: Sources) -> Chart:
    ch = Chart("c05_carve_layer_vs_noise", "exploratory")
    for sname, _ in C5_SETS:
        for k in range(10):
            f = dict(set=sname, bin_index=k)
            for est, (col, _) in C5_COL.items():
                ch.add(sname, f"decile {k + 1}", est, ESTIMATOR_COLOUR[est], "", value=S.num(DEC, col, **f),
                       x_lo=S.num(DEC, "lo", **f), x_hi=S.num(DEC, "hi", **f), items=S.num(DEC, "items", **f))
        for est, (_, q) in C5_COL.items():
            f = dict(set=sname, quantity=q)
            ch.add(sname, "slope", est, ESTIMATOR_COLOUR[est], "", value=S.num(SLP, "slope", **f),
                   lo=S.num(SLP, "lo", **f), hi=S.num(SLP, "hi", **f), items=S.num(SLP, "items", **f))
        ch.add(sname, "total", "n", "", "", n_items=S.num(HEAD, "items", set=sname),
               n_plates=S.num(HEAD, "plates", set=sname))
    for _, r in S.frame(REAL).iterrows():
        f = dict(scan=r["scan"], item=r["item"])
        for est, (col, _) in C5_COL.items():
            ch.add(C5_SETS[0][0], f"real {r['scan']} {r['item']}", est, ESTIMATOR_COLOUR[est], "D",
                   value=S.num(REAL, col, **f), x=S.num(REAL, "sigma_mm", **f))
    return ch


def draw_c5(ch: Chart):
    plt = _mpl()
    from matplotlib.lines import Line2D

    idx = ch.index()
    left, gap, right, top, bottom = 0.62, 0.35, 0.12, 0.95, 1.25
    ax_h = 3.0
    fig_h = ax_h + top + bottom
    w = (WIDTH_IN - left - gap - right) / 2
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    axes = []
    for j, (sname, nice) in enumerate(C5_SETS):
        ax = fig.add_axes([(left + j * (w + gap)) / WIDTH_IN, bottom / fig_h, w / WIDTH_IN, ax_h / fig_h],
                          sharey=axes[0] if axes else None)
        axes.append(ax)
        ax.set_xlim(0, 20)
        ax.set_ylim(-5.2, 7.6)
        ax.set_yticks([-4, -2, 0, 2, 4, 6])
        ax.set_axisbelow(True)
        ax.yaxis.grid(True)
        ax.axhline(0, color=AXIS, linewidth=0.8, zorder=1)
        ax.vlines(12, -5.2, 5.5, colors=ESTIMATOR_COLOUR["shipped gate"], linewidth=0.9, zorder=1)
        ax.text(12.3, -3.0, "gate: plane\nclosing above\n12 mm", fontsize=8, color=MUTED, va="center", ha="left",
                linespacing=1.1)
        ax.set_xlabel("Scan's own noise estimate, mm")
        for k in range(10):
            for est in ESTIMATORS[1:3]:
                m = idx[(sname, f"decile {k + 1}", est)]
                ax.hlines(m.nums["value"].v, m.nums["x_lo"].v, m.nums["x_hi"].v, colors=m.colour, linewidth=2.6,
                          zorder=3)
        n = idx[(sname, "total", "n")]
        ax.text(0, 1.17, nice, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom")
        ax.text(0, 1.155, f"exploratory read-out\n{int(n.nums['n_items'].v)} items on {int(n.nums['n_plates'].v)} plates",
                transform=ax.transAxes, fontsize=8, color=MUTED, va="top", linespacing=1.1)
        sc, pc = idx[(sname, "slope", "space carving")], idx[(sname, "slope", "plane closing")]

        def fmt(m):
            return f"{m.nums['value'].v:.2f} [{m.nums['lo'].v:.2f}, {m.nums['hi'].v:.2f}]".replace("-", "−")

        ax.text(0.03, 0.985, "slope on the noise estimate, mm per mm\n" f"space carving {fmt(sc)}\n"
                f"plane closing {fmt(pc)}", transform=ax.transAxes, fontsize=8, va="top", ha="left", linespacing=1.15)
    for (key, m) in [(k, m) for k, m in idx.items() if k[1].startswith("real ")]:
        ax = axes[0]
        ax.plot([m.nums["x"].v], [m.nums["value"].v], linestyle="none", marker="D", markersize=5.2,
                markerfacecolor=m.colour, markeredgecolor="white", markeredgewidth=0.7, zorder=5)
    axes[0].set_ylabel("Excess layer over the footprint, mm")
    plt.setp(axes[1].get_yticklabels(), visible=False)
    h = [Line2D([], [], color=ESTIMATOR_COLOUR[e], linewidth=2.6, label=e) for e in ESTIMATORS[1:3]]
    h.append(Line2D([], [], linestyle="none", marker="D", markersize=5.2, markerfacecolor=ESTIMATOR_COLOUR["shipped gate"],
                    markeredgecolor="white", label="real scans (kiwi, sweet potato)"))
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, handletextpad=0.4,
               columnspacing=1.4)
    fig.text(0.012, 0.012, "Low-ring capture, true masks. A bar is the median of one decile of the noise estimate\n"
             "and spans that decile. Diamonds: the two real scans (4 items, one diamond per estimator;\n"
             "iPhone panel only). Slope: Theil-Sen over the items below 12 mm; interval: 95 %,\n"
             "scenes as clusters, 2000 draws.",
             fontsize=8, color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 6
T5L = TAB + "volume_t5_pose_ladder.csv"
T5B = TAB + "volume_t5_error_budget.csv"
T5C = TAB + "volume_t5_budget_change.csv"
LADDER = (("B", "shipped poses"), ("P", "true poses"), ("NP", "true poses and clean depth"))
RUNG_COLOUR = dict(zip([n for _, n in LADDER], RAMP3[::-1]))  # darker = further from the ideal input
COMPONENT_NAME = {
    "support": "support height", "top": "visible top surface", "side": "visible side surface",
    "bottom_vis": "visible down-facing surface", "hidden": "hidden underside and sides",
    "neighbour": "touching neighbour's volume", "far": "far pixels (mask contamination)", "deep": "carved too deep",
    "shell": "shell correction", "mesh_closing": "mesh closing", "hidden_model": "hidden-volume subtraction",
    "residual": "discretisation residual", "TOTAL": "total volume error",
}
GROUP_NAME = {
    "surface (top, side, bottom_vis, shell)": "surface (top, side, down-facing, shell)",
    "hidden (hidden, hidden_model)": "hidden underside (and subtraction)",
    "contamination (far, neighbour, deep)": "contamination (far, neighbour, deep)",
    "support": "support height", "mesh_closing and residual": "mesh closing and residual",
    "total (signed volume error)": "total (signed volume error)",
}
STEPS = (("B_to_P", "shipped to true poses", RUNG_COLOUR["shipped poses"]),
         ("P_to_NP", "true poses to clean depth", RUNG_COLOUR["true poses"]))


def build_c6(S: Sources) -> Chart:
    ch = Chart("c06_pose_ladder_budget", "development")
    for code, name in LADDER:
        f = dict(rung=code)
        ch.add("ladder", name, name, RUNG_COLOUR[name], LABEL_MARKER["development"],
               value=S.num(T5L, "strict_median_error_pct", **f), lo=S.num(T5L, "error_lo", **f),
               hi=S.num(T5L, "error_hi", **f), n_items=S.num(T5L, "n_items", **f), n_scenes=S.num(T5L, "n_scenes", **f))
    d = S.frame(T5B)
    comp = d[d["meaning"] != "component group"]
    vals = {}
    for _, r in comp.iterrows():
        f = dict(component=r["component"], meaning=r["meaning"])
        name = COMPONENT_NAME[r["component"]]
        v = S.num(T5B, "median_pct_of_true", **f)
        vals[r["component"]] = v.v
        ch.add("budget", name, name, RUNG_COLOUR["shipped poses"], LABEL_MARKER["development"], value=v,
               lo=S.num(T5B, "pct_lo", **f), hi=S.num(T5B, "pct_hi", **f))
    ch.meta["components"] = ["TOTAL"] + sorted([c for c in vals if c != "TOTAL"], key=lambda c: -vals[c])
    for g in S.frame(T5C)["group"]:
        for col, name, colour in STEPS:
            f = dict(group=g)
            ch.add("change", GROUP_NAME[g], name, colour, LABEL_MARKER["development"],
                   value=S.num(T5C, f"{col}_median_pct", **f), lo=S.num(T5C, f"{col}_lo", **f),
                   hi=S.num(T5C, f"{col}_hi", **f))
    ch.meta["groups"] = [GROUP_NAME[g] for g in S.frame(T5C)["group"]]
    return ch


def draw_c6(ch: Chart):
    plt = _mpl()
    from matplotlib.lines import Line2D

    idx = ch.index()
    comps = [COMPONENT_NAME[c] for c in ch.meta["components"]]
    groups = ch.meta["groups"]
    left, right, bottom = 2.5, 0.2, 1.1
    h_a, h_b, h_c = 0.66, 2.25, 1.8
    a_title, a_leg = 0.5, 0.3  # room above an axes for title and subtitle; for the legend of the last panel
    gap_ab = 0.45 + a_title
    gap_bc = 0.45 + a_title + a_leg
    top = a_title + 0.05
    fig_h = bottom + h_c + gap_bc + h_b + gap_ab + h_a + top
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    wfrac = (WIDTH_IN - left - right) / WIDTH_IN

    def panel(y_bottom, h, title, sub, extra=0.0):
        ax = fig.add_axes([left / WIDTH_IN, y_bottom / fig_h, wfrac, h / fig_h])
        ax.set_axisbelow(True)
        ax.xaxis.grid(True)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        yt = y_bottom + h + extra
        fig.text(0.012, (yt + 0.2) / fig_h, title, fontsize=9, fontweight="bold", va="bottom")
        fig.text(0.012, (yt + 0.17) / fig_h, sub, fontsize=8, color=MUTED, va="top")
        return ax

    # (a) the ladder
    n_items = [int(idx[("ladder", n, n)].nums["n_items"].v) for _, n in LADDER]
    n_scen = int(idx[("ladder", LADDER[0][1], LADDER[0][1])].nums["n_scenes"].v)
    ya = bottom + h_c + gap_bc + h_b + gap_ab
    ax = panel(ya, h_a, "Pose ladder", f"strict median error, true masks and names; {n_items[0]}, {n_items[1]} and "
                                       f"{n_items[2]} items in {n_scen} development scenes")
    ax.set_xlim(0, 26)
    ax.set_ylim(-2.6, 0.6)
    ax.set_xlabel("Median per-item volume error, %")
    ax.set_yticks([0, -1, -2])
    ax.set_yticklabels([n for _, n in LADDER])
    for i, (_, name) in enumerate(LADDER):
        _hpoint(ax, -i, idx[("ladder", name, name)], ms=5.8, lw=1.5)
    # (b) the budget at the shipped poses
    yb = bottom + h_c + gap_bc
    ax = panel(yb, h_b, "Error budget at the shipped poses",
               "contribution of each component to the volume error; the medians do not add up")
    ax.set_xlim(-14, 22)
    ys = {c: (0 if i == 0 else -(i + 0.6)) for i, c in enumerate(comps)}
    ax.set_ylim(-(len(comps) - 1) - 0.6 - 0.7, 0.7)
    ax.axvline(0, color=AXIS, linewidth=0.8, zorder=1)
    ax.set_xlabel("Median over items, % of the true volume")
    ax.set_yticks([ys[c] for c in comps])
    ax.set_yticklabels(comps)
    for lab in ax.get_yticklabels():
        if lab.get_text() == COMPONENT_NAME["TOTAL"]:
            lab.set_fontweight("bold")
    for c in comps:
        _hpoint(ax, ys[c], idx[("budget", c, c)], ms=6.8 if c == COMPONENT_NAME["TOTAL"] else 4.8)
    # (c) the change along the ladder
    ax = panel(bottom, h_c, "Change of the budget along the ladder", "paired change of each component group, median over items",
               extra=a_leg)
    ax.set_xlim(-17, 9)
    n = len(groups)
    ax.set_ylim(-(n - 1) - 0.7, 0.7)
    ax.axvline(0, color=AXIS, linewidth=0.8, zorder=1)
    ax.set_xlabel("Change in % of the true volume (negative = smaller)")
    ax.set_yticks([-i for i in range(n)])
    ax.set_yticklabels(groups)
    for i, g in enumerate(groups):
        for off, (_, name, _) in zip((0.17, -0.17), STEPS):
            _hpoint(ax, -i + off, idx[("change", g, name)], ms=4.6, lw=1.2)
    h = [Line2D([], [], linestyle="none", marker="o", markersize=5.5, markerfacecolor=c, markeredgecolor="white",
                label=nm) for _, nm, c in STEPS]
    ax.legend(handles=h, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1, frameon=False, handletextpad=0.2,
              borderaxespad=0.1)
    fig.text(0.012, 0.012, "Development: 40 scenes (plates and bowls), true masks and names, no learned correction.\n"
             "Bars: 95 % interval, scenes as clusters. Darker = further from the ideal input;\n"
             "in the lower panel the colour is that of the rung the step starts from.", fontsize=8, color=MUTED,
             ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 7
T4A = TAB + "volume_t4_arms.csv"
KARM = TAB + "kcal_arms.csv"
KDEC = TAB + "kcal_decomp.csv"
KCAL_ARM = {  # the arm column of the calorie tables
    "shipped pipeline": "shipped pipeline (BASE)",
    "capture only": "shipped pipeline with the low-ring capture (CAP)",
    "package only": "new segmentation and naming, standard capture (SEG)",
    "frozen configuration 1": "frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1)",
    "frozen configuration 1 with the shipped namer": "frozen configuration 1 with the shipped 8B namer (NAM8)",
}
ARM_LABEL = {
    "shipped pipeline": "Shipped pipeline\n(standard capture)",
    "capture only": "Low-ring capture only\n(shipped segmentation, naming)",
    "package only": "New segmentation and naming\nonly (standard capture)",
    "frozen configuration 1": "Frozen configuration 1\n(both changes)",
    "frozen configuration 1 with the shipped namer": "Frozen configuration 1,\nshipped 8B namer",
}


def build_c7(S: Sources) -> Chart:
    ch = Chart("c07_first_sealed_test", "sealed test")
    for arm in ARMS:
        f, fk = dict(arm=ARM_CODE[arm]), dict(arm=KCAL_ARM[arm])
        v = dict(value=S.num(T4A, "median_error_pct", **f), lo=S.num(T4A, "median_error_scene_lo", **f),
                 hi=S.num(T4A, "median_error_scene_hi", **f))
        k = dict(value=S.num(KARM, "ape", **fk), lo=S.num(KARM, "ape_lo", **fk), hi=S.num(KARM, "ape_hi", **fk))
        if arm == ARMS[0]:
            v["n_items"] = S.num(T4A, "n_items", **f)
            v["n_scenes"] = S.num(T4A, "n_scenes", **f)
            k["n_plates"] = S.num(KDEC, "plates", **fk)
        ch.add("volume", arm, arm, ARM_COLOUR[arm], LABEL_MARKER["sealed test"], **v)
        ch.add("calories", arm, arm, ARM_COLOUR[arm], LABEL_MARKER["sealed test"], **k)
    return ch


def draw_c7(ch: Chart):
    plt = _mpl()
    idx = ch.index()
    n = len(ARMS)
    left, gap, right, top, bottom = 1.95, 0.22, 0.12, 0.95, 1.0
    ax_h = n * 0.43
    fig_h = ax_h + top + bottom
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    w = (WIDTH_IN - left - gap - right) / 2
    g, k0 = idx[("volume", ARMS[0], ARMS[0])], idx[("calories", ARMS[0], ARMS[0])]
    panels = (("volume", "Volume error per item",
               f"median, strict;\n{int(g.nums['n_items'].v)} items, {int(g.nums['n_scenes'].v)} plates", (0, 40), range(0, 41, 10)),
              ("calories", "Calorie error per plate",
               f"median;\n{int(k0.nums['n_plates'].v)} plates with a calorie truth", (0, 60), range(0, 61, 20)))
    axes = []
    for j, (panel, title, sub, xlim, xticks) in enumerate(panels):
        ax = fig.add_axes([(left + j * (w + gap)) / WIDTH_IN, bottom / fig_h, w / WIDTH_IN, ax_h / fig_h],
                          sharey=axes[0] if axes else None)
        axes.append(ax)
        ax.set_xlim(*xlim)
        ax.set_xticks(list(xticks))
        ax.set_ylim(-(n - 1) - 0.6, 0.6)
        ax.set_axisbelow(True)
        ax.xaxis.grid(True)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("Median error, %")
        ref = idx[(panel, ARMS[0], ARMS[0])].nums["value"].v
        ax.vlines(ref, -(n - 1) - 0.5, 0.5, colors=ARM_COLOUR[ARMS[0]], linewidth=0.9, zorder=2)
        for i, arm in enumerate(ARMS):
            _hpoint(ax, -i, idx[(panel, arm, arm)], hollow=not ARM_LOW_RING[arm], ms=6.0, lw=1.5)
        ax.text(0, 1.17, title, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom")
        ax.text(0, 1.155, sub, transform=ax.transAxes, fontsize=8, color=MUTED, va="top", linespacing=1.1)
    axes[0].set_yticks([-i for i in range(n)])
    axes[0].set_yticklabels([ARM_LABEL[a] for a in ARMS])
    axes[0].tick_params(axis="y", length=0)
    axes[1].tick_params(axis="y", length=0, labelleft=False)
    fig.text(0.012, (fig_h - 0.06) / fig_h, "Sealed test: the registered arms on the first sealed set", fontsize=9,
             fontweight="bold", va="top")
    fig.text(0.012, 0.012, "Filled marker: low-ring capture; hollow: standard capture. Grey: shipped segmentation and\n"
             "naming; vermilion: new package; sky blue: new package with the shipped namer. Vertical\n"
             "line: the shipped pipeline's value. Bar: 95 % interval, plates as clusters.", fontsize=8, color=MUTED,
             ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ grouped forest plots (charts 8, 10, 11)
def _forest_grouped(ch, groups, series_list, titles, xlim, xticks, xlabel, footnote, left=2.2, zero=False, ms=5.0,
                    panel="main", label_first=True, bottom=1.0):
    """Rows of dots with bars, in groups; direct labels on the first group; a thin outer bar if the mark has one."""
    S = len(series_list)
    idx = ch.index()
    rows_total = len(groups) * (S + 1) - 1
    fig, ax = _fig(rows_total * ROW_IN, left=left, right=0.15, top=0.15, bottom=bottom)
    _style_forest(ax, xlim, xlabel)
    ax.set_xticks(list(xticks))
    _group_frame(ax, len(groups), S, titles)
    if zero:
        ax.axvline(0, color=AXIS, linewidth=0.8, zorder=1)
    span = xlim[1] - xlim[0]
    for gi, g in enumerate(groups):
        for k, s in enumerate(series_list):
            m = idx[(panel, g, s)]
            y = _row_y(gi, k, S)
            if "lo_outer" in m.nums:
                ax.hlines(y, m.nums["lo_outer"].v, m.nums["hi_outer"].v, colors=m.colour, linewidth=0.8, alpha=0.6,
                          zorder=2)
            _hpoint(ax, y, m, hollow=bool(m.flag), ms=ms)
            if gi == 0 and label_first:
                reach = [m.nums["value"].v] + [m.nums[q].v for q in ("hi", "hi_outer")
                                                if q in m.nums and np.isfinite(m.nums[q].v)]
                ax.text(max(reach) + 0.02 * span, y, s, va="center", ha="left", fontsize=8, bbox=dict(facecolor="white", edgecolor="none", pad=1.0), zorder=6)
    fig.text(0.012, 0.012, footnote, fontsize=8, color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 8
TERM_COL = {"volume term": "V", "calories-per-millilitre term": "R", "cross term": "X",
            "signed error of the plate": "signed"}
C8_ARMS = ("shipped pipeline", "capture only", "package only", "frozen configuration 1")
C8_TITLE = {"shipped pipeline": "Shipped pipeline", "capture only": "Low-ring capture only",
            "package only": "New segmentation and\nnaming only", "frozen configuration 1": "Frozen configuration 1"}


def build_c8(S: Sources) -> Chart:
    ch = Chart("c08_kcal_error_decomposition", "exploratory")
    for arm in C8_ARMS:
        f = dict(arm=KCAL_ARM[arm])
        for term, col in TERM_COL.items():
            nums = dict(value=S.num(KDEC, col, **f), lo=S.num(KDEC, f"{col}_lo", **f), hi=S.num(KDEC, f"{col}_hi", **f))
            if term == "volume term":
                nums["plates"] = S.num(KDEC, "plates", **f)
            ch.add("main", arm, term, TERM_COLOUR[term], LABEL_MARKER["exploratory"], **nums)
    return ch


def draw_c8(ch: Chart):
    idx = ch.index()
    titles = [(C8_TITLE[a], f"{int(idx[('main', a, 'volume term')].nums['plates'].v)} plates") for a in C8_ARMS]
    return _forest_grouped(
        ch, list(C8_ARMS), list(TERM_COL), titles, (-50, 50), range(-50, 51, 10),
        "Median over plates, % of the true calories", left=1.75, zero=True, ms=5.6, bottom=1.1,
        footnote="Exploratory, post hoc: first sealed set, the 98 plates with a calorie truth. The signed error is\n"
                 "the sum of the three terms plus missed and spurious items (zero in the median); the medians\n"
                 "of the terms do not add up to it. Bar: 95 % interval, plates as clusters.")


# ------------------------------------------------------------------ chart 9
NC = TAB + "name_cal.csv"
NL = TAB + "name_levels.csv"
NAMING = (  # code in the source, reader's label, kind
    ("N0", "Current naming (reference)", "reference"), ("N1", "Open chooser (Qwen3-VL-32B)", "new"),
    ("N2", "Paid chooser, same shortlist", "new"), ("N3", "Paid free naming", "new"),
    ("N4", "Paid chooser, shortlist + free names", "new"), ("N5", "Open chooser, shortlist + free names", "new"),
    ("X1", "Open chooser, shortlist of 30", "new"), ("X2", "Open free naming alone", "new"),
    ("O1", "Oracle: perfect chooser (exact name)", "oracle"), ("O1p", "Oracle: perfect chooser (same price)", "oracle"),
    ("O2", "Oracle: true names", "oracle"),
)
LEVELS = (("exact", "exact name", RAMP3[0]), ("price", "same price", RAMP3[1]), ("judged", "judged right", RAMP3[2]))
NAME_COLOUR = {"new": "#D55E00", "oracle": INK}


def build_c9(S: Sources) -> Chart:
    ch = Chart("c09_naming_study", "development")
    new = [(c, lab, kind, S.num(NC, "diff", arm=c)) for c, lab, kind in NAMING if kind != "reference"]
    order = [NAMING[0]] + sorted([x[:3] for x in new if x[2] == "new"], key=lambda x: S.num(NC, "diff", arm=x[0]).v) \
        + sorted([x[:3] for x in new if x[2] == "oracle"], key=lambda x: S.num(NC, "diff", arm=x[0]).v)
    for code, lab, kind in order:
        f = dict(arm=code)
        if kind == "reference":
            ch.add("calorie error", lab, lab, "", "", reference_error=S.num(NC, "ape", **f),
                   reference_lo=S.num(NC, "ape_lo", **f), reference_hi=S.num(NC, "ape_hi", **f))
        else:
            ch.add("calorie error", lab, lab, NAME_COLOUR[kind], LABEL_MARKER["development"],
                   value=S.num(NC, "diff", **f), lo=S.num(NC, "diff_lo", **f), hi=S.num(NC, "diff_hi", **f))
        for col, nice, colour in LEVELS:
            nums = dict(value=S.num(NL, col, **f), lo=S.num(NL, f"{col}_lo", **f), hi=S.num(NL, f"{col}_hi", **f))
            if code == "N0" and col == "exact":
                nums["n_items"] = S.num(NL, "n", **f)
            ch.add("levels", lab, nice, colour, LABEL_MARKER["development"], **nums)
    ch.meta["order"] = [(lab, kind) for _, lab, kind in order]
    return ch


def draw_c9(ch: Chart):
    plt = _mpl()
    from matplotlib.lines import Line2D

    idx = ch.index()
    order = ch.meta["order"]
    ys, y = {}, 0.0
    for i, (lab, kind) in enumerate(order):
        if kind == "oracle" and (i == 0 or order[i - 1][1] != "oracle"):
            y -= 0.6  # a gap before the oracles
        ys[lab] = y
        y -= 1.0
    y_min = min(ys.values()) - 0.7
    left, gap, right, top, bottom = 2.3, 0.22, 0.12, 0.95, 0.95
    row = 0.27
    ax_h = (0.7 - y_min) * row
    fig_h = ax_h + top + bottom
    fig = plt.figure(figsize=(WIDTH_IN, fig_h))
    tot = WIDTH_IN - left - gap - right
    ws = [1.85, tot - 1.85]
    xs = [left, left + ws[0] + gap]
    n_items = int(idx[("levels", order[0][0], "exact name")].nums["n_items"].v)
    axes = []
    for j in range(2):
        ax = fig.add_axes([xs[j] / WIDTH_IN, bottom / fig_h, ws[j] / WIDTH_IN, ax_h / fig_h],
                          sharey=axes[0] if axes else None)
        axes.append(ax)
        ax.set_ylim(y_min, 0.7)
        ax.set_axisbelow(True)
        ax.xaxis.grid(True)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    a, b = axes
    a.set_xlim(-24, 20)
    a.set_xticks([-20, -10, 0, 10, 20])
    a.set_xlabel("Points (negative = lower error)")
    a.axvline(0, color=INK, linewidth=0.9, zorder=2)
    b.set_xlim(0, 104)
    b.set_xticks([0, 25, 50, 75, 100])
    b.set_xlabel("Share of items, %")
    a.set_yticks([ys[lab] for lab, _ in order])
    a.set_yticklabels([lab for lab, _ in order])
    b.tick_params(axis="y", length=0, labelleft=False)
    for lab, kind in order:
        yy = ys[lab]
        m = idx[("calorie error", lab, lab)]
        if kind == "reference":
            r = m.nums["reference_error"]
            a.text(0.8, yy, f"{r.v:.1f} %", va="center", ha="left", fontsize=8, color=MUTED)
        else:
            _hpoint(a, yy, m, hollow=kind == "oracle", ms=5.2)
        for off, (_, nice, _) in zip((0.24, 0, -0.24), LEVELS):
            _hpoint(b, yy + off, idx[("levels", lab, nice)], ms=3.8, lw=1.0)
    if any(k == "oracle" for _, k in order):
        first_o = max(ys[l] for l, k in order if k == "oracle")
        for ax in axes:
            ax.axhline(first_o + 0.8, color=GRID, linewidth=0.8, zorder=1)
    a.text(0, 1.17, "Calorie error", transform=a.transAxes, fontsize=9, fontweight="bold", va="bottom")
    a.text(0, 1.155, "per plate; change against\nthe current naming", transform=a.transAxes, fontsize=8, color=MUTED,
           va="top", linespacing=1.1)
    b.text(0, 1.17, "Name accuracy", transform=b.transAxes, fontsize=9, fontweight="bold", va="bottom")
    b.text(0, 1.155, f"{n_items} items, three\nlevels of strictness", transform=b.transAxes, fontsize=8, color=MUTED,
           va="top", linespacing=1.1)
    h = [Line2D([], [], linestyle="none", marker="o", markersize=5.2, markerfacecolor=c, markeredgecolor="white",
                label=nm) for _, nm, c in LEVELS]
    b.legend(handles=h, loc="lower left", bbox_to_anchor=(0.0, -0.0), frameon=False, handletextpad=0.1, fontsize=8,
             borderaxespad=0.2, labelspacing=0.2) if False else fig.legend(
        handles=h, loc="upper right", bbox_to_anchor=(0.99, 1.0), ncol=3, frameon=False, handletextpad=0.1,
        columnspacing=0.8)
    fig.text(0.012, (fig_h - 0.06) / fig_h, "Development", fontsize=9, fontweight="bold", va="top")
    fig.text(0.012, 0.012, "Choice plates of the second naming study. Dot: median difference, or share; bar: 95 %\n"
             "interval, plates as clusters. Vermilion: new naming arms; hollow: oracles, which use the true answer\n"
             "and are never selectable. Left panel: the line at 0 is the current naming; its own median error\n"
             "is printed in its row.", fontsize=8,
             color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ chart 10
SC = TAB + "seg_cost.csv"
C10_SETS = (  # the set column of the source, title, sensor model, flag
    ("validation plates (C)", "Validation plates", "iPhone model", ""),
    ("first sealed set, iPhone LiDAR model, families used for fitting", "First sealed set,\nfitting families",
     "iPhone model", ""),
    ("first sealed set, second sensor model nominal, families used for fitting", "First sealed set,\nfitting families",
     "second sensor model", ""),
    ("first sealed set, iPhone LiDAR model, held-out families (committed table quoted)",
     "First sealed set,\nheld-out families", "iPhone model", "held-out"),
    ("first sealed set, second sensor model nominal, held-out families (committed table quoted)",
     "First sealed set,\nheld-out families", "second sensor model", "held-out"),
)


def build_c10(S: Sources) -> Chart:
    ch = Chart("c10_cost_of_chain_masks", "development")
    for sname, _, _, flag in C10_SETS:
        for est in ESTIMATORS:
            f = dict(set=sname, estimator=f"{est} ({ESTIMATOR_CODE[est]})")
            nums = dict(value=S.num(SC, "diff_scn", **f), lo=S.num(SC, "diff_scn_lo", **f),
                        hi=S.num(SC, "diff_scn_hi", **f), lo_outer=S.num(SC, "diff_fam_lo", **f),
                        hi_outer=S.num(SC, "diff_fam_hi", **f))
            if est == "shipped gate":
                nums["n_items"] = S.num(SC, "n", **f)
            ch.add("main", sname, est, ESTIMATOR_COLOUR[est], LABEL_MARKER["development"], flag=flag, **nums)
    return ch


def draw_c10(ch: Chart):
    idx = ch.index()
    titles = [(t, f"{s}\n{int(idx[('main', k, 'shipped gate')].nums['n_items'].v)} found items")
              for k, t, s, _ in C10_SETS]
    return _forest_grouped(
        ch, [k for k, _, _, _ in C10_SETS], ESTIMATORS, titles, (-6, 10), range(-6, 11, 2),
        "Chain's masks minus true masks, median error in points", left=1.9, zero=True,
        footnote="Development. Positive: the chain's masks cost accuracy. Thick bar: 95 % interval, plates as\n"
                 "clusters; thin line: 95 % interval, food families as clusters. Hollow: held-out families\n"
                 "(rows of a committed table, quoted). Same found items, true masks against the chain's masks.")


# ------------------------------------------------------------------ chart 11
C11_GROUPS = (
    ("C_T2_ip", "Validation plates", "iPhone model"),
    ("B_T2_ip", "Train development plates", "iPhone model"),
    ("B_T2_v3b", "Train development plates", "second sensor model"),
    ("A_T2_ip", "First sealed set,\nheld-out families excluded", "iPhone model"),
    ("A_T2_v3b", "First sealed set,\nheld-out families excluded", "second sensor model"),
)


def build_c11(S: Sources) -> Chart:
    ch = Chart("c11_plate_total_volume_error", "development")
    gate = {c: S.num(T1, "plate_total_median_error_pct", cell=c, arm="R0").v for c, _, _ in C11_GROUPS}
    order = sorted(C11_GROUPS, key=lambda g: gate[g[0]])
    for cell, title, sensor in order:
        for est in ESTIMATORS:
            nums = _est_nums(S, T1, cell, ESTIMATOR_CODE[est], "plate_total_median_error_pct", "plate_total_scene_lo",
                             "plate_total_scene_hi")
            if est == "shipped gate":
                nums["n_plates"] = S.num(T1, "n_plates", cell=cell, arm="R0")
                nums["n_items"] = S.num(T1, "n_items", cell=cell, arm="R0")
            ch.add("main", cell, est, ESTIMATOR_COLOUR[est], LABEL_MARKER["development"], **nums)
    ch.meta["groups"] = order
    return ch


def draw_c11(ch: Chart):
    groups = ch.meta["groups"]
    return _forest_grouped(
        ch, [c for c, _, _ in groups], ESTIMATORS, _group_titles(ch, groups), (0, 30), range(0, 31, 5),
        "Median per-plate total volume error, %", left=2.1,
        footnote="True masks, low-ring capture. Total error of a plate = the error of the summed volume of its\n"
                 "items; dot: median over plates; bar: 95 % interval, plates as clusters.")


# ------------------------------------------------------------------ chart 12
DB = TAB + "dataset_bands.csv"
DS = TAB + "dataset_sets.csv"
BAND_COL = (("below 10", "below 10 mL"), ("10 to 20", "10 to 20 mL"), ("20 to 40", "20 to 40 mL"),
            ("40 to 80", "40 to 80 mL"), ("80 and above", "80 mL and above"))
C12_ROWS = (  # set in dataset_bands, label, how to find the plates (file, filter) or None
    ("Older development plates [D]", "Older development plates", (DS, dict(set="Older development plates [D]"))),
    ("Validation plates [C]", "Validation plates", (DS, dict(set="Validation plates [C]"))),
    ("Train development plates [B]", "Train development plates", (DS, dict(set="Train development plates [B]"))),
    ("First sealed set [A], all items", "First sealed set, all items", (DS, dict(set="First sealed set [A, CONFIRM-1]"))),
    ("  outside the 11 held-out families", "of which outside held-out families", (T1, dict(cell="A_T2_ip", arm="R0"))),
    ("  inside the 11 held-out families [HOLD] (bands only)", "of which inside held-out families",
     (DS, dict(role="never used to fit or select"))),
    ("Single-food set, development objects", "Single foods, development",
     (DS, dict(set="Single-food set, development objects [EASY-single DEV]"))),
    ("Single-food set, held-out objects (bands only)", "Single foods, held-out",
     (DS, dict(set="Single-food set, held-out objects [EASY-single TEST]"))),
)


def build_c12(S: Sources) -> Chart:
    ch = Chart("c12_set_composition", "description")
    for src, label, (pf, pfilt) in C12_ROWS:
        f = dict(set=src)
        plates = S.num(pf, "scenes" if pf == DS else "n_plates", **pfilt)
        for i, (col, nice) in enumerate(BAND_COL):
            nums = dict(value=S.num(DB, col, **f), count=S.num(DB, f"n {col}", **f))
            if i == 0:
                nums["n_items"] = S.num(DB, "items", **f)
                nums["n_plates"] = plates
            ch.add("share", src, nice, RAMP5[i], "", **nums)
    return ch


def draw_c12(ch: Chart):
    plt = _mpl()
    from matplotlib.patches import Patch

    idx = ch.index()
    n = len(C12_ROWS)
    fig, ax = _fig(n * 0.42, left=2.35, right=0.15, top=0.45, bottom=1.0)
    ax.set_xlim(0, 100)
    ax.set_ylim(-(n - 1) - 0.6, 0.6)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Share of the scored items, %")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    for i, (src, label, _) in enumerate(C12_ROWS):
        y, start = -i, 0.0
        for j, (_, nice) in enumerate(BAND_COL):
            v = idx[("share", src, nice)].nums["value"].v
            ax.barh(y, v, left=start, height=0.66, color=RAMP5[j], edgecolor="white", linewidth=0.8, zorder=3)
            if v >= 8:
                ax.text(start + v / 2, y, f"{v:.0f}", ha="center", va="center", fontsize=8,
                        color="white" if j >= 2 else INK, zorder=4)
            start += v
        first = idx[("share", src, BAND_COL[0][1])]
        sub = f"{int(first.nums['n_plates'].v)} plates · {int(first.nums['n_items'].v)} items"
        bold = not label.startswith("of which")
        ax.text(-0.02, y + 0.04, label, transform=ax.get_yaxis_transform(), ha="right", va="bottom", fontsize=8,
                fontweight="bold" if bold else "normal")
        ax.text(-0.02, y - 0.04, sub, transform=ax.get_yaxis_transform(), ha="right", va="top", fontsize=8,
                color=MUTED)
    h = [Patch(facecolor=RAMP5[j], label=nice) for j, (_, nice) in enumerate(BAND_COL)]
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=5, frameon=False, handlelength=1.0,
               handletextpad=0.4, columnspacing=0.9)
    fig.text(0.012, 0.012, "Description of the sets, not a result. Share of each set's scored items per true-volume band;\n"
             "shares below 8 % are not printed. The second sealed set is sealed: its bands are not recorded.\n"
             "Held-out rows: counts only.", fontsize=8, color=MUTED, ha="left", va="bottom", linespacing=1.15)
    return fig


# ------------------------------------------------------------------ registry and command line
CHARTS = {
    "c1": (build_c1, draw_c1),
    "c2": (build_c2, draw_c2),
    "c3": (build_c3, draw_c3),
    "c4": (build_c4, draw_c4),
    "c5": (build_c5, draw_c5),
    "c6": (build_c6, draw_c6),
    "c7": (build_c7, draw_c7),
    "c8": (build_c8, draw_c8),
    "c9": (build_c9, draw_c9),
    "c10": (build_c10, draw_c10),
    "c11": (build_c11, draw_c11),
    "c12": (build_c12, draw_c12),
}
# CHARTS-END (new charts are added above this line)


def write_data(ch: Chart, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{ch.name}.data.csv"
    pd.DataFrame(ch.rows()).to_csv(p, index=False)
    return p


def run(which: list[str], out: Path, draw: bool = True) -> list[Chart]:
    S = Sources()
    charts = [CHARTS[k][0](S) for k in which]
    check_committed([p for ch in charts for p in ch.sources()])
    for k, ch in zip(which, charts):
        write_data(ch, out)
        if draw:
            save_figure(CHARTS[k][1](ch), ch.name, out)
    return charts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="?", default="all", help="c1 ... c12, all, data (numbers only) or sources")
    ap.add_argument("--out", default=str(FIGDIR), help="output folder (default docs/writeup/figures)")
    a = ap.parse_args(argv)
    keys = list(CHARTS)
    if a.what in ("all", "data", "sources"):
        which = keys
    elif a.what in CHARTS:
        which = [a.what]
    else:
        ap.error(f"unknown chart {a.what!r}")
    if a.what == "sources":
        S = Sources()
        for k in which:
            ch = CHARTS[k][0](S)
            for p in ch.sources():
                print(f"{ch.name}\t{p}\t{last_commit(p)}")
        return 0
    charts = run(which, Path(a.out), draw=a.what != "data")
    for ch in charts:
        print("wrote", ch.name, len(ch.rows()), "numbers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
