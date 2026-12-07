#!/usr/bin/env python3
"""Tables, generated blocks and charts of the reconstruction chapter of the writeup kit.

Reads COMMITTED result files of the reconstruction track (results/par_recon/...) and writes

  * docs/writeup/tables/par_recon_<name>.csv and .tex (booktabs)   one pair per table
  * the generated blocks of docs/writeup/par_reconstruction.md        between the lines
        <!-- BEGIN GENERATED par:recon_<name> -->   and   <!-- END GENERATED par:recon_<name> -->
  * docs/writeup/tables/par_recon_fig_<name>.csv                      the numbers behind each chart
  * docs/writeup/figures/par_recon_<name>.pdf and .png (300 dpi)      the charts (only with --charts)

Modes (any combination):
  --write            write tables, figure data and the generated blocks of the markdown file
  --charts           draw the charts (needs matplotlib; the tables do not)
  --check            write nothing; exit 1 if a table file, a figure-data file or a generated block differs from what
                     --write would produce, or if a chart file is missing
  --verify-sources   exit 1 if a numeric cell with an interval of the generated tables is not found verbatim in a
                     printed table of a source file (the sources print the same numbers; this is the outside judge
                     of the formatting and of the lookups)
Options: --md PATH (markdown file), --src-root PATH (where the result files are read from; default = the repository),
--out-root PATH (where docs/writeup/tables and docs/writeup/figures are written; default = the repository).

Only the standard library is used for tables, blocks and checks. No number of the tables is typed here: every value is read
from a source file and formatted with the precision the source prints; the few derived values (a product of two printed
columns for chart (iii), medians and quartiles of the per-item layer table, sums of the independent recomputation) are computed
here and say so in the table's notes.  The commit of every source file is `git log -1 --abbrev=8 --format=%h -- <path>`
looked up in the repository this script lives in.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MD_REL = "docs/writeup/par_reconstruction.md"
TAB_REL = "docs/writeup/tables"
FIG_REL = "docs/writeup/figures"
PFX = "par_recon_"

# ------------------------------------------------------------------------------------------------------------ the sources
R1 = "results/par_recon/r1/cells.csv"
R1MD = "results/par_recon/r1/tables.md"
R2A = "results/par_recon/r2a/tables.json"
R2AMD = "results/par_recon/r2a/tables.md"
R3 = "results/par_recon/r3/cells.csv"
R3MD = "results/par_recon/r3/tables.md"
CAT = "results/par_recon/r3/cat/cells_cat.csv"
CATMD = "results/par_recon/r3/cat/tables_cat.md"
LAY = "results/par_recon/r3/layers_items.csv"
LAYMD = "results/par_recon/r3/layers_summary.md"
INDEP = "results/par_recon/r3/indep_check.json"
INDEPTXT = "results/par_recon/r3/indep_check.txt"
GATES = "results/par_recon/r3/gates.json"

# documents and files that the prose of the chapter quotes (the script does not read them, except RECON_MOMENT.md for the
# commits of the declaration and of the dated notes); listed in the Sources block with their commits
PROSE_SOURCES = [
    "docs/RECON_EXTENT.md",
    "docs/RECON_ANATOMY.md",
    "docs/RECON_MOMENT.md",
    "docs/midterm/METHODS.md",
    R1MD, R2AMD, R3MD, CATMD, LAYMD, INDEPTXT,
]
# printed tables that --verify-sources searches
PRINTED = [R1MD, R2AMD, R3MD, CATMD, LAYMD]

CTX = {
    "C1": "true masks, shipped poses",
    "C2": "the pipeline's masks, shipped poses",
    "C3": "true masks, true poses and clean depth",
}
LABEL_DEV = "development"
LABEL_EXP = "exploratory"
INTERVAL = "95 % percentile bootstrap over the 21 food categories, 10000 resamples, seed 20261206"


class Src:
    """Reads files from the source root and remembers which ones were read."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.used: list[str] = []

    def _note(self, rel):
        if rel not in self.used:
            self.used.append(rel)

    def text(self, rel: str) -> str:
        self._note(rel)
        return (self.root / rel).read_text(encoding="utf-8")

    def rows(self, rel: str) -> list[dict]:
        self._note(rel)
        with open(self.root / rel, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def json(self, rel: str):
        self._note(rel)
        return json.loads((self.root / rel).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def commit_of(rel: str) -> str:
    try:
        out = subprocess.run(["git", "log", "-1", "--abbrev=8", "--format=%h", "--", rel], cwd=REPO,
                             capture_output=True, text=True, timeout=120, check=False).stdout.strip()
    except Exception:
        out = ""
    return out or "not committed"


@lru_cache(maxsize=None)
def commit_adding(rel: str) -> str:
    """The oldest commit that added the file."""
    try:
        out = subprocess.run(["git", "log", "--diff-filter=A", "--abbrev=8", "--format=%h", "--", rel], cwd=REPO,
                             capture_output=True, text=True, timeout=120, check=False).stdout.split()
    except Exception:
        out = []
    return out[-1] if out else "not committed"


@lru_cache(maxsize=None)
def commit_introducing(rel: str, needle: str) -> str:
    """The oldest commit after which the text `needle` occurs in the file (git pickaxe)."""
    try:
        out = subprocess.run(["git", "log", "-S" + needle, "--reverse", "--abbrev=8", "--format=%h", "--", rel], cwd=REPO,
                             capture_output=True, text=True, timeout=120, check=False).stdout.split()
    except Exception:
        out = []
    return out[0] if out else "not committed"


# ------------------------------------------------------------------------------------------------------------ formatting
def fx(x: float, nd: int = 1, keep: bool = False) -> str:
    """Fixed decimals. The tables of stages 1 and 3 print a negative zero as zero; those of stage 2a and the layer table keep
    the sign (keep=True), as their sources do."""
    s = f"{x:.{nd}f}"
    if not keep and s.startswith("-") and float(s) == 0:
        s = s[1:]
    return s


def fci(v, lo, hi, nd: int = 1, keep: bool = False) -> str:
    return f"{fx(v, nd, keep)} [{fx(lo, nd, keep)}, {fx(hi, nd, keep)}]"


def word(lo: float, hi: float) -> str:
    """The words of the source tables (better = interval entirely below 0; worse = entirely above 0)."""
    return "better" if hi < 0 else ("worse" if lo > 0 else "no difference")


def tex_escape(s: str) -> str:
    s = s.replace("\\", r"\textbackslash{}")
    for a, b in (("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("{", r"\{"), ("}", r"\}"),
                 ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        s = s.replace(a, b)
    return re.sub(r"(?<![\w])-(?=\d)", "$-$", s)


class Table:
    def __init__(self, name, caption, label, header, rows, *, n_text="", interval_text="", notes=(), sources=(),
                 row_labels=None, align=None):
        self.name, self.caption, self.label = name, caption, label
        self.header, self.rows = list(header), [list(r) for r in rows]
        self.n_text, self.interval_text = n_text, interval_text
        self.notes, self.sources = list(notes), list(sources)
        self.row_labels = list(row_labels) if row_labels else None
        self.align = align or (["l"] + ["r"] * (len(header) - 1))
        self.number = 0
        for r in self.rows:
            assert len(r) == len(self.header), (name, r)

    # ---- file forms
    def csv_text(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(self.header + (["source_label"] if self.row_labels else []))
        for i, r in enumerate(self.rows):
            w.writerow(r + ([self.row_labels[i]] if self.row_labels else []))
        return buf.getvalue()

    def tex_text(self) -> str:
        cols = "".join(self.align)
        out = [f"% generated by pipeline/tools/writeup_par_recon.py; evidence label: {self.label}",
               "% sources: " + "; ".join(self.sources),
               "\\begin{tabular}{" + cols + "}", "\\toprule",
               " & ".join(tex_escape(h) for h in self.header) + " \\\\", "\\midrule"]
        for r in self.rows:
            out.append(" & ".join(tex_escape(c) for c in r) + " \\\\")
        out += ["\\bottomrule", "\\end{tabular}", ""]
        return "\n".join(out)

    def md_block(self) -> str:
        sep = ["---:" if a == "r" else "---" for a in self.align]
        lines = [f"**Table {self.number}. {self.caption}**", ""]
        meta = f"*Evidence label: {self.label}.*"
        if self.n_text:
            meta += f" *{self.n_text}*"
        if self.interval_text:
            meta += f" *Intervals: {self.interval_text}.*"
        lines += [meta, "", "| " + " | ".join(self.header) + " |", "| " + " | ".join(sep) + " |"]
        for r in self.rows:
            lines.append("| " + " | ".join(c.replace("|", "/") for c in r) + " |")
        lines.append("")
        for n in self.notes:
            lines += [n, ""]
        srcs = "; ".join(f"`{p}` (commit `{commit_of(p)}`)" for p in self.sources)
        lines.append(f"*Source: {srcs}. Files: `{TAB_REL}/{PFX}{self.name}.csv` and `.tex`.*")
        return "\n".join(lines)


# ------------------------------------------------------------------------------------------------------------ source readers
class Cells:
    """The long-format cells file of stage 3 (or of the category arm): table, context, arm, statistic, sensor, ref."""

    def __init__(self, rows):
        self.d = {}
        for r in rows:
            self.d[(r["table"], r["context"], r["arm"], r["statistic"], r["sensor"], r["ref"])] = r

    def row(self, table, ctx, arm, stat, sensor="", ref=""):
        return self.d[(table, ctx, arm, stat, sensor, ref)]

    def has(self, table, ctx, arm, stat, sensor="", ref=""):
        return (table, ctx, arm, stat, sensor, ref) in self.d

    def num(self, table, ctx, arm, stat, sensor="", ref=""):
        r = self.row(table, ctx, arm, stat, sensor, ref)
        g = lambda k: float(r[k]) if r[k] != "" else None
        return g("value"), g("lo"), g("hi")

    def score(self, ctx, arm, nd=1):
        v, lo, hi = self.num("score", ctx, arm, "score_pct")
        return fci(v, lo, hi, nd)

    def median(self, ctx, arm, sensor, nd=1):
        v, lo, hi = self.num("score", ctx, arm, "median_ape_pct", sensor)
        return fci(v, lo, hi, nd)

    def signed(self, ctx, arm, sensor, nd=1):
        return fx(self.num("score", ctx, arm, "signed_median_pct", sensor)[0], nd)

    def diff(self, ctx, arm, ref, nd=1, table="paired"):
        v, lo, hi = self.num(table, ctx, arm, "score_difference_points", "", ref)
        w = self.row(table, ctx, arm, "score_difference_points", "", ref)["word"]
        return f"{fci(v, lo, hi, nd)} {w}"


def md_table(text: str, prefix: str):
    """Header and rows of the first markdown table after the heading line that starts with `prefix`."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("|"):
                j += 1
            split = lambda s: [c.strip() for c in s.strip().strip("|").split("|")]
            hdr = split(lines[j])
            rows, j = [], j + 2
            while j < len(lines) and lines[j].startswith("|"):
                rows.append(split(lines[j]))
                j += 1
            return hdr, rows
    raise KeyError(prefix)


def quantile(xs, q):
    xs = sorted(xs)
    n = len(xs)
    if n == 1:
        return xs[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return xs[lo] * (1 - (pos - lo)) + xs[hi] * (pos - lo)


def med_iqr(xs, nd=2):
    return fci(quantile(xs, .5), quantile(xs, .25), quantile(xs, .75), nd, keep=True)


# ------------------------------------------------------------------------------------------------------------ tables
# Row lists give: key in the source file, reader's name, kind.  The key is written to the csv column `source_label` only.
MID_E = "Midterm extent matching (SAM 3D meshes scaled to the scan's extents)"
MID_F = "Midterm fusion (the extent-matched meshes of 12 views fused)"
LADDER = [
    ("ref:plane", "Plane closing", "reference, label-free"),
    ("ref:BL", "Blend: 0.75 plane closing, 0.25 carving (log volume)", "reference, label-free"),
    ("ref:carve", "Space carving", "reference, label-free"),
    ("ref:stock", "Shipped gate (carving or plane closing by the scan's noise estimate)", "reference, label-free"),
    ("ref:S_ext", MID_E, "midterm method"),
    ("ref:S_fuse", MID_F, "midterm method"),
    ("P_env", "Scan envelope volume alone (no fullness ratio)", "building block"),
    ("P_envk", "Envelope x one constant fullness ratio per sensor model", "constant ratio"),
    ("P_rho0", "Envelope x SAM 3D's fullness ratio, mesh as SAM 3D rotates it", "shape prior"),
    ("P_rho", "Envelope x SAM 3D's fullness ratio, mesh stood on its resting facet (declared primary method)", "shape prior"),
    ("P_ext", "Extent formula with one statistic on both sides", "shape prior"),
    ("P_ext3", "Extent formula with height, long and short extent", "shape prior"),
    ("PB075", "Blend: 0.75 envelope x SAM 3D fullness, 0.25 carving", "shape prior"),
    ("PO_rho", "Envelope x the item's true fullness ratio", "ceiling (uses the true shape)"),
    ("P_env_d", "Scan envelope volume alone, height repaired", "with the height repair"),
    ("P_envk_d", "Envelope x one constant ratio, height repaired", "with the height repair"),
    ("P_rho_d", "Envelope x SAM 3D's fullness ratio, height repaired", "with the height repair"),
    ("PO_rho_d", "Ceiling, height repaired", "with the height repair"),
    ("PB075_d", "Blend of envelope x SAM 3D fullness and carving, height repaired", "with the height repair"),
    ("P_ext_d", "Extent formula with one statistic, height repaired", "with the height repair"),
]
N_TEXT = "46 items (one per scene) in 21 food categories, simulated captures, two simulated sensor models"
DEV_WORDS = ("Score = the larger of the two sensor models' median absolute percentage errors; differences in percentage "
             "points, score of the row minus score of the reference, negative = lower error; better / worse = the interval "
             "lies entirely below / above 0.")


def t_start(S: Src) -> Table:
    C = Cells(S.rows(R3))
    keys = [("ref:plane", "Plane closing (label-free)"), ("ref:BL", "Blend of plane closing and carving (label-free)"),
            ("ref:stock", "Shipped gate (label-free)"), ("ref:carve", "Space carving (label-free)"),
            ("ref:S_ext", MID_E), ("ref:S_fuse", MID_F)]
    rows = []
    for k, nm in keys:
        rows.append([nm, C.score("C1", k), C.median("C1", k, "ip"), C.median("C1", k, "v3b"),
                     "-" if k == "ref:plane" else C.diff("C1", k, "ref:plane")])
    return Table("start", "Where the midterm route stood: score of the label-free estimates and of the midterm's two methods",
                 LABEL_DEV, ["Method", "Score [95 %]", "Median error, iPhone LiDAR model [95 %]",
                             "Median error, second sensor model [95 %]", "Minus plane closing [95 %]"], rows,
                 n_text=N_TEXT + "; true masks, shipped poses", interval_text=INTERVAL,
                 notes=[DEV_WORDS], sources=[R3], row_labels=[k for k, _ in keys])


def t_stage1(S: Src) -> Table:
    rows_in = S.rows(R1)
    D = {(r["table"], r["capture"], r["masks"], r["rung"], r["set"], r["pop"], r["config"]): r for r in rows_in}
    spec = [
        ("REF", "ref:plane|stock", "Plane closing", "reference, label-free"),
        ("REF", "ref:blend|w0.75", "Blend of plane closing and carving", "reference, label-free"),
        ("REF", "ref:S_ext", MID_E, "midterm method"),
        ("REF", "ref:S_fuse", MID_F, "midterm method"),
        ("REF", "ref:O_ext", "The true shape through the midterm's extent step", "uses the true shape"),
        ("QB", "E0|cal", "True shape, midterm extent formula, bias removed (calibrated on the other categories)", "uses the true shape"),
        ("QB", "Eh_c|raw", "True shape, height repaired by a constant offset in mm", "uses the true shape"),
        ("QB", "EL|cal", "True shape, long extent only, calibrated", "uses the true shape"),
        ("QB", "ELW|cal", "True shape, long and short extent only, calibrated (best of 14 closed-form scales)", "uses the true shape"),
        ("QC", "S_ext[Eh_c|raw]", "Midterm extent matching, scan-side height repaired by a constant offset", "repaired midterm method"),
        ("QC", "S_fuse[Eh_c|raw]", "Midterm fusion, same repair (approximate: the fusion grid is not rescaled)", "repaired midterm method"),
        ("QC", "S_ext[E0|cal]/w0.75", "Midterm extent matching, calibrated, blended 0.75 with plane closing", "blend, near plane closing by construction"),
        ("QC", "S_fuse[E0|cal]/w0.75", "Midterm fusion, calibrated, blended 0.75 with plane closing (approximate)", "blend, near plane closing by construction"),
        ("REF", "ref:SAM|aligned", "SAM 3D mesh at an oracle placement, one scale", "oracle (uses the true shape)"),
        ("REF", "ref:SAM8|aligned", "SAM 3D mesh at an oracle placement, with a vertical stretch added", "oracle (uses the true shape)"),
    ]
    rows, labels = [], []
    for t, cfg, nm, kind in spec:
        r = D[(t, "T0", "gt", "B", "all46", "all", cfg)]
        f = lambda k: float(r[k])
        dp = "-"
        if r["d_plane"] != "" and cfg != "ref:plane|stock":
            lo, hi = f("d_plane_lo"), f("d_plane_hi")
            dp = f"{fci(f('d_plane'), lo, hi)} {word(lo, hi)}"
        rows.append([nm, kind, fci(f("score"), f("score_lo"), f("score_hi")), fci(f("median_ip"), f("lo_ip"), f("hi_ip")),
                     fci(f("median_v3b"), f("lo_v3b"), f("hi_v3b")), dp])
        labels.append(cfg)
    return Table("stage1", "Stage 1, arithmetic on the existing rows: the size step, not the shape, is the bottleneck",
                 LABEL_DEV, ["Method", "Kind", "Score [95 %]", "Median error, iPhone LiDAR model [95 %]",
                             "Median error, second sensor model [95 %]", "Minus plane closing [95 %]"], rows,
                 n_text=N_TEXT + "; true masks, shipped poses, standard capture", interval_text=INTERVAL,
                 notes=[DEV_WORDS + " Every constant is fitted on the other categories only (leave one category out)."],
                 sources=[R1, R1MD], row_labels=labels, align=["l", "l", "r", "r", "r", "r"])


GROUPS = [("B ip gt", "Shipped poses, iPhone LiDAR model"), ("B v3b gt", "Shipped poses, second sensor model"),
          ("NP ip gt", "True poses and clean depth (both sensor models, same rows)"),
          ("B ip sam", "Shipped poses, iPhone LiDAR model, the pipeline's masks"),
          ("B v3b sam", "Shipped poses, second sensor model, the pipeline's masks")]


def _gj(J, g, m, nd=2):
    r = J["groups"][g][m]
    return fci(r["med"], r["lo"], r["hi"], nd, keep=True)


def t_terms(S: Src) -> Table:
    J = S.json(R2A)
    ms = [("item_height_mm", "Item height (mm)"), ("deficit_mm", "Height deficit: true height minus scan height (mm)"),
          ("T1_mm", "Term 1, top: true top minus highest scan point (mm)"),
          ("T2_mm", "Term 2, percentile rule: highest scan point minus its 99th percentile (mm)"),
          ("T3_mm", "Term 3, base: raised item plane above the true base (mm)")]
    rows = [[nm] + [_gj(J, g, m) for g, _ in GROUPS] for m, nm in ms]
    return Table("terms", "Stage 2a: the three terms of the height deficit, by sensor model and pose rung",
                 LABEL_DEV, ["Measure"] + [n for _, n in GROUPS], rows,
                 n_text="46 items in 21 categories, simulated; median over the items", interval_text=INTERVAL,
                 notes=["Descriptive: no method is scored and nothing is selected. The three terms add up to the deficit for every "
                        "item; medians of terms do not add up to the median of the sum."],
                 sources=[R2A, R2AMD], row_labels=[m for m, _ in ms], align=["l"] + ["r"] * len(GROUPS))


def t_anatomy(S: Src) -> Table:
    J = S.json(R2A)
    ms = [("sd_top_med_mm", "Signed distance of top-facing scan points to the true surface (mm; negative = inside)", 2),
          ("sd_side_med_mm", "Signed distance of side-facing scan points (mm)", 2),
          ("sd_all_med_mm", "Signed distance of all oriented scan points (mm)", 2),
          ("L_end_min_mm", "Long axis: shortfall of the scan outline at its smaller end (mm)", 2),
          ("L_end_max_mm", "Long axis: shortfall at its larger end (mm)", 2),
          ("W_end_max_mm", "Short axis: shortfall at its larger end (mm)", 2),
          ("cap_cover_2mm", "Share of the true upper cap with a scan point within 2 mm", 3)]
    rows = [[nm] + [_gj(J, g, m, nd) for g, _ in GROUPS] for m, nm, nd in ms]
    return Table("anatomy", "Stage 2a: where the scan points sit against the true surface, and how short the outline is",
                 LABEL_DEV, ["Measure"] + [n for _, n in GROUPS], rows,
                 n_text="46 items in 21 categories, simulated; median over the items", interval_text=INTERVAL,
                 notes=["Descriptive. The shortfall of the outline is positive when the scan's outline is shorter than the true "
                        "one. The signed distance uses normals estimated from the true samples, so 12 to 17 % of the points take "
                        "no part in it."],
                 sources=[R2A, R2AMD], row_labels=[m for m, _, _ in ms], align=["l"] + ["r"] * len(GROUPS))


def t_operators(S: Src) -> Table:
    C = Cells(S.rows(R3))
    txt = S.text(R3MD)
    hdr, tab = md_table(txt, "### T1 operator choice")
    ops = {r[0]: r for r in tab}
    names = {"a": "Block maximum, whole mesh sample", "b": "Block maximum, visible part of the mesh",
             "c": "Cell maximum, visible part", "d": "Cell mean, visible part"}
    rows, labels = [], []
    for p in "abcd":
        r = ops[p]
        rows.append([names[p], r[2], r[3], r[4], r[5], r[6], r[7], r[8]])
        labels.append("pair " + p)
    n_a = C.row("T1", "C1", "p*", "n_categories_chose_a")["value"]
    n_b = C.row("T1", "C1", "p*", "n_categories_chose_b")["value"]
    return Table("operators", "Four ways of measuring the envelope on both sides of the fullness ratio",
                 LABEL_DEV, ["Envelope operator (scan side and mesh side alike)", "Admissible (passed the analytic-shape gate)",
                             "Ceiling: median error, iPhone LiDAR model", "Ceiling: median error, second sensor model",
                             "Ceiling: score [95 %]", "SAM 3D fullness: median error, iPhone LiDAR model",
                             "SAM 3D fullness: median error, second sensor model", "SAM 3D fullness: score [95 %]"], rows,
                 n_text=N_TEXT + "; true masks, shipped poses", interval_text=INTERVAL,
                 notes=[f"Chosen for each held-out category by the declared rule, leave one category out: the block maximum on the whole "
                        f"sample for {n_a} of 21 categories and the block maximum on the visible part for {n_b}. The ceiling is the "
                        "envelope times the item's true fullness ratio."],
                 sources=[R3, R3MD], row_labels=labels,
                 align=["l", "l", "r", "r", "r", "r", "r", "r"])


def t_ladder(S: Src) -> Table:
    C = Cells(S.rows(R3))
    txt = S.text(R3MD)
    hdr, tab = md_table(txt, "### T2 the ladder, C1")
    ih, io_ = hdr.index("declared"), next(i for i, h in enumerate(hdr) if h.startswith("inside / outside"))
    band = {r[0]: (r[ih], r[io_]) for r in tab}
    rows, labels = [], []
    for k, nm, kind in LADDER:
        b, v = band.get(k, ("", ""))
        if b.startswith("close to"):
            b = "close to the primary method (within 1.0 point)"
        rows.append([nm, kind, C.score("C1", k), C.median("C1", k, "ip"), C.median("C1", k, "v3b"),
                     "-" if k == "ref:BL" else C.diff("C1", k, "ref:BL"),
                     "-" if k == "ref:plane" else C.diff("C1", k, "ref:plane"), b, v])
        labels.append(k)
    return Table("ladder", "The ladder of methods, true masks at shipped poses (the primary context)",
                 LABEL_DEV, ["Method", "Kind", "Score [95 %]", "Median error, iPhone LiDAR model [95 %]",
                             "Median error, second sensor model [95 %]", "Minus blend [95 %]", "Minus plane closing [95 %]",
                             "Declared band for the score", "Inside / outside"], rows,
                 n_text=N_TEXT + "; true masks, shipped poses", interval_text=INTERVAL,
                 notes=[DEV_WORDS + " The declared bands are those of the declaration and of the dated note on the height repair; "
                        "the verdict is the source's: the score itself inside or outside the band."],
                 sources=[R3, R3MD], row_labels=labels, align=["l", "l"] + ["r"] * 7)


CTX_KEYS = [("ref:plane", "Plane closing"), ("ref:BL", "Blend of plane closing and carving"),
            ("P_envk", "Envelope x one constant fullness ratio"), ("P_rho", "Envelope x SAM 3D's fullness ratio"),
            ("PO_rho", "Ceiling: envelope x the item's true fullness ratio")]


def t_contexts(S: Src) -> Table:
    C = Cells(S.rows(R3))
    rows = [[nm] + [C.score(c, k) for c in ("C1", "C2", "C3")] for k, nm in CTX_KEYS]
    return Table("contexts", "The key methods in the three contexts",
                 LABEL_DEV, ["Method"] + [CTX[c].capitalize() for c in ("C1", "C2", "C3")], rows,
                 n_text=N_TEXT, interval_text=INTERVAL,
                 notes=["Score in percent, with the interval. At true poses and clean depth the two sensor models have the same "
                        "rows. The constant-ratio method scores better at shipped poses than at true poses and clean depth, "
                        "where the envelope is exact: its score at shipped poses comes from a cancellation of errors."],
                 sources=[R3], row_labels=[k for k, _ in CTX_KEYS])


def t_fullness(S: Src) -> Table:
    C = Cells(S.rows(R3))
    K = Cells(S.rows(CAT))
    cats = sorted({k[2] for k in C.d if k[0] == "T6a" and k[1] == "C1"})
    rows = []
    for c in cats:
        g = lambda st, sn: float(C.row("T6a", "C1", c, st, sn)["value"])
        n = K.row("spread_cat", "C1", c, "n_items", "ip")["value"]
        rows.append([c, n, fx(g("rho_true", "ip"), 3), fx(g("rho_true", "v3b"), 3),
                     fx(g("sam_levelled_ratio_over_rho_true", "ip"), 3), fx(g("sam_levelled_ratio_over_rho_true", "v3b"), 3),
                     fx(g("pipeline_implied_ratio", "ip"), 3), fx(g("pipeline_implied_ratio", "v3b"), 3)])
    return Table("fullness", "The fullness ratio by food category: the true ratio, SAM 3D's ratio relative to it, and the ratio plane closing implies",
                 LABEL_DEV, ["Category", "Items", "True ratio, iPhone LiDAR model", "True ratio, second sensor model",
                             "SAM 3D's ratio / true ratio, iPhone model", "SAM 3D's ratio / true ratio, second model",
                             "Ratio implied by plane closing (its own envelope), iPhone model",
                             "Ratio implied by plane closing (its own envelope), second model"],
                 rows, n_text="46 items in 21 categories; median over a category's items; true masks, shipped poses",
                 notes=["The true ratio is the true volume divided by the envelope volume of the true shape. SAM 3D's ratio is "
                        "the median over the views of its own mesh's ratio, with the mesh stood on its resting facet. The implied "
                        "ratio is plane closing's volume divided by the envelope volume that the main evaluation track's own rows "
                        "carry, which is not the envelope operator of the other two ratios: compare its spread across categories, "
                        "not its level."],
                 sources=[R3, CAT], row_labels=cats, align=["l"] + ["r"] * 7)


def t_fusion(S: Src) -> Table:
    C = Cells(S.rows(R3))
    txt = S.text(R3MD)
    spec = [("PF0", "Midterm fusion recomputed (raw voxel count)", None, ""),
            ("PF1", "Fusion, voxel count de-dilated", "PF0", "the raw count"),
            ("PF_med", "Fusion, median rule over the views (de-dilated)", "PF1", "the de-dilated fusion"),
            ("PF_maj", "Fusion, majority rule over the views (de-dilated)", "PF1", "the de-dilated fusion"),
            ("PF_lev", "Fusion of meshes levelled and scaled in plan and height from the scan's moments", "P_rho", "envelope x SAM 3D fullness"),
            ("P_rho_f", "Envelope x the fullness ratio of the fused shape", "P_rho", "envelope x SAM 3D fullness"),
            ("P_rho", "Envelope x SAM 3D's fullness ratio (comparison row)", None, "")]
    rows, labels = [], []
    for k, nm, ref, rn in spec:
        cells = []
        for c in ("C1", "C2", "C3"):
            cells.append(C.score(c, k) if C.has("score", c, k, "score_pct") else "not defined")
        step = "-" if ref is None else f"minus {rn}: " + C.diff("C1", k, ref)
        rows.append([nm] + cells + [step])
        labels.append(k)
    pooled = [float(C.row("T7", c, "PF1/PF0", "median_change_pct_pooled")["value"]) for c in ("C1", "C2", "C3")]
    m = re.search(r"declared: (.+?): (inside|outside)\.", txt[txt.index("### T7 fusion, C1"):txt.index("### T7 fusion, C2")])
    note = (f"Median change of volume from the raw to the de-dilated count: {fx(pooled[0])} % (true masks, shipped poses), "
            f"{fx(pooled[1])} % (the pipeline's masks), {fx(pooled[2])} % (true poses and clean depth); declared: {m.group(1)}: {m.group(2)}.")
    return Table("fusion", "Fusion variants in the three contexts",
                 LABEL_DEV, ["Method"] + [CTX[c].capitalize() for c in ("C1", "C2", "C3")] + ["Step in the first context (paired)"],
                 rows, n_text=N_TEXT, interval_text=INTERVAL, notes=[DEV_WORDS, note], sources=[R3, R3MD],
                 row_labels=labels, align=["l", "r", "r", "r", "l"])


def t_expect(S: Src) -> Table:
    C = Cells(S.rows(R3))
    K = Cells(S.rows(CAT))
    txt = S.text(R3MD)
    h2, t2 = md_table(txt, "### T2 the ladder, C1")
    h4, t4 = md_table(txt, "### T4 the ladder, C3")

    def banded(tab, hdr, arm):
        r = next(r for r in tab if r[0] == arm)
        return r[hdr.index("declared")], next(r[i] for i, h in enumerate(hdr) if h.startswith("inside / outside"))

    rows, labels = [], []

    def add(name, where, ctx, decl, res, verdict, lab):
        rows.append([name, where, CTX[ctx], decl, res, verdict])
        labels.append(lab)

    for arm, nm in [("PO_rho", "Ceiling score"), ("P_rho", "Primary method score"), ("P_rho0", "Score with SAM 3D's own rotation"),
                    ("P_envk", "Constant-ratio score"), ("P_ext", "Extent formula, one statistic, score")]:
        b, v = banded(t2, h2, arm)
        add(nm, "declaration", "C1", b, C.score("C1", arm), v, arm)
    b, v = banded(t2, h2, "PB075")
    add("Blend with carving close to the primary method", "declaration", "C1", "close to the primary method (within 1.0 point)",
        f"{C.score('C1', 'PB075')} against {C.score('C1', 'P_rho')}", v, "PB075")
    m = re.search(r"declared: (.+?): (inside|outside)\.", txt[txt.index("### T7 fusion, C1"):txt.index("### T7 fusion, C2")])
    pooled = float(C.row("T7", "C1", "PF1/PF0", "median_change_pct_pooled")["value"])
    add("De-dilated count below the raw count, median change of volume (%)", "declaration", "C1", m.group(1),
        fx(pooled), m.group(2), "PF1/PF0")
    b, v = banded(t4, h4, "PO_rho")
    add("Ceiling score at true poses and clean depth", "declaration", "C3", b, C.score("C3", "PO_rho"), v, "PO_rho")
    for arm, nm in [("PO_rho_d", "Ceiling score with the height repair"), ("P_rho_d", "Primary method score with the height repair")]:
        b, v = banded(t2, h2, arm)
        add(nm, "dated note on the height repair", "C1", b, C.score("C1", arm), v, arm)
    for r in S.rows(CAT):
        if r["table"] != "expect":
            continue
        ctx, st = r["context"], r["statistic"]
        if st == "inside_score_band":
            add("Category-fullness score", "dated note on the added arm", ctx, r["note"], K.score(ctx, "P_rhoc"), r["value"], "P_rhoc")
        elif st == "better_than_P_rho":
            add("Category-fullness method better than the primary method", "dated note on the added arm", ctx, "the word better",
                K.diff(ctx, "P_rhoc", "P_rho"), r["value"], "P_rhoc")
        elif st == "no_difference_to_blend":
            add("Category-fullness method not resolvably different from the blend", "dated note on the added arm", ctx,
                "the word no difference", K.diff(ctx, "P_rhoc", "ref:BL"), r["value"], "P_rhoc")
    return Table("expect", "Expectations written down before the numbers, against the results",
                 LABEL_DEV, ["Expectation", "Written in", "Context", "Declared", "Result [95 %]", "Inside / outside"], rows,
                 n_text=N_TEXT, interval_text=INTERVAL,
                 notes=["Bands are inclusive and refer to the score itself. The expectations on the added arm were written after the "
                        "tables of the declared arms had been seen, so they are not pre-registered; they are listed because they were "
                        "written down before that arm had a number."],
                 sources=[R3, R3MD, CAT, CATMD], row_labels=labels, align=["l", "l", "l", "l", "r", "l"])


def t_rule(S: Src) -> Table:
    C = Cells(S.rows(R3))
    K = Cells(S.rows(CAT))
    yn = lambda s: "yes" if s == "True" else "no"
    spec = [(C, "T9", "P_rho", "Envelope x SAM 3D's fullness ratio (declared primary method)"),
            (C, "T9", "P_ext", "Extent formula with one statistic on both sides"),
            (C, "T9", "PB075", "Blend of envelope x SAM 3D fullness with carving"),
            (C, "T9", "PF_lev", "Fusion of levelled, moment-scaled meshes"),
            (C, "T9", "P_rho_f", "Envelope x the fullness ratio of the fused shape"),
            (C, "T9", "P_rho_d", "Envelope x SAM 3D's fullness ratio, height repaired"),
            (C, "T9", "PB075_d", "Blend with carving, height repaired"),
            (K, "rule", "P_rhoc", "Envelope x category fullness ratio (added after the look)"),
            (K, "rule", "P_rhoc_d", "Category fullness ratio, height repaired (added after the look)"),
            (K, "rule", "PBc075", "Blend of category fullness and carving (added after the look)")]
    rows, labels = [], []
    for X, t, arm, nm in spec:
        cells = []
        for c in ("C1", "C2"):
            cells += [yn(X.row(t, c, arm, "score_at_most_plane")["value"]), yn(X.row(t, c, arm, "difference_to_blend_not_worse")["value"])]
        cells.append("yes" if all(X.row(t, c, arm, "holds")["value"] == "True" for c in ("C1", "C2")) else "no")
        rows.append([nm] + cells)
        labels.append(arm)
    return Table("rule", "The declared rule: does a method hold on the development set?",
                 LABEL_DEV, ["Method", "True masks: score at most plane closing's", "True masks: difference to the blend not worse",
                             "Pipeline's masks: score at most plane closing's", "Pipeline's masks: difference to the blend not worse",
                             "Holds with both mask sources"], rows,
                 n_text=N_TEXT + "; shipped poses", interval_text=INTERVAL,
                 notes=["Rule: a method holds if its score is at most plane closing's and its paired difference to the blend is not "
                        "worse (the word is not worse), with true masks and with the pipeline's masks. Only a method that holds is "
                        "offered to the pipeline. The last three rows were added after the first results had been seen and are "
                        "exploratory."],
                 sources=[R3, CAT], row_labels=labels, align=["l"] + ["r"] * 5)


def t_catarm(S: Src) -> Table:
    K = Cells(S.rows(CAT))
    spec = [("ref:plane", "Plane closing"), ("ref:BL", "Blend of plane closing and carving"),
            ("P_envk", "Envelope x one constant fullness ratio"), ("P_rho", "Envelope x SAM 3D's fullness ratio"),
            ("PO_rho", "Ceiling: envelope x the item's true fullness ratio"),
            ("P_rhoc", "Envelope x category fullness ratio"), ("P_rhoc_d", "Category fullness ratio, height repaired"),
            ("PBc075", "Blend: 0.75 category fullness, 0.25 carving")]
    rows, labels = [], []
    for k, nm in spec:
        new = k in ("P_rhoc", "P_rhoc_d", "PBc075")
        multi = fci(*K.num("score:multi", "C1", k, "score_pct")) if K.has("score:multi", "C1", k, "score_pct") else "-"
        rows.append([nm, K.score("C1", k), K.score("C2", k), K.score("C3", k), multi,
                     K.diff("C1", k, "ref:BL") if new else "-", K.diff("C1", k, "ref:plane") if new else "-"])
        labels.append(k)
    return Table("catarm", "The arm added after the look: a fullness ratio measured on the other items of the same category",
                 LABEL_EXP, ["Method", CTX["C1"].capitalize(), CTX["C2"].capitalize(), CTX["C3"].capitalize(),
                             "True masks, shipped poses: only the 41 items of the 16 categories with two or more items",
                             "Minus blend, first context [95 %]", "Minus plane closing, first context [95 %]"], rows,
                 n_text=N_TEXT, interval_text=INTERVAL,
                 notes=["Defined after the tables of the declared methods had been seen, on the same 46 items: every figure is "
                        "cross-validated by object and nothing more. The 5 categories with a single item take the constant "
                        "ratio instead (fallback rows)."],
                 sources=[CAT, CATMD], row_labels=labels, align=["l", "r", "r", "r", "r", "r", "r"])


def t_spread(S: Src) -> Table:
    K = Cells(S.rows(CAT))
    rows = []
    for c in ("C1", "C2", "C3"):
        for sn, sname in (("ip", "iPhone LiDAR model"), ("v3b", "second sensor model")):
            g = lambda st: float(K.row("spread", c, "rho_true", st, sn)["value"])
            rows.append([CTX[c].capitalize(), sname, fx(g("sd_ln_within_pooled"), 3), f"{g('within_df'):.0f}",
                         fx(g("sd_ln_between_medians_multi_categories"), 3), fx(g("sd_ln_between_medians_all_categories"), 3)])
    return Table("spread", "How much the true fullness ratio varies inside a category and between categories",
                 LABEL_EXP, ["Context", "Sensor model", "SD of ln ratio inside a category", "Degrees of freedom",
                             "SD between the 16 categories with two or more items", "SD between all 21 categories"], rows,
                 n_text="46 items in 21 categories", notes=["Standard deviation of the natural logarithm of the true fullness ratio."],
                 sources=[CAT, CATMD], row_labels=[f"{c} {s}" for c in ("C1", "C2", "C3") for s in ("ip", "v3b")],
                 align=["l", "l", "r", "r", "r", "r"])


LAYER_ROWS = [("t_carve", "Space carving", 2), ("t_plane", "Plane closing", 2), ("t_env_scan", "Scan envelope", 2),
              ("t_env_true_a", "Envelope of the true shape", 2),
              ("t_scan_minus_true_a", "Scan envelope minus envelope of the true shape", 2),
              ("dh_mm", "of which: difference of mean envelope heights", 2),
              ("dA_part_mm", "of which: extra footprint times true mean height", 2),
              ("A_ratio", "Footprint area, scan / true (no unit)", 3),
              ("t_pf0_minus_pf1", "Fusion: raw voxel count minus de-dilated count", 2)]
LAY_GROUPS = [(("ip", "B"), "Shipped poses, iPhone LiDAR model"), (("v3b", "B"), "Shipped poses, second sensor model"),
              (("ip=v3b", "NP"), "True poses and clean depth")]
BANDS = [("below 10 mL", 0, 10), ("10 to 20 mL", 10, 20), ("20 to 40 mL", 20, 40), ("40 to 80 mL", 40, 80),
         ("80 mL and above", 80, 1e9)]


def _lay_rows(S: Src):
    rows = [r for r in S.rows(LAY) if r["masks"] == "gt"]
    return rows


def _lay_sel(rows, key):
    return [r for r in rows if (r["sensor"], r["rung"]) == key]


def t_layers(S: Src) -> Table:
    rows_all = _lay_rows(S)
    out = []
    for col, nm, nd in LAYER_ROWS:
        out.append([nm] + [med_iqr([float(r[col]) for r in _lay_sel(rows_all, k)], nd) for k, _ in LAY_GROUPS])
    ns = [len(_lay_sel(rows_all, k)) for k, _ in LAY_GROUPS]
    n_part = f"{ns[0]} items in each column" if len(set(ns)) == 1 else f"{ns[0]}, {ns[1]} and {ns[2]} items"
    return Table("layers", "The layer table: volume minus true volume, per footprint area, in millimetres",
                 LABEL_EXP, ["Layer (mm unless stated)"] + [n for _, n in LAY_GROUPS], out,
                 n_text=f"true masks; {n_part}; median [first quartile, third quartile] over the items",
                 notes=["A layer is (volume minus true volume) divided by the footprint area of the scan, in mm: the thickness of "
                        "a uniform sheet over the footprint that the volume error amounts to. Descriptive and made after the "
                        "scoring of the declared methods had started; it feeds no method. The medians and quartiles are computed "
                        "here from the per-item file and checked against the printed summary of the source."],
                 sources=[LAY, LAYMD], row_labels=[c for c, _, _ in LAYER_ROWS], align=["l", "r", "r", "r"])


def t_layerbands(S: Src) -> Table:
    rows_all = _lay_rows(S)
    out, labs = [], []
    for bn, lo, hi in BANDS:
        n = len([r for r in _lay_sel(rows_all, LAY_GROUPS[0][0]) if lo <= float(r["true_vol_ml"]) < hi])
        row = [f"{bn} (n = {n}{', few' if n < 4 else ''})"]
        for col in ("t_carve", "t_plane"):
            for k, _ in LAY_GROUPS:
                xs = [float(r[col]) for r in _lay_sel(rows_all, k) if lo <= float(r["true_vol_ml"]) < hi]
                row.append(med_iqr(xs, 2))
        out.append(row)
        labs.append(bn)
    hdr = ["Size band (true volume)"] + [f"{m}, {g}" for m in ("Space carving", "Plane closing") for _, g in LAY_GROUPS]
    return Table("layerbands", "Layer thickness of space carving and of plane closing by size band",
                 LABEL_EXP, hdr, out, n_text="true masks; median [first quartile, third quartile] over the items of a band",
                 notes=["A band with fewer than 4 items is marked few. Descriptive; the bands are by the item's true volume."],
                 sources=[LAY, LAYMD], row_labels=labs, align=["l"] + ["r"] * 6)


INDEP_PLAIN = {
    "volumes": "every volume of the per-item file, recomputed",
    "volume_keys": "the other columns of every per-item row",
    "medians_scores": "median errors, signed medians, scores and counts per method and context",
    "paired_points": "the point value of every paired difference",
    "constants_pairs": "the constants fitted on the other categories and the operator choices",
    "words": "every word (better, worse, no difference) from its stored interval",
    "interval_order": "lower end not above upper end for every interval",
    "t9": "the booleans of the declared rule",
    "printed_T1": "the numbers printed in the operator table",
    "printed_T2": "the numbers printed in the ladder, true masks at shipped poses",
    "printed_T3": "the numbers printed in the ladder, the pipeline's masks",
    "printed_T4": "the numbers printed in the ladder, true poses and clean depth",
    "printed_T7": "the numbers printed in the fusion tables",
    "coverage": "the row sets of the files",
    "p90_extra": "the 90th percentile of the error (extra)",
    "receipts": "the receipts of the run (extra)",
    "cellfile_selfcheck": "stored ratios and volumes of the cell files against the declaration (extra)",
    "extra_T5_T6": "levelling and ratio tables (extra)",
}
INDEP_EXTRAS = ("p90_extra", "receipts", "cellfile_selfcheck", "extra_T5_T6")


def t_indep(S: Src) -> Table:
    J = S.json(INDEP)["groups"]
    rows, labels = [], []
    order = [k for k in INDEP_PLAIN if k in J] + [k for k in J if k not in INDEP_PLAIN]
    tot = {"main": [0, 0], "extra": [0, 0]}
    for k in order:
        g = J[k]
        which = "extra" if k in INDEP_EXTRAS else "main"
        tot[which][0] += g["compared"]
        tot[which][1] += g["mismatches"]
        mx = g.get("max_abs_diff")
        rows.append([INDEP_PLAIN.get(k, k), "extra" if which == "extra" else "main", str(g["compared"]), str(g["mismatches"]),
                     "-" if mx is None else f"{mx:.3g}", str(g.get("tolerance", "-"))])
        labels.append(k)
    note = (f"Sum over the main groups: {tot['main'][0]} values compared, {tot['main'][1]} mismatches; sum over the extra groups: "
            f"{tot['extra'][0]} compared, {tot['extra'][1]} mismatches (sums computed here from the table).")
    return Table("indep", "The independent recomputation: what it compared",
                 LABEL_DEV, ["What was recomputed", "Group", "Values compared", "Mismatches", "Largest absolute difference",
                             "Tolerance"], rows, n_text="276 cells of the run; 46 scenes",
                 notes=[note, "Not recomputed: the bootstrap intervals themselves (the random draws were not available to the "
                        "second implementation; only that the lower end does not exceed the upper end and that the point value "
                        "lies inside its interval was checked), the geometry inside the cell files (meshes, visibility), the "
                        "reference rows taken from the main track, and gates 1 to 5 apart from their receipts."],
                 sources=[INDEP, INDEPTXT], row_labels=labels, align=["l", "l", "r", "r", "r", "l"])


def t_gates(S: Src) -> Table:
    G = S.json(GATES)
    g1, g3, g4, g5 = G["G1"], G["G3"], G["G4"], G["G5"]
    rows = [
        ["Identity: the midterm's baseline volumes recomputed from the local copy equal the committed rows within 1e-6 mL",
         f"{g1['identity_ok']} of {g1['n_cells']} cells; largest difference {g1['identity_largest_abs_diff_ml']:.3e} mL; "
         f"leak flags ok in {g1['leak_ok']} of {g1['n_cells']}"],
        ["Reference rows: the printed reference table of the baseline study is reproduced",
         f"{g3['rows_compared']} rows; {g3['point_values_compared']} point values compared, {g3['point_values_mismatching']} mismatching; "
         f"{g3['interval_values_compared']} interval values compared, {g3['interval_values_mismatching']} mismatching"],
        ["Leak (i): noise in place of the true volumes leaves every method that uses no truth unchanged to the last bit",
         f"{g4['i']['n_arms_compared']} methods compared, {g4['i']['n_unchanged']} unchanged"],
        ["Leak (ii): replacing the truth of one category leaves that category's own constants and operator choice unchanged",
         f"{g4['ii']['n_categories']} categories, {g4['ii']['n_plants']} plants; own constants moved: {len(g4['ii']['own_constants_moved'])}; "
         f"constants of other categories moved {g4['ii']['other_kappa_moved']} (ratio) and {g4['ii']['other_delta_moved']} (height repair) times"],
        ["Rerun: a second complete run in a separate process gives byte-identical files",
         f"{sum(1 for v in g5['files'].values() if v)} of {len(g5['files'])} files identical"],
    ]
    return Table("gates", "Gates of the scoring run", LABEL_DEV, ["Gate", "Result"], rows,
                 n_text="276 cells (46 scenes, six cell types)",
                 notes=["All gates passed. The analytic-shape gate (spheres, boxes, a dome, a mushroom, a thin tilted slab, a double-walled "
                        "sphere) was run before any data and its final report is not a committed file of this folder."],
                 sources=[GATES], align=["l", "l"])


NOTES = [
    ("Stage 1 declaration (questions, scale estimators, scores, gates, the rule for a further stage, expectations)",
     "docs/RECON_EXTENT.md", None, "committed alone, before any number of the track was computed"),
    ("Stage 2a declaration (the measures of the anatomy of the short extents, expectation)", "docs/RECON_ANATOMY.md", None,
     "committed alone, before the stage ran"),
    ("Stage 3 declaration (arms, definitions, gates on analytic shapes, expectations, the rule)", "docs/RECON_MOMENT.md", None,
     "before any number of the stage existed"),
    ("Constant repair of the scan's envelope in millimetres (the arms with the height repair)", "docs/RECON_MOMENT.md",
     "## A3.1 Dated note of the planner", "after the anatomy tables, before any number of the stage"),
    ("How the identity gate is read when the local libraries differ", "docs/RECON_MOMENT.md", "## A3.2 Dated note of the planner",
     "before the gate had run"),
    ("The mesh is sampled as sparsely as the scan (density matching); visibility by a depth buffer", "docs/RECON_MOMENT.md",
     "## A3.3 Dated note of the planner", "after tests on analytic shapes, before any data was read"),
    ("Block maximum, a wider depth tolerance, four operator variants, six test shapes", "docs/RECON_MOMENT.md",
     "## A3.4 Dated note of the planner", "before any method was computed on data"),
    ("SAM 3D's meshes are double walls: a facing test for meshes, levelling by the hull's centre", "docs/RECON_MOMENT.md",
     "## A3.5 Dated note of the planner", "before any method was computed on data"),
    ("The reading of the declared rules, and one method added after the look (category fullness)", "docs/RECON_MOMENT.md",
     "## A3.6 Dated note of the planner", "after the scoring, before any number of the added method existed"),
]


def t_notes(S: Src) -> Table:
    rows = []
    for nm, f, needle, rel in NOTES:
        c = commit_adding(f) if needle is None else commit_introducing(f, needle)
        rows.append([nm, rel, c])
    return Table("notes", "The declaration and the dated notes, with the commit that fixed each",
                 LABEL_DEV, ["What it fixed", "Relation to the data", "Commit"], rows,
                 notes=["The commit is the first one after which the text is in the stage's document: for a declaration the commit "
                        "that added the document, for a dated note the first commit that holds its heading."],
                 sources=["docs/RECON_EXTENT.md", "docs/RECON_ANATOMY.md", "docs/RECON_MOMENT.md"], align=["l", "l", "l"])


# the order of the tables in the markdown file (it fixes the table numbers)
BUILDERS = [t_notes, t_gates, t_start, t_stage1, t_terms, t_anatomy, t_operators, t_ladder, t_contexts, t_fullness, t_fusion,
            t_expect, t_rule, t_catarm, t_spread, t_layers, t_layerbands, t_indep]


# ------------------------------------------------------------------------------------------------------------ figure data
class FigData:
    def __init__(self, name, header, rows):
        self.name, self.header, self.rows = name, header, rows

    def csv_text(self):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(self.header)
        for r in self.rows:
            w.writerow([repr(round(c, 6)) if isinstance(c, float) else c for c in r])
        return buf.getvalue()


FIG_LADDER = [("ref:plane", "Plane closing"), ("ref:BL", "Blend (plane closing, carving)"),
              ("ref:S_ext", "Midterm extent matching"), ("ref:S_fuse", "Midterm fusion"),
              ("P_env", "Envelope alone"), ("P_envk", "Envelope x constant ratio"),
              ("P_rho0", "Envelope x SAM 3D ratio, own rotation"), ("P_rho", "Envelope x SAM 3D ratio, levelled"),
              ("P_ext", "Extent formula, one statistic"), ("PB075", "0.75 envelope x SAM 3D + 0.25 carving"),
              ("PO_rho", "Ceiling: envelope x true ratio")]


def fig_ladder(S: Src) -> FigData:
    C = Cells(S.rows(R3))
    rows = []
    for k, nm in FIG_LADDER:
        v, lo, hi = C.num("score", "C1", k, "score_pct")
        rows.append([k, nm, v, lo, hi])
    return FigData("ladder", ["key", "method", "score", "lo", "hi"], rows)


def fig_contexts(S: Src) -> FigData:
    C = Cells(S.rows(R3))
    rows = []
    for c in ("C1", "C2", "C3"):
        for k, nm in CTX_KEYS:
            v, lo, hi = C.num("score", c, k, "score_pct")
            rows.append([c, k, nm, v, lo, hi])
    return FigData("contexts", ["context", "key", "method", "score", "lo", "hi"], rows)


def fig_fullness(S: Src) -> FigData:
    C = Cells(S.rows(R3))
    cats = sorted({k[2] for k in C.d if k[0] == "T6a" and k[1] == "C1"})
    rows = []
    for c in cats:
        g = lambda st: float(C.row("T6a", "C1", c, st, "ip")["value"])
        rows.append([c, g("rho_true"), g("rho_true") * g("sam_levelled_ratio_over_rho_true")])
    rows.sort(key=lambda r: r[1])
    return FigData("fullness", ["category", "true_ratio", "sam3d_ratio"], rows)


def fig_layers(S: Src) -> FigData:
    rows_all = _lay_rows(S)
    rows = []
    for bi, (bn, lo, hi) in enumerate(BANDS):
        for col in ("t_carve", "t_plane"):
            for k, gname in LAY_GROUPS:
                xs = [float(r[col]) for r in _lay_sel(rows_all, k) if lo <= float(r["true_vol_ml"]) < hi]
                rows.append([bn, bi, col, gname, len(xs), quantile(xs, .5), quantile(xs, .25), quantile(xs, .75)])
    return FigData("layers", ["band", "band_index", "method_column", "condition", "n", "median", "q1", "q3"], rows)


def fig_deficit(S: Src) -> FigData:
    J = S.json(R2A)
    rows = []
    for g, gname in GROUPS[:3]:
        for m, mn in (("T1_mm", "top"), ("T2_mm", "percentile rule"), ("T3_mm", "base"), ("deficit_mm", "total deficit")):
            r = J["groups"][g][m]
            rows.append([gname, mn, r["med"], r["lo"], r["hi"]])
    return FigData("deficit", ["condition", "term", "median", "lo", "hi"], rows)


FIGDATA = [fig_ladder, fig_contexts, fig_fullness, fig_layers, fig_deficit]


# ------------------------------------------------------------------------------------------------------------ the sources block
def sources_block(used: list[str]) -> str:
    paths = list(dict.fromkeys(PROSE_SOURCES + [u for u in used if u not in PROSE_SOURCES]))
    docs = [p for p in paths if p.startswith("docs/")]
    res = sorted(p for p in paths if not p.startswith("docs/"))
    lines = [f"- `{p}` (commit `{commit_of(p)}`)" for p in docs + res]
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------------------------ assembling
def build_all(src_root: Path):
    S = Src(src_root)
    tabs = []
    for i, b in enumerate(BUILDERS, 1):
        t = b(S)
        t.number = i
        tabs.append(t)
    figs = [f(S) for f in FIGDATA]
    return S, tabs, figs


def blocks_of(tabs, S: Src) -> dict[str, str]:
    d = {f"recon_{t.name}": t.md_block() for t in tabs}
    d["recon_sources"] = sources_block(S.used)
    return d


def marker(name, which):
    return f"<!-- {which} GENERATED par:{name} -->"


def extract_block(md: str, name: str):
    b, e = marker(name, "BEGIN"), marker(name, "END")
    i = md.find(b)
    j = md.find(e)
    if i < 0 or j < 0 or j < i or md.count(b) != 1 or md.count(e) != 1:
        return None
    return md[i + len(b) + 1:j - 1] if md[i + len(b)] == "\n" else None


def replace_block(md: str, name: str, body: str) -> str:
    b, e = marker(name, "BEGIN"), marker(name, "END")
    i, j = md.find(b), md.find(e)
    if i < 0 or j < 0 or j < i:
        raise SystemExit(f"markers of block {name} missing in the markdown file")
    return md[:i + len(b)] + "\n" + body + "\n" + md[j:]


def planned_files(out_root: Path, tabs, figs) -> dict[Path, str]:
    files = {}
    for t in tabs:
        files[out_root / TAB_REL / f"{PFX}{t.name}.csv"] = t.csv_text()
        files[out_root / TAB_REL / f"{PFX}{t.name}.tex"] = t.tex_text()
    for f in figs:
        files[out_root / TAB_REL / f"{PFX}fig_{f.name}.csv"] = f.csv_text()
    return files


CHART_NAMES = ["ladder", "contexts", "fullness", "layers", "deficit"]


def do_check(md_path: Path, out_root: Path, tabs, figs, S) -> list[str]:
    bad = []
    for p, text in planned_files(out_root, tabs, figs).items():
        if not p.exists():
            bad.append(f"missing file {p}")
        elif p.read_text(encoding="utf-8") != text:
            bad.append(f"differs: {p}")
    for n in CHART_NAMES:
        for ext in ("pdf", "png"):
            p = out_root / FIG_REL / f"{PFX}{n}.{ext}"
            if not p.exists() or p.stat().st_size == 0:
                bad.append(f"missing chart {p}")
    if not md_path.exists():
        bad.append(f"missing markdown file {md_path}")
        return bad
    md = md_path.read_text(encoding="utf-8")
    for name, body in blocks_of(tabs, S).items():
        cur = extract_block(md, name)
        if cur is None:
            bad.append(f"block {name}: markers missing or malformed")
        elif cur != body:
            bad.append(f"block {name} differs from what --write would produce")
    return bad


def do_write(md_path: Path, out_root: Path, tabs, figs, S):
    for p, text in planned_files(out_root, tabs, figs).items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    if md_path.exists():
        md = md_path.read_text(encoding="utf-8")
        for name, body in blocks_of(tabs, S).items():
            md = replace_block(md, name, body)
        md_path.write_text(md, encoding="utf-8")
    else:
        print(f"note: {md_path} does not exist; only the table files were written", file=sys.stderr)


PAT_CI = re.compile(r"-?\d+(?:\.\d+)? \[-?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?\]")


def do_verify(tabs, src_root: Path) -> list[str]:
    corpus = "\n".join((src_root / p).read_text(encoding="utf-8") for p in PRINTED)
    bad, n = [], 0
    for t in tabs:
        if t.name in ("notes",):
            continue
        for r in t.rows:
            for c in r:
                for m in PAT_CI.findall(c):
                    n += 1
                    if m not in corpus:
                        bad.append(f"table {t.name}: `{m}` is not printed in any source table")
    if n == 0:
        bad.append("no interval cell was verified")
    return bad


# ------------------------------------------------------------------------------------------------------------ charts
PALETTE = {  # one colour per method, the same in every chart (colour-blind-safe, Okabe and Ito)
    "ref:plane": "#0072B2", "ref:BL": "#56B4E9", "ref:carve": "#7A7A7A", "ref:S_ext": "#D55E00", "ref:S_fuse": "#E69F00",
    "P_env": "#999999", "P_envk": "#CC79A7", "P_rho0": "#66C2A5", "P_rho": "#009E73", "P_ext": "#8C510A",
    "PB075": "#005F46", "PO_rho": "#000000",
}


def draw_charts(figs, out_root: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
                         "pdf.fonttype": 42, "savefig.dpi": 300, "figure.dpi": 100})
    out = out_root / FIG_REL
    out.mkdir(parents=True, exist_ok=True)
    data = {f.name: f for f in figs}

    def save(fig, name):
        fig.savefig(out / f"{PFX}{name}.pdf", metadata={"Creator": "writeup_par_recon.py", "CreationDate": None})
        fig.savefig(out / f"{PFX}{name}.png", dpi=300, metadata={"Software": "writeup_par_recon.py"})
        plt.close(fig)

    # (i) the ladder at shipped poses with true masks
    rows = data["ladder"].rows
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    xmax = 36.0
    for i, (k, nm, v, lo, hi) in enumerate(rows):
        y = len(rows) - 1 - i
        col = PALETTE[k]
        if hi > xmax or v > xmax:
            ax.plot([xmax - 0.3], [y], marker=">", color=col, ms=7, clip_on=False)
            ax.text(xmax - 1.0, y, f"{v:.1f} [{lo:.1f}, {hi:.1f}], off the scale", ha="right", va="center", fontsize=8,
                    color="#555555")
            continue
        ax.errorbar(v, y, xerr=[[v - lo], [min(hi, xmax) - v]], fmt="o", color=col, ecolor=col, capsize=3, ms=6)
    ref = {k: v for k, nm, v, lo, hi in rows}
    from matplotlib.lines import Line2D
    handles = []
    for k, ls, lab in (("ref:plane", "--", "Plane closing"), ("ref:BL", ":", "Blend"), ("PO_rho", "-.", "Ceiling")):
        ax.axvline(ref[k], color=PALETTE[k], ls=ls, lw=1)
        handles.append(Line2D([], [], color=PALETTE[k], ls=ls, lw=1.2, label=lab))
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[1] for r in rows][::-1])
    ax.set_xlim(0, xmax)
    ax.set_xlabel("Score: median absolute percentage error (%)")
    ax.set_title("Methods at shipped poses with true masks", fontsize=9)
    fig.tight_layout()
    save(fig, "ladder")

    # (ii) the key methods in the three contexts
    rows = data["contexts"].rows
    ctxs = ["C1", "C2", "C3"]
    names = ["True masks,\nshipped poses", "The pipeline's masks,\nshipped poses", "True masks, true poses\nand clean depth"]
    methods = [k for k, _ in CTX_KEYS]
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    w = 0.16
    for mi, k in enumerate(methods):
        for ci_, c in enumerate(ctxs):
            r = next(r for r in rows if r[0] == c and r[1] == k)
            x = ci_ + (mi - 2) * w
            v, lo, hi = r[3], r[4], r[5]
            ax.errorbar(x, v, yerr=[[v - lo], [hi - v]], fmt="o", color=PALETTE[k], ecolor=PALETTE[k], capsize=3, ms=6,
                        label=r[2] if ci_ == 0 else None)
    ax.set_xticks(range(3))
    ax.set_xticklabels(names)
    ax.set_ylabel("Score (%)")
    ax.set_ylim(0, 16)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    ax.set_title("Key methods in the three contexts", fontsize=9)
    fig.tight_layout()
    save(fig, "contexts")

    # (iii) the fullness ratio by category
    rows = data["fullness"].rows
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    for i, (c, tr, sm) in enumerate(rows):
        ax.plot([tr, sm], [i, i], color="#BBBBBB", lw=1, zorder=1)
    ax.scatter([r[1] for r in rows], range(len(rows)), color=PALETTE["PO_rho"], s=26, zorder=3, label="True ratio")
    ax.scatter([r[2] for r in rows], range(len(rows)), color=PALETTE["P_rho"], s=26, marker="s", zorder=3, label="SAM 3D's ratio")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel("Fullness ratio: volume / volume under the top surface (iPhone LiDAR model)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    save(fig, "fullness")

    # (iv) layer thickness by size band
    rows = data["layers"].rows
    conds = [g for _, g in LAY_GROUPS]
    marks = ["o", "s", "^"]
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 4.2), sharey=True)
    for ax, col, title, key in zip(axes, ("t_carve", "t_plane"), ("Space carving", "Plane closing"), ("ref:carve", "ref:plane")):
        for ci_, cn in enumerate(conds):
            for r in rows:
                if r[2] != col or r[3] != cn:
                    continue
                x = r[1] + (ci_ - 1) * 0.2
                few = r[4] < 4
                ax.errorbar(x, r[5], yerr=[[r[5] - r[6]], [r[7] - r[5]]], fmt=marks[ci_], color=PALETTE[key],
                            mfc="white" if few else PALETTE[key], capsize=2, ms=5)
        ax.axhline(0, color="#444444", lw=0.8)
        ax.set_xticks(range(len(BANDS)))
        ax.set_xticklabels([b[0].replace(" and above", "+").replace(" mL", "") for b in BANDS], fontsize=8)
        ax.set_xlabel("Size band: true volume (mL)")
        ax.set_title(title, fontsize=9)
    axes[0].set_ylabel("Layer thickness (mm)")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker=marks[i], color="#444444", ls="", mfc="#444444", ms=5, label=c)
               for i, c in enumerate(conds)]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, "layers")

    # (v) the height deficit in its three terms
    rows = data["deficit"].rows
    conds = list(dict.fromkeys(r[0] for r in rows))
    terms = ["top", "percentile rule", "base", "total deficit"]
    fills = ["#BBBBBB", "#777777", "#333333", "white"]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    w = 0.2
    for ti, t in enumerate(terms):
        for gi, g in enumerate(conds):
            r = next(r for r in rows if r[0] == g and r[1] == t)
            ax.bar(gi + (ti - 1.5) * w, r[2], w, color=fills[ti], edgecolor="black", lw=0.8,
                   label=t if gi == 0 else None)
            ax.errorbar(gi + (ti - 1.5) * w, r[2], yerr=[[r[2] - r[3]], [r[4] - r[2]]], color="black", capsize=2, lw=0.8)
    ax.axhline(0, color="#444444", lw=0.8)
    ax.set_xticks(range(len(conds)))
    ax.set_xticklabels([c.replace(", ", ",\n", 1).replace(" (both", "\n(both") for c in conds], fontsize=8)
    ax.set_ylabel("Median over the 46 items (mm)")
    ax.legend(frameon=False, fontsize=8, title="Term of the height deficit", title_fontsize=8)
    fig.tight_layout()
    save(fig, "deficit")


# ------------------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--charts", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--verify-sources", action="store_true")
    ap.add_argument("--md", default=None)
    ap.add_argument("--src-root", default=None)
    ap.add_argument("--out-root", default=None)
    a = ap.parse_args(argv)
    if not (a.write or a.charts or a.check or a.verify_sources):
        ap.print_help()
        return 2
    src_root = Path(a.src_root) if a.src_root else REPO
    out_root = Path(a.out_root) if a.out_root else REPO
    md_path = Path(a.md) if a.md else out_root / MD_REL
    S, tabs, figs = build_all(src_root)
    code = 0
    if a.write:
        do_write(md_path, out_root, tabs, figs, S)
        print(f"wrote {len(tabs)} tables, {len(figs)} figure-data files and the generated blocks of {md_path}")
    if a.charts:
        draw_charts(figs, out_root)
        print(f"drew {len(CHART_NAMES)} charts into {out_root / FIG_REL}")
    if a.check:
        bad = do_check(md_path, out_root, tabs, figs, S)
        for b in bad:
            print("CHECK FAILED:", b)
        print("check:", "FAILED" if bad else "ok")
        code = code or (1 if bad else 0)
    if a.verify_sources:
        bad = do_verify(tabs, src_root)
        for b in bad:
            print("VERIFY FAILED:", b)
        print("verify-sources:", "FAILED" if bad else "ok")
        code = code or (1 if bad else 0)
    return code


if __name__ == "__main__":
    sys.exit(main())
