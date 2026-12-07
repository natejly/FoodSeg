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


@dataclass
class Chart:
    name: str
    label: str  # evidence label of the whole chart
    marks: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def add(self, panel, row, series, colour="", marker="", label=None, **nums) -> Mark:
        m = Mark(panel, row, series, {k: v for k, v in nums.items() if v is not None}, colour, marker,
                 label or self.label)
        self.marks.append(m)
        return m

    def rows(self) -> list[dict]:
        out = []
        for m in self.marks:
            for q, n in m.nums.items():
                out.append(dict(figure=self.name, panel=m.panel, row=m.row, series=m.series, quantity=q,
                                value=n.v, source_file=n.path, source_filter=n.filt, source_col=n.col,
                                colour=m.colour, marker=m.marker, label=m.label))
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
                ax.text(right + 0.9, y, est, va="center", ha="left", fontsize=8)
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


# ------------------------------------------------------------------ registry and command line
CHARTS = {
    "c1": (build_c1, draw_c1),
    "c2": (build_c2, draw_c2),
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
