"""writeup_results_other: the headline tables of docs/writeup/RESULTS_SEG_NAME_KCAL.md, written by a script and compared by a test.

    python3 pipeline/tools/writeup_results_other.py write     # rewrite docs/writeup/tables/{seg,name,kcal}_*.csv and .tex and the marked blocks of the document
    python3 pipeline/tools/writeup_results_other.py check     # render again in memory and compare with the files and the blocks; exit 1 on any difference
    python3 pipeline/tools/writeup_results_other.py list      # the tables with the files each one reads

Run from the repository root (or give --root); needs only the standard library.  Nothing here is typed: every number of a table is read from a committed
file of `results/` (the published tables of the scorer, the rows of the scorer, the study's own result tables), and the commit of each file read
(`git log -1 --format=%h -- <path>`) is printed under the table.  The tables, by the names of the kit:

* T-S1  seg_found, seg_registered, seg_cost (and seg_cost_bands, files only): segmentation of the chain as scored on plates; what the chain's masks cost.
* T-N1  name_cal, name_levels, name_hold: the arms of the second naming study.
* T-N2  name_registered: the registered naming hypotheses of the first sealed test (H3a and H4), read from the scorer's summary.
* T-K1  kcal_arms, kcal_decomp: calories per plate of the registered arms of the first sealed test, and the anatomy of the error (exploratory).
* T-D1  density_counts: the rows of the density table as committed, counted here (not copied from the document that describes an older state).

A table is a list of columns (key, header, kind) and a list of rows (dicts of raw values).  The csv holds the raw values (an interval is three columns:
`key`, `key_lo`, `key_hi`), the markdown block and the tex file hold the display strings (`value [lo, hi]`).  The block of the document is the text
between `<!-- block: NAME -->` and `<!-- end: NAME -->`; the document must hold every block (an empty pair is enough) and nothing outside a block is touched.
The commit hashes in the 'sources' line are masked when `check` compares (`mask_commits`), and a separate function (`commit_problems`) tests each recorded
hash against `git log`; the history of a published copy has other hashes.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

DOC = "docs/writeup/RESULTS_SEG_NAME_KCAL.md"
TABLE_DIR = "docs/writeup/tables"
TOOL = "pipeline/tools/writeup_results_other.py"

SETS = [  # key, directory of the scorer's published files, name of the set, label of its document
    ("val", "results/frozen/val", "validation plates (C, 95 plates)", "development"),
    ("main", "results/confirm/main", "first sealed set, iPhone LiDAR model (A, 285 plates)", "sealed test"),
    ("v3b_nom", "results/confirm/v3b_nom", "first sealed set, second sensor model nominal (A, 285 plates)", "exploratory"),
]
ARM_NAMES = {
    "BASE": "shipped pipeline (BASE)",
    "CAP": "shipped pipeline with the low-ring capture (CAP)",
    "SEG": "new segmentation and naming, standard capture (SEG)",
    "FROZEN1": "frozen configuration 1: new segmentation and naming, low-ring capture (FROZEN-1)",
    "NAM8": "frozen configuration 1 with the shipped 8B namer (NAM8)",
    "GTM_T0": "true masks and true names, standard capture (GTM_T0)",
    "GTM_T2": "true masks and true names, low-ring capture (GTM_T2)",
    "ORN_T0": "chain's masks, true names, standard capture (ORN_T0)",
    "ORN_T2": "chain's masks, true names, low-ring capture (ORN_T2)",
}
CAPTURE = {"BASE": "standard", "SEG": "standard", "GTM_T0": "standard", "ORN_T0": "standard",
           "CAP": "low-ring", "FROZEN1": "low-ring", "NAM8": "low-ring", "GTM_T2": "low-ring", "ORN_T2": "low-ring"}
REGISTERED_ARMS = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8"]
DIAGNOSTIC_ARMS = ["GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]
ESTIMATORS = [("R0", "shipped gate (R0)"), ("CV", "space carving (CV)"), ("C2", "plane closing (C2)"), ("C1", "the blend (C1)")]
BANDS = ["<10", "10-20", "20-40", "40-80", ">=80", "all"]

NAME_ARMS = [
    ("N0", "shipped naming of frozen configuration 1: SigLIP 2 shortlist of 10, MiniCPM-V chooses (reference)", "reference"),
    ("N1", "open chooser, Qwen3-VL-32B over the shortlist and 'none of these'", "open"),
    ("N2", "paid chooser over the same list", "paid"),
    ("N3", "paid free naming, first name priced", "paid"),
    ("N4", "paid chooser over the shortlist plus the paid free names", "paid"),
    ("N5", "open chooser over the shortlist plus the open free names", "open"),
    ("X1", "open chooser over a shortlist of 30", "open"),
    ("X2", "open free naming alone, first name priced", "open"),
    ("O1", "oracle: perfect chooser over the shortlist, exact level (never selectable)", "oracle"),
    ("O1p", "oracle: perfect chooser over the shortlist, price level (never selectable)", "oracle"),
    ("O2", "oracle: every item under its true name (never selectable)", "oracle"),
]
KCAL_LABEL = {"BASE": "registered arm", "CAP": "registered arm", "SEG": "registered arm", "FROZEN1": "registered arm", "NAM8": "registered arm",
              "GTM_T0": "diagnostic arm", "GTM_T2": "diagnostic arm", "ORN_T0": "diagnostic arm", "ORN_T2": "diagnostic arm"}
KCAL_CONTRAST = {"CAP": "C2", "SEG": "C3", "FROZEN1": "C1", "NAM8": "C9"}      # arm minus BASE, results/confirm/main/summary.json


# ------------------------------------------------------------------------------------------------------------------------ plumbing

def repo_root() -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
    return Path(out.stdout.strip())


@dataclass
class Col:
    key: str
    header: str
    kind: str = "text"        # text | int | num | ci   (num and ci carry `dec` decimals; `signed` puts a + on positive values)
    dec: int = 1
    signed: bool = False


@dataclass
class Table:
    name: str
    title: str
    cols: list[Col]
    rows: list[dict] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    note: str = ""
    in_doc: bool = True


class Reader:
    """Reads committed files below the repository root and remembers which ones were read (for the sources line)."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.used: list[str] = []

    def _note(self, rel: str) -> Path:
        if rel not in self.used:
            self.used.append(rel)
        return self.root / rel

    def csv(self, rel: str) -> list[dict]:
        with open(self._note(rel), newline="") as f:
            return list(csv.DictReader(f))

    def json(self, rel: str):
        with open(self._note(rel)) as f:
            return json.load(f)

    def take(self) -> list[str]:
        out, self.used = self.used, []
        return out


def fnum(x, d: int = 1, signed: bool = False) -> str:
    if x is None or x == "":
        return "n/a"
    s = f"{float(x):.{d}f}"
    if float(s) == 0:
        return s.lstrip("+-")
    return "+" + s if signed and float(s) > 0 else s


def fci(t, d: int = 1, signed: bool = False) -> str:
    v, lo, hi = t
    return f"{fnum(v, d, signed)} [{fnum(lo, d, signed)}, {fnum(hi, d, signed)}]"


def display(col: Col, val) -> str:
    if col.kind == "text":
        return "" if val is None else str(val)
    if col.kind == "int":
        return "n/a" if val in (None, "") else str(int(val))
    if col.kind == "num":
        return fnum(val, col.dec, col.signed)
    if col.kind == "ci":
        return "n/a" if val is None else fci(val, col.dec, col.signed)
    raise ValueError(col.kind)


def raw(val) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, float):
        return repr(round(val, 6))
    return str(val)


# ------------------------------------------------------------------------------------------------------------------------ renderers

def csv_headers(t: Table) -> list[str]:
    out = []
    for c in t.cols:
        out += [c.key, c.key + "_lo", c.key + "_hi"] if c.kind == "ci" else [c.key]
    return out


def render_csv(t: Table) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(csv_headers(t))
    for r in t.rows:
        line = []
        for c in t.cols:
            v = r.get(c.key)
            if c.kind == "ci":
                line += ["", "", ""] if v is None else [raw(v[0]), raw(v[1]), raw(v[2])]
            else:
                line.append(raw(v))
        w.writerow(line)
    return buf.getvalue()


def md_cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def render_md_table(t: Table) -> str:
    lines = ["| " + " | ".join(md_cell(c.header) for c in t.cols) + " |", "|" + "---|" * len(t.cols)]
    for r in t.rows:
        lines.append("| " + " | ".join(md_cell(display(c, r.get(c.key))) for c in t.cols) + " |")
    return "\n".join(lines)


TEX_ESC = [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("{", r"\{"), ("}", r"\}"),
           ("<", r"$<$"), (">", r"$>$")]


def tex_cell(s: str) -> str:
    s = s.replace(">=", "\x00GE\x00")
    for a, b in TEX_ESC:
        s = s.replace(a, b)
    s = s.replace("\x00GE\x00", r"$\geq$")
    return re.sub(r"(?<![\w$])-(?=\d)", "$-$", s)                    # a minus sign before a digit, not the hyphen of a range such as 10-20


def render_tex(t: Table, commits: dict[str, str]) -> str:
    align = "".join("l" if c.kind == "text" else "r" for c in t.cols)
    out = [f"% {t.name}: {t.title}", f"% generated by {TOOL}; do not edit",
           "% sources: " + "; ".join(f"{p} (commit {commits.get(p) or '?'})" for p in t.sources),
           f"\\begin{{tabular}}{{{align}}}", "\\toprule",
           " & ".join(tex_cell(c.header) for c in t.cols) + " \\\\", "\\midrule"]
    for r in t.rows:
        out.append(" & ".join(tex_cell(display(c, r.get(c.key))) for c in t.cols) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(out)


def sources_line(t: Table, commits: dict[str, str]) -> str:
    files = "; ".join(f"`{p}` (commit {commits.get(p) or '?'})" for p in t.sources)
    return (f"Files read, with the last commit of each: {files}. Written by `{TOOL}`; the same table as `{TABLE_DIR}/{t.name}.csv` "
            f"(raw values) and `{TABLE_DIR}/{t.name}.tex`.")


def render_block(t: Table, commits: dict[str, str]) -> str:
    parts = [f"**{t.title}**", "", render_md_table(t)]
    if t.note:
        parts += ["", t.note]
    parts += ["", sources_line(t, commits)]
    return "\n".join(parts)


COMMIT_RE = re.compile(r"\(commit [0-9a-f?]+\)")


def mask_commits(text: str) -> str:
    return COMMIT_RE.sub("(commit H)", text)


def git_commit(root: Path, rel: str) -> str:
    out = subprocess.run(["git", "log", "-1", "--format=%h", "--", rel], capture_output=True, text=True, cwd=root)
    return out.stdout.strip()


def commits_of(root: Path, tables: list[Table]) -> dict[str, str]:
    files = sorted({p for t in tables for p in t.sources})
    return {p: git_commit(root, p) for p in files}


def _commit_wrong(root: Path, path: str, h: str) -> str | None:
    """A message when the recorded commit h is wrong for path: it is not the last commit of the file AND the file differs between h and HEAD, unless
    the difference is only added lines (`only_additions`).  A later commit that left the file unchanged is no problem; a hash that this repository does not
    know, as in a published copy with another history, is skipped."""
    if subprocess.run(["git", "cat-file", "-e", h + "^{commit}"], cwd=root, capture_output=True).returncode != 0:
        return None
    cur = git_commit(root, path)
    if cur == h:
        return None
    if subprocess.run(["git", "diff", "--quiet", h, "HEAD", "--", path], cwd=root, capture_output=True).returncode != 0:
        if only_additions(root, h, path):                    # a living document that gained sections: what was read at h is all still there
            return None
        return f"{path}: recorded {h}, last commit {cur}, and the file changed in between"
    return None


def only_additions(root: Path, h: str, path: str) -> bool:
    """True when, between commit h and HEAD, lines were added to `path` and none was removed or changed (git diff --numstat: deleted = 0).
    A document that other workers extend (new sections) is recommitted often; a pin to the version that was read stays right as long as every line
    of that version is still in the file.  A removed or changed line (or a binary or renamed file) is NOT tolerated: the pin must then be re-read."""
    out = subprocess.run(["git", "diff", "--numstat", h, "HEAD", "--", path], cwd=root, capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout.strip():
        return False
    for ln in out.stdout.splitlines():
        cells = ln.split("\t")
        if len(cells) < 3 or not cells[0].isdigit() or cells[1] != "0":
            return False
    return True


def commit_problems(root: Path, tables: list[Table], recorded_text: str) -> list[str]:
    """Hashes printed in `recorded_text` (a document or a tex file) next to the sources of the tables that are wrong (see _commit_wrong)."""
    bad = []
    for t in tables:
        for p in t.sources:
            m = re.search(re.escape(p) + r"`? \(commit ([0-9a-f]+)\)", recorded_text)
            msg = _commit_wrong(root, p, m.group(1)) if m else None
            if msg:
                bad.append(msg)
    return bad


DOC_COMMIT_RE = re.compile(r"`([^`\n]+)` \(commit ([0-9a-f]{7,40})\)")


def doc_commit_problems(root: Path, doc_text: str) -> list[str]:
    """Every "`path` (commit hash)" of a text, generated blocks included: the same rule for each."""
    bad = []
    for path, h in sorted(set(DOC_COMMIT_RE.findall(doc_text))):
        msg = _commit_wrong(root, path, h)
        if msg:
            bad.append(msg)
    return bad


BLOCK_RE = r"(<!--\s*block:\s*{name}\s*-->\n)(.*?)(\n?<!--\s*end:\s*{name}\s*-->)"


def get_block(doc_text: str, name: str) -> str | None:
    m = re.search(BLOCK_RE.format(name=re.escape(name)), doc_text, re.S)
    return None if m is None else m.group(2)


def put_block(doc_text: str, name: str, body: str) -> str:
    pat = re.compile(BLOCK_RE.format(name=re.escape(name)), re.S)
    if pat.search(doc_text) is None:
        raise KeyError(f"the document has no block {name}")
    return pat.sub(lambda m: m.group(1) + body + "\n" + m.group(3).lstrip("\n"), doc_text, count=1)


def kcal_pop_count(rd: Reader, directory: str) -> tuple[int, int]:
    """(plates of the calorie population, plates) of the FROZEN1 rows of a scorer root."""
    sc = [r for r in rd.csv(f"{directory}/rows_scenes.csv") if r["arm"] == "FROZEN1"]
    return sum(1 for r in sc if r["kcal_pop"] == "1"), len(sc)


# ------------------------------------------------------------------------------------------------------------------------ T-S1

def _count_rows(rd: Reader, directory: str, arm: str) -> dict:
    items = [r for r in rd.csv(f"{directory}/rows_items.csv") if r["arm"] == arm]
    scenes = [r for r in rd.csv(f"{directory}/rows_scenes.csv") if r["arm"] == arm]
    found = sum(1 for r in items if r["found"] == "1")
    shares = [float(r["extra_vol_share"]) for r in scenes if r["extra_vol_share"] != ""]
    extras = sum(int(float(r["extras"])) for r in scenes)
    return {"plates": len(scenes), "items": len(items), "found": found, "missed": len(items) - found,
            "missed_pct": 100.0 * (len(items) - found) / len(items) if items else None,
            "extras": extras, "extras_per_plate": extras / len(scenes) if scenes else None,
            "plates_with_extra": sum(1 for r in scenes if int(float(r["extras"])) > 0),
            "absorbed": sum(int(float(r["absorbed"])) for r in scenes),
            "extra_share": 100.0 * sum(shares) / len(shares) if shares else None}


def build_seg_found(rd: Reader) -> Table:
    cols = [Col("set", "set"), Col("arm", "arm"), Col("label", "label"), Col("plates", "plates", "int"), Col("items", "scored items", "int"),
            Col("found", "found", "int"), Col("missed", "missed", "int"), Col("missed_pct", "missed %", "num", 2),
            Col("extras", "extras", "int"), Col("extras_per_plate", "extras per plate", "num", 2),
            Col("plates_with_extra", "plates with an extra", "int"), Col("absorbed", "absorbed fragments", "int"),
            Col("extra_share", "extras' share of the plate's volume, mean %", "num", 1)]
    t = Table("seg_found", "Segmentation of the chain as scored on plates: found, missed and extra items "
              "(counts of the scorer's rows, one row per scored true item and one per plate)", cols)
    for key, directory, name, label in SETS:
        arms = {r["arm"] for r in rd.csv(f"{directory}/rows_scenes.csv")}
        for arm in ["BASE", "CAP", "SEG", "FROZEN1"]:
            if arm in arms:
                c = _count_rows(rd, directory, arm)
                t.rows.append({"set": name, "arm": ARM_NAMES[arm], "label": label, **c})
    t.note = ("A scored true item is found when a kept item of the run is assigned to it, missed otherwise; an extra is a kept item that is neither the "
              "row of a true item nor a fragment of one; an absorbed fragment is a further kept item assigned to a true item that already has its row.")
    t.sources = rd.take()
    return t


def _abs(summary: dict, arm: str) -> dict:
    return summary["absolute"][arm]


def build_seg_registered(rd: Reader) -> Table:
    cols = [Col("set", "set"), Col("capture", "capture"), Col("arm", "arm"), Col("kind", "kind"), Col("label", "label"),
            Col("ape", "median volume error % [95 % CI]", "ci"), Col("signed", "median signed error % of found items [95 % CI]", "ci", 1, True),
            Col("scan_ape", "per-scan volume error % [95 % CI]", "ci")]
    t = Table("seg_registered", "What the chain's masks cost, at the shipped volume estimator: the scorer's arms with the chain's masks and with the true masks "
              "(median volume error, intervals scene-clustered)", cols)
    for key, directory, name, label in SETS[:2]:
        s = rd.json(f"{directory}/summary.json")
        for arm in ["BASE", "SEG", "GTM_T0", "CAP", "FROZEN1", "GTM_T2"]:
            a = _abs(s, arm)
            kind = "true masks and names (diagnostic)" if arm.startswith("GTM") else ("chain's masks" if arm in ("SEG", "FROZEN1") else "shipped masks")
            t.rows.append({"set": name, "capture": CAPTURE[arm], "arm": ARM_NAMES[arm], "kind": kind, "label": label,
                           "ape": a["median_ape"], "signed": a["median_signed_found"], "scan_ape": a["per_scan_volume_ape"]})
    t.sources = rd.take()
    return t


def cost_summary(rows: list[dict]) -> list[str]:
    """One phrase per set of the all-band rows: the range of the difference of medians over the estimators and how many of the scene-clustered intervals
    lie above 0 (below 0).  Written by the generator so that a statement about a set (the families used for fitting against the held-out families, or
    the sensor models) cannot drift away from the rows."""
    out = []
    for name in dict.fromkeys(r["set"] for r in rows):
        rs = [r for r in rows if r["set"] == name]
        vals = [r["diff_scn"][0] for r in rs]
        above = sum(1 for r in rs if r["diff_scn"][1] > 0)
        below = sum(1 for r in rs if r["diff_scn"][2] < 0)
        out.append(f"{name}: {fnum(min(vals), 2, True)} to {fnum(max(vals), 2, True)} points; the scene-clustered interval lies above 0 for {above} of {len(rs)} "
                   f"estimators and below 0 for {below}")
    return out


def build_seg_cost(rd: Reader) -> tuple[Table, Table]:
    cols = [Col("set", "set"), Col("label", "label"), Col("estimator", "volume estimator"), Col("band", "true volume (mL)"), Col("n", "found items", "int"),
            Col("chain", "median error % with the chain's masks", "num", 2), Col("true", "median error % with the true masks", "num", 2),
            Col("diff_scn", "difference of medians, points [95 % CI, scene clusters]", "ci", 2, True),
            Col("diff_fam", "difference of medians, points [95 % CI, family clusters]", "ci", 2, True),
            Col("paired", "median of the paired differences", "num", 2), Col("worse", "share of pairs with the chain worse", "num", 2)]
    t_all = Table("seg_cost", "Cost of the chain's masks in volume error: the same found items scored with the chain's masks and with the true masks "
                  "(all size bands)", cols)
    t_band = Table("seg_cost_bands", "Cost of the chain's masks in volume error by size band", cols, in_doc=False)
    sets = [("val", "results/fullplates/stage2/cost2.csv", "validation plates (C)", "development"),
            ("main", "results/fullplates/stage2/cost2.csv", "first sealed set, iPhone LiDAR model, families used for fitting", "development"),
            ("v3b_nom", "results/fullplates/stage2/cost2.csv", "first sealed set, second sensor model nominal, families used for fitting", "development"),
            ("main", "results/fullplates/stage2/hold2_cost.csv", "first sealed set, iPhone LiDAR model, held-out families (committed table quoted)", "development"),
            ("v3b_nom", "results/fullplates/stage2/hold2_cost.csv", "first sealed set, second sensor model nominal, held-out families (committed table quoted)",
             "development")]
    for root, path, name, label in sets:
        rows = {(r["root"], r["band"], r["arm"]): r for r in rd.csv(path)}
        for band in BANDS:
            for est, est_name in ESTIMATORS:
                if (root, band, est) not in rows:           # the validation plates have no item below 10 mL
                    continue
                r = rows[(root, band, est)]
                row = {"set": name, "label": label, "estimator": est_name, "band": "all" if band == "all" else band, "n": int(r["n"]),
                       "chain": float(r["median_ape_chain"]), "true": float(r["median_ape_true"]),
                       "diff_scn": (float(r["diff_of_medians"]), float(r["diff_scn_lo"]), float(r["diff_scn_hi"])),
                       "diff_fam": (float(r["diff_of_medians"]), float(r["diff_fam_lo"]), float(r["diff_fam_hi"])),
                       "paired": float(r["median_of_paired_diffs"]), "worse": float(r["share_chain_worse"])}
                t_band.rows.append(row)
                if band == "all":
                    t_all.rows.append(row)
    t_all.note = ("Difference of medians = median error with the chain's masks minus median error with the true masks on the same found items; a positive "
                  "value is a cost of the chain's masks. Every plate used here was looked at before, so every row is development evidence. By set, over the "
                  "four volume estimators: " + "; ".join(cost_summary(t_all.rows)) + ".")
    t_all.sources = t_band.sources = rd.take()
    return t_all, t_band


# ------------------------------------------------------------------------------------------------------------------------ T-N1

def _nm(rows: list[dict], table: str, metric: str, scope: str, arm: str) -> dict | None:
    for r in rows:
        if r["table"] == table and r["metric"] == metric and r["scope"] == scope and r["arm"] == arm:
            return r
    return None


def _tri(r: dict | None):
    if r is None or r["value"] == "":                  # a level that the study did not compute (the oracle O1p on the held-out families)
        return None
    return float(r["value"]), float(r["lo"]), float(r["hi"])


def build_name_cal(rd: Reader) -> Table:
    rows = rd.csv("results/namer2/tables.csv")
    sel = rd.json("results/namer2/selection.json")
    cols = [Col("arm", "arm"), Col("what", "what it is"), Col("kind", "kind"),
            Col("ape", "median per-plate calorie error % [95 % CI], 167 plates", "ci"),
            Col("diff", "difference to N0, points [95 % CI]", "ci", 1, True),
            Col("d_v", "difference on V, points", "num", 1, True), Col("d_d", "on D", "num", 1, True), Col("d_s", "on S-FIT", "num", 1, True),
            Col("worst", "worst set, points (limit +2.0)", "num", 1, True), Col("qualifies", "qualifies by the declared rule")]
    t = Table("name_cal", "Second naming study: calorie error per plate of each naming arm on the plates used for selection (development)", cols)
    for arm, what, kind in NAME_ARMS:
        a = _tri(_nm(rows, "A_plate_ape", "median_ape_pct", "pooled", arm))
        d = _tri(_nm(rows, "B_diff_to_n0", "median_diff_pts", "pooled", arm))
        sets = {}
        for scope, key in (("V", "d_v"), ("D", "d_d"), ("S-FIT", "d_s")):
            r = _nm(rows, "B_diff_to_n0", "median_diff_pts", scope, arm)
            sets[key] = None if r is None else float(r["value"])
        worst = _nm(rows, "E_qualification", "worst_set_diff_pts", "pooled", arm)
        q = _nm(rows, "E_qualification", "qualifies_proposal", "pooled", arm)
        qual = "reference" if arm == "N0" else ("never selectable" if kind == "oracle" else ("yes" if q["value"] == "1" else "no"))
        t.rows.append({"arm": arm, "what": what, "kind": kind, "ape": a, "diff": d, **sets,
                       "worst": None if worst is None else float(worst["value"]), "qualifies": qual})
    n = {s: next(r["n"] for r in rows if r["table"] == "A_plate_ape" and r["scope"] == s and r["arm"] == "N0") for s in ("V", "D", "S-FIT", "pooled")}
    t.note = (f"Plates: V (validation) {n['V']}, D (older development) {n['D']}, S-FIT (first sealed set without the held-out families) {n['S-FIT']}, pooled "
              f"{n['pooled']}. Decision recorded in `results/namer2/selection.json`: {sel['decision']}; selected arm {sel['selected']}; arms scored "
              f"{len(sel['selectable_scored'])}; arms that qualify {len(sel['qualifying'])}. Rule (`{sel['rule']}`): the pooled interval of the difference to N0 lies "
              f"below 0 and no set is worse than +2.0 points. The shipped naming N0 on its own: " + "; ".join(
                  f"{sc} {fci(_tri(_nm(rows, 'A_plate_ape', 'median_ape_pct', sc, 'N0')), 1)} % ({n[sc]} plates)" for sc in ("V", "D", "S-FIT", "pooled")) +
              f". A plate's value is the absolute percentage error of the plate's calorie total with "
              f"the arm's names (on S-FIT without the items of the held-out families); the table gives the median over plates. Intervals: scene-clustered percentile bootstrap, B = 10 000 "
              f"(a plate is a cluster), as declared in `docs/NAMER2.md`.")
    t.sources = rd.take()
    return t


def build_name_levels(rd: Reader) -> Table:
    rows = rd.csv("results/namer2/tables.csv")
    cols = [Col("arm", "arm"), Col("n", "items", "int"), Col("exact", "exact name, % [95 % CI]", "ci"), Col("price", "same price, % [95 % CI]", "ci"),
            Col("judged", "judged right, % [95 % CI]", "ci"), Col("d_judged", "judged, difference to N0, points [95 % CI]", "ci", 1, True)]
    t = Table("name_levels", "Second naming study: how often the item gets the right name, at three levels, pooled over the three sets (development)", cols)
    for arm, _, _ in NAME_ARMS:
        n = _nm(rows, "C_levels", "exact_pct", "pooled", arm)["n"]
        dj = _tri(_nm(rows, "C2_levels_diff", "both_diff_pp", "pooled", arm))
        t.rows.append({"arm": arm, "n": int(n), "exact": _tri(_nm(rows, "C_levels", "exact_pct", "pooled", arm)),
                       "price": _tri(_nm(rows, "C_levels", "price_pct", "pooled", arm)),
                       "judged": _tri(_nm(rows, "C_levels", "both_pct", "pooled", arm)), "d_judged": dj})
    n_val = rd.json("results/frozen/val/summary.json")["absolute"]["FROZEN1"]["n_items"]
    n_dev = rd.json("results/frozen/dev/summary.json")["absolute"]["FROZEN1"]["n_items"]
    n_main = rd.json("results/confirm/main/summary.json")["absolute"]["FROZEN1"]["n_items"]
    n_hold = int(_nm(rd.csv("results/namer2/hold.csv"), "C_levels", "exact_pct", "S-HOLD", "N0")["n"])
    totals = {r["n"] for r in t.rows}
    if totals != {n_val + n_dev + n_main - n_hold}:
        raise SystemExit(f"the items of the level table ({sorted(totals)}) are not the scored items of the three sets "
                         f"({n_val} + {n_dev} + {n_main} - {n_hold})")
    t.note = ("Exact: the name equals the true name; same price: the name maps to the same calorie-table row as the true name; judged: exact, or both "
              "language-model judges accept the name (rubric of the name-judge study). Items: every scored item of the validation plates "
              f"({n_val}), of the older development plates ({n_dev}) and of the first sealed set without the held-out families ({n_main - n_hold} = {n_main} - {n_hold}), "
              "whether or not its plate is in the calorie population, so this table is not over the plates of the calorie-error table above. "
              "Intervals are scene-clustered, B = 10 000.")
    t.sources = rd.take()
    return t


def build_name_hold(rd: Reader) -> Table:
    rows = rd.csv("results/namer2/hold.csv")
    cols = [Col("arm", "arm"), Col("plates", "plates", "int"), Col("ape", "median per-plate calorie error % [95 % CI]", "ci"),
            Col("diff", "difference to N0, points [95 % CI]", "ci", 1, True), Col("n", "items", "int"), Col("exact", "exact name, % [95 % CI]", "ci"),
            Col("price", "same price, % [95 % CI]", "ci"), Col("judged", "judged right, % [95 % CI]", "ci")]
    t = Table("name_hold", "Second naming study: the held-out families, scored once after the selection was committed (only N0 and the oracles, "
              "because N0 stayed)", cols)
    for arm in ("N0", "O1", "O1p", "O2"):
        a = _nm(rows, "A_plate_ape", "median_ape_pct", "S-HOLD", arm)
        d = _tri(_nm(rows, "B_diff_to_n0", "median_diff_pts", "S-HOLD", arm))
        t.rows.append({"arm": arm, "plates": int(a["n"]), "ape": _tri(a), "diff": d, "n": int(_nm(rows, "C_levels", "exact_pct", "S-HOLD", arm)["n"]),
                       "exact": _tri(_nm(rows, "C_levels", "exact_pct", "S-HOLD", arm)), "price": _tri(_nm(rows, "C_levels", "price_pct", "S-HOLD", arm)),
                       "judged": _tri(_nm(rows, "C_levels", "both_pct", "S-HOLD", arm))})
    n_pop, n_plates = kcal_pop_count(rd, "results/confirm/main")
    t.note = (f"Plates: the plates of the calorie population of the first sealed set ({n_pop} of {n_plates} plates) that hold at least one item of a held-out family; "
              "a plate's value uses only its held-out items, so these plates overlap with the S-FIT plates of the table above (both are taken from the same "
              f"{n_pop} plates; a plate value there uses the plate's other items). Items: every scored item of the held-out families, on all plates of the first "
              "sealed set. Intervals: scene-clustered percentile bootstrap, B = 10 000, as declared in `docs/NAMER2.md`. Scored once, after the selection "
              "was committed; development.")
    t.sources = rd.take()
    return t


def build_name_registered(rd: Reader) -> Table:
    """The two registered naming hypotheses of the first sealed test: H3a (SEG minus BASE) and H4 (FROZEN1 minus NAM8), right name on the right item."""
    s = rd.json("results/confirm/main/summary.json")
    if s["B"] != 10000:
        raise SystemExit("the interval note of name_registered assumes B = 10 000")
    cols = [Col("hyp", "hypothesis"), Col("what", "what is compared (arm minus arm)"), Col("diff", "difference at the same-price level, percentage points [95 % CI, scene clusters]", "ci", 1, True),
            Col("fam", "same, family clusters [95 % CI]", "ci", 1, True), Col("p_holm", "Holm-adjusted p", "num", 4),
            Col("verdict", "verdict of the first sealed test's document"), Col("exact", "same contrast at the exact-name level, percentage points [95 % CI, scene clusters]", "ci", 1, True),
            Col("label", "label")]
    t = Table("name_registered", "Registered naming results of the first sealed test: share of true items that get the right name (iPhone LiDAR model, all scored items of the 285 plates)", cols)
    for hyp, contrast, what in (("H3a", "C3", "new segmentation and naming, standard capture (SEG) minus shipped pipeline (BASE)"),
                                ("H4", "C7", "frozen configuration 1 minus the same chain with the shipped 8B namer (NAM8)")):
        h = s["hypotheses"][hyp]
        c = s["contrasts"][contrast]
        price, exact = c["rnri_price"], c["rnri_exact"]
        if abs(price["point"] - h["point"]) > 1e-12 or abs(price["lo"] - h["lo"]) > 1e-12 or abs(price["hi"] - h["hi"]) > 1e-12:
            raise SystemExit(f"{hyp} and contrast {contrast} of the summary disagree")
        fam = h["family_clustered"]
        t.rows.append({"hyp": hyp, "what": what, "diff": tuple(100.0 * x for x in (price["point"], price["lo"], price["hi"])),
                       "fam": tuple(100.0 * x for x in (fam["point"], fam["lo"], fam["hi"])), "p_holm": h["p_holm"], "verdict": h["label"],
                       "exact": tuple(100.0 * x for x in (exact["point"], exact["lo"], exact["hi"])), "label": "sealed test"})
    n_items, n_scn = _abs(s, "BASE")["n_items"], _abs(s, "BASE")["n_scenes"]
    fam_units = s["contrasts"]["C3"]["rnri_price_family_clustered"]["n_scenes"]
    t.note = (f"Right name on the right item: the share of the {n_items} scored true items of all {n_scn} plates (not the calorie population) that get a kept item with "
              "the right name; same price: the name maps to the same calorie-table row as the true name; exact: the name equals the true name. Registered "
              "before the run, in the Holm family H2, H3a, H4 and H5 of the registration; scored once on the first sealed set (label: sealed test); the set "
              f"is a development set for anything done with it since. Intervals: scene-clustered ({n_scn} plates) and family-clustered ({fam_units} family "
              "units) percentile bootstrap, B = 10 000. Same rows as the contrasts C3 and C7 of `results/confirm/main/summary.json`.")
    t.sources = rd.take()
    return t


# ------------------------------------------------------------------------------------------------------------------------ T-D1

def build_density_counts(rd: Reader) -> Table:
    """The rows of the density table as committed (the document that describes it counts an older state of 163 rows)."""
    import statistics
    rows = rd.csv("data/density/bulk_density.csv")
    cols = [Col("what", "rows of"), Col("rows", "rows", "int"), Col("median", "median bulk density, g/mL", "num", 2)]
    t = Table("density_counts", "The density table `data/density/bulk_density.csv` as committed: rows by kind and the median bulk density (counted by the generator)", cols)
    for kind in ("pile", "pieces", "puree", "liquid", "solid", "leaf"):
        vals = [float(r["bulk_density_g_ml"]) for r in rows if r["kind"] == kind]
        t.rows.append({"what": f"kind {kind}", "rows": len(vals), "median": statistics.median(vals)})
    est = [r for r in rows if r["is_estimate"] == "1"]
    mat = [r for r in rows if r["material_density_g_ml"] != ""]
    t.rows.append({"what": "all rows", "rows": len(rows), "median": statistics.median(float(r["bulk_density_g_ml"]) for r in rows)})
    t.rows.append({"what": "rows flagged as estimates (is_estimate = 1)", "rows": len(est), "median": None})
    t.rows.append({"what": "rows with a material density", "rows": len(mat), "median": None})
    t.note = ("Counted from the file; `docs/density.md` and `data/density/sources.md` describe the state of 2026-10-16 (163 rows) and were not rewritten when rows "
              "were added. The medians by kind equal the document's to two decimals.")
    t.sources = rd.take()
    return t


# ------------------------------------------------------------------------------------------------------------------------ T-K1

def build_kcal_arms(rd: Reader) -> Table:
    s = rd.json("results/confirm/main/summary.json")
    v = rd.json("results/frozen/val/summary.json")
    n_pop, n_all = kcal_pop_count(rd, "results/confirm/main")
    n_val_pop, n_val = kcal_pop_count(rd, "results/frozen/val")
    shared = {(_abs(s, a)["n_items"], _abs(s, a)["n_scenes"]) for a in REGISTERED_ARMS + DIAGNOSTIC_ARMS}
    if len(shared) != 1:
        raise SystemExit("the arms of the first sealed test do not share one population of scored items and plates")
    n_items, n_scn = shared.pop()
    cols = [Col("arm", "arm"), Col("kind", "kind"), Col("ape", "per-plate calorie error, median % [95 % CI]", "ci"),
            Col("signed", "per-plate signed error, median % [95 % CI]", "ci", 1, True),
            Col("contrast", "difference to the shipped pipeline, points [95 % CI]", "ci", 1, True),
            Col("rnri", f"right name on the right item, same price, % [95 % CI]; all {n_items} items of all {n_scn} plates", "ci"),
            Col("val_ape", "validation plates, per-plate calorie error % [95 % CI] (development)", "ci")]
    t = Table("kcal_arms", "Calories end to end per plate, the arms of the first sealed test (iPhone LiDAR model)", cols)
    for arm in REGISTERED_ARMS + DIAGNOSTIC_ARMS:
        a = _abs(s, arm)
        c = s["contrasts"].get(KCAL_CONTRAST.get(arm, ""), {}).get("per_plate_kcal_ape") if arm in KCAL_CONTRAST else None
        t.rows.append({"arm": ARM_NAMES[arm], "kind": KCAL_LABEL[arm], "ape": a["per_plate_kcal_ape"], "signed": a["per_plate_kcal_signed"],
                       "contrast": None if c is None else (c["point"], c["lo"], c["hi"]),
                       "rnri": tuple(100.0 * x for x in a["rnri_price"]),
                       "val_ape": _abs(v, arm)["per_plate_kcal_ape"]})
    t.note = (f"Population by column. The calorie columns (per-plate error, signed error, difference to the shipped pipeline): the calorie population of the "
              f"first sealed set, {n_pop} of {n_all} plates (every scored item has mass and calories and the manifest marks no suspect mass). The validation "
              f"column: the {n_val_pop} of {n_val} validation plates that have a complete calorie truth (development). The column right name on the right item: "
              f"all {n_items} scored items of all {n_scn} plates of the first sealed set, not the calorie population (it needs no calorie truth), as published by the "
              "scorer. Sealed test: the registered arms of the first sealed set. The diagnostic arms use true masks or true names by construction and no decision "
              "depends on them. Intervals: scene-clustered bootstrap, B = 10 000.")
    t.sources = rd.take()
    return t


def build_kcal_decomp(rd: Reader) -> Table:
    terms = {(r["set"], r["arm"]): r for r in rd.csv("results/confirm_anatomy/q4_kcal_terms.csv")}
    canc = {(r["set"], r["arm"]): r for r in rd.csv("results/confirm_anatomy/q4_cancellation.csv")}

    def tri(r, key):
        return (float(r[key]), float(r[key + "_lo"]), float(r[key + "_hi"]))

    cols = [Col("arm", "arm"), Col("plates", "plates", "int"), Col("ape", "per-plate calorie error as published, median % [95 % CI]", "ci"),
            Col("signed", "signed error e, median % [95 % CI]", "ci", 1, True), Col("V", "volume term V, median [95 % CI]", "ci", 1, True),
            Col("R", "calories-per-millilitre term R, median [95 % CI]", "ci", 1, True), Col("X", "cross term X, median [95 % CI]", "ci", 1, True),
            Col("ape_vol", "error if the volume were exact, median % [95 % CI]", "ci"), Col("ape_kpm", "error if calories per mL were exact, median % [95 % CI]", "ci")]
    t = Table("kcal_decomp", "Anatomy of the calorie error of the first sealed set: volume term and calories-per-millilitre term "
              "(exploratory, post hoc, not pre-registered)", cols)
    for arm in ("BASE", "CAP", "SEG", "FROZEN1"):
        a, b = terms[("sealed", arm)], canc[("sealed", arm)]
        t.rows.append({"arm": ARM_NAMES[arm], "plates": int(a["plates (kcal population)"]), "ape": tri(a, "per-plate kcal APE"),
                       "signed": tri(a, "median signed error e"), "V": tri(a, "median V volume"), "R": tri(a, "median R total"),
                       "X": tri(a, "median X cross"), "ape_vol": tri(b, "APE if volume were exact (oracle)"),
                       "ape_kpm": tri(b, "APE if kcal per mL were exact (oracle)")})
    t.note = ("e = V + R + X plus the missed and spurious items (zero in the median). V is the calorie-weighted volume error, R the error of calories per "
              "millilitre (density, calories per gram and names together), X the cross term. Medians of terms do not add up to the median of e. Label of "
              "the source tables: exploratory, post hoc, not pre-registered. Intervals: scene-clustered, B = 10 000.")
    t.sources = rd.take()
    return t


# ------------------------------------------------------------------------------------------------------------------------ driver

def build_all(root: Path) -> list[Table]:
    rd = Reader(root)
    cost, bands = build_seg_cost(rd)
    out = [build_seg_found(rd), build_seg_registered(rd), cost, bands, build_name_registered(rd), build_name_cal(rd), build_name_levels(rd), build_name_hold(rd),
           build_kcal_arms(rd), build_kcal_decomp(rd), build_density_counts(rd)]
    return out


def render_all(root: Path) -> dict:
    """{relative path: text} of every file and the new text of every block of the document, computed from the committed files."""
    tables = build_all(root)
    commits = commits_of(root, tables)
    files: dict[str, str] = {}
    blocks: dict[str, str] = {}
    for t in tables:
        files[f"{TABLE_DIR}/{t.name}.csv"] = render_csv(t)
        files[f"{TABLE_DIR}/{t.name}.tex"] = render_tex(t, commits)
        if t.in_doc:
            blocks[t.name] = render_block(t, commits)
    return {"tables": tables, "commits": commits, "files": files, "blocks": blocks}


def check(root: Path) -> list[str]:
    """Differences between the committed files and the documents and a fresh rendering (commit hashes masked)."""
    r = render_all(root)
    diffs: list[str] = []
    for rel, text in r["files"].items():
        p = root / rel
        if not p.is_file():
            diffs.append(f"missing file {rel}")
        elif mask_commits(p.read_text()) != mask_commits(text):
            diffs.append(f"file differs: {rel}")
    doc = root / DOC
    if not doc.is_file():
        return diffs + [f"missing document {DOC}"]
    dtext = doc.read_text()
    for name, body in r["blocks"].items():
        cur = get_block(dtext, name)
        if cur is None:
            diffs.append(f"block {name} is not in {DOC}")
        elif mask_commits(cur.strip("\n")) != mask_commits(body):
            diffs.append(f"block differs: {name}")
    return diffs


def write(root: Path, require_commits: bool = True) -> None:
    r = render_all(root)
    missing = sorted(p for p, h in r["commits"].items() if not h)
    if missing and require_commits:
        raise SystemExit("these sources have no commit (a table is only written from committed files): " + ", ".join(missing))
    for rel, text in r["files"].items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    doc = root / DOC
    dtext = doc.read_text()
    for name, body in r["blocks"].items():
        dtext = put_block(dtext, name, body)
    doc.write_text(dtext)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["write", "check", "list"])
    ap.add_argument("--root", type=Path, default=None)
    a = ap.parse_args(argv)
    root = (a.root or repo_root()).resolve()
    if a.cmd == "write":
        write(root)
        print("written:", ", ".join(sorted(render_all(root)["files"])[:3]), "...")
    elif a.cmd == "list":
        for t in build_all(root):
            print(f"{t.name}: {len(t.rows)} rows; reads {', '.join(t.sources)}")
    else:
        diffs = check(root)
        for d in diffs:
            print(d)
        print("OK: every table and block equals its rendering" if not diffs else f"{len(diffs)} difference(s)")
        sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main()
