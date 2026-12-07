#!/usr/bin/env python3
"""Writeup kit, density and calorie track: tables, generated blocks and charts of docs/writeup/par_calories.md.

Everything is read from COMMITTED result files of the track (results/par_kcal/...) and copied or computed here; no number is typed
into the generated blocks.  Standard library only, except the charts (matplotlib, imported only by --figures).

    python pipeline/tools/writeup_par_kcal.py --write           # rewrite the generated blocks of the md and the tables docs/writeup/tables/par_kcal_*.csv and .tex
    python pipeline/tools/writeup_par_kcal.py --check           # exit 1 if a block, a table file or a chart file differs from what --write would produce
    python pipeline/tools/writeup_par_kcal.py --check-numbers   # exit 1 if a number of the prose (outside the generated blocks) is not found in a listed source file
    python pipeline/tools/writeup_par_kcal.py --figures         # draw docs/writeup/figures/par_kcal_*.pdf and .png (needs matplotlib)

Options: --md PATH (default docs/writeup/par_calories.md), --mask-commits (compare blocks without the commit hashes; the test uses it).
A generated block sits between the lines  <!-- BEGIN GENERATED par:NAME -->  and  <!-- END GENERATED par:NAME -->.
The commit printed with each source is `git log -1 --format=%h -- <path>`.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MD_REL = "docs/writeup/par_calories.md"
TABLE_DIR = "docs/writeup/tables"
FIG_DIR = "docs/writeup/figures"
PFX = "par_kcal_"
BEGIN_FMT = "<!-- BEGIN GENERATED par:{} -->"
END_FMT = "<!-- END GENERATED par:{} -->"
BLOCK_RE = re.compile(r"<!-- BEGIN GENERATED par:([A-Za-z0-9_]+) -->.*?<!-- END GENERATED par:\1 -->", re.S)

K0A = "results/par_kcal/k0a/tables.md"
K1 = "results/par_kcal/k1/tables.md"
HO1 = "results/par_kcal/heldout"
HO2 = "results/par_kcal/heldout2"
LOO = HO2 + "/loo"
K7 = "results/par_kcal/k7"
VOC = "results/par_kcal/vocab"
LINES = "results/par_kcal/lines"
DOC = "docs/KCAL_STAGE.md"
SESSION = "docs/KCAL_SESSION.md"
# files that the prose cites or takes numbers from but that no table reads
PROSE_SOURCES = [DOC, SESSION, LINES + "/README.md", LINES + "/AFTER_READING.md", VOC + "/README.md", VOC + "/check_v0/README.md",
                 VOC + "/check_v0/summary.md", HO1 + "/tables.md", HO2 + "/tables.md", LOO + "/tables.md", "docs/DATA_ATTRIBUTION.md"]

INTERVAL_TEXT = "Intervals: 95 % percentile bootstrap over whole food families, 10000 resamples."

_used: dict = {}
_commits: dict = {}


# ------------------------------------------------------------------ reading
def P(rel):
    return ROOT / rel


def use(rel):
    _used.setdefault(rel, None)
    return rel


def rd_text(rel):
    use(rel)
    return P(rel).read_text(encoding="utf-8")


def rd_csv(rel):
    use(rel)
    with open(P(rel), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if not ln.startswith("#")))


def rd_json(rel):
    use(rel)
    return json.loads(P(rel).read_text(encoding="utf-8"))


def md_tables(rel):
    """All pipe tables of a markdown file as [heading, rows]; rows[0] is the header row."""
    out, head, cur = [], "", None
    for ln in rd_text(rel).splitlines():
        if ln.startswith("#"):
            head, cur = ln.lstrip("#").strip(), None
        elif ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if cur is None:
                cur = [head, []]
                out.append(cur)
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                continue
            cur[1].append(cells)
        else:
            cur = None
    return out


def find_table(tabs, prefix):
    for head, rows in tabs:
        if head.startswith(prefix):
            return [dict(zip(rows[0], r)) for r in rows[1:]]
    raise KeyError(prefix)


def pick(rows, **kw):
    for r in rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    raise KeyError(kw)


def commit_of(rel):
    if rel not in _commits:
        try:
            r = subprocess.run(["git", "log", "-1", "--format=%h", "--", rel], cwd=str(ROOT), capture_output=True, text=True, timeout=120)
            c = r.stdout.strip()
            _commits[rel] = c if (r.returncode == 0 and c) else "not recorded"
        except Exception:
            _commits[rel] = "not recorded"
    return _commits[rel]


# --------------------------------------------------------------- formatting
def num(x, nd=1):
    s = f"{float(x):.{nd}f}"
    if s.startswith("-") and float(s) == 0:
        s = s[1:]
    return s


def ci(m, lo, hi, nd=1):
    return f"{num(m, nd)} [{num(lo, nd)}, {num(hi, nd)}]"


def pci(share, lo, hi):
    return f"{num(float(share) * 100)} % [{num(float(lo) * 100)}, {num(float(hi) * 100)}]"


def pct(a, b):
    return num(100.0 * float(a) / float(b))


def ape_ci(r):
    return ci(r["median_ape"], r["median_ape_lo"], r["median_ape_hi"])


def mean_ci(r):
    return ci(r["mean_ape"], r["mean_ape_lo"], r["mean_ape_hi"])


def p90_ci(r):
    return ci(r["p90_ape"], r["p90_ape_lo"], r["p90_ape_hi"])


def sgn_ci(r):
    return ci(r["median_signed"], r["median_signed_lo"], r["median_signed_hi"])


# ------------------------------------------------------------------- tables
class T:
    def __init__(self, name, title, label, header, rows, caption, sources):
        self.name, self.title, self.label = name, title, label
        self.header, self.rows, self.caption, self.sources = header, [[str(c) for c in r] for r in rows], caption, sources


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |")
    return "\n".join(out)


def render_block(t):
    src = ", ".join(f"`{s}` (commit {commit_of(s)})" for s in t.sources)
    lines = [BEGIN_FMT.format(t.name), "", f"**{t.title}**", "", md_table(t.header, t.rows), "",
             f"Evidence label: **{t.label}**. {t.caption}", "",
             f"Source: {src}. Table files: `{TABLE_DIR}/{PFX}{t.name}.csv` and `.tex`.", "", END_FMT.format(t.name)]
    return "\n".join(lines)


def to_csv(t):
    import io
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(t.header)
    w.writerows(t.rows)
    return buf.getvalue()


_TEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
        "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"$<$", ">": r"$>$"}


def tex_escape(s):
    return "".join(_TEX.get(c, c) for c in s)


def to_tex(t):
    align = "".join("r" if all(re.fullmatch(r"-?[\d.]+", r[i]) for r in t.rows) else "l" for i in range(len(t.header)))
    lines = ["\\begin{tabular}{%s}" % align, "\\toprule", " & ".join(tex_escape(h) for h in t.header) + " \\\\", "\\midrule"]
    lines += [" & ".join(tex_escape(c) for c in r) + " \\\\" for r in t.rows]
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- names
K1_NAMES = {
    "S": "Shipped rule (the reference)",
    "K": "One constant density for all foods [K]",
    "Mk": "Median density of the foods of the same shipped kind [Mk]",
    "Mg": "Median density of the foods of the same nutrition-database group [Mg]",
    "C0": "Density computed from the food's composition, no air [C0]",
    "C1a": "Composition density times one air factor [C1a]",
    "C1k": "Composition density times an air factor per shipped kind [C1k]",
    "C1g": "Composition density times an air factor per food group [C1g]",
    "Bsc": "Geometric mean of the shipped rule and the group-corrected composition density [Bsc]",
    "Gsc": "Shipped rule where its row matched exactly or by synonym, else group-corrected composition density [Gsc]",
    "Sk": "Shipped rule times a class factor per shipped kind [Sk]",
    "Sg": "Shipped rule times a class factor per food group [Sg]",
    "W": "Whole-piece rule for produce [W]",
    "Bsm": "Geometric mean of the shipped rule and the food-group median [Bsm]",
    "F": "Reference: mean density of the other objects of the same food, needs the food [F]",
    "D(S)": "Measured row: geometric-mean density of the other objects of the food [D]",
    "Dsh(S)": "Measured row shrunk towards the shipped rule's value, the form of versions 1 and 2 [Dsh]",
}
METHOD = {"S": "shipped rule", "F1": "version 1 as frozen", "F2": "version 2 as frozen", "L": "leave-one-object-out row"}
STRATUM = {"all": "all mass-ok objects", "R2": "foods with a row in version 2 only", "R0": "foods without a row in either version"}
KIND = {"pieces": "pieces", "pile": "pile", "single": "single (whole items)", "solid": "solid", "puree": "puree"}
# the reference runs of the volume stage; the source calls reference runs 1 to 4 BASE, SEG, CAP and NAM8
ARM = {"BASE": "reference run 1", "SEG": "reference run 2", "CAP": "reference run 3", "NAM8": "reference run 4", "FROZEN1": "frozen configuration 1", "all": "all five runs"}


def plain(s):
    return re.sub(r"\s*\[[^\]]*\]$", "", s)


# ----------------------------------------------------------------- builders
def b_shipped_rule():
    t1 = find_table(md_tables(K0A), "T1 All objects")

    def row(start, end):
        for d in t1:
            if d["subset"].startswith(start) and d["subset"].endswith(end):
                return d
        raise KeyError((start, end))
    spec = [("Shipped rule: mass at the true volume and the true name", "shipped rule: mass", "(primary)"),
            ("Same, with the objects whose sheet weight is suspect added", "shipped rule: mass", "(with suspect)"),
            ("Reference: mean density of the other objects of the same food (needs the food)", "line F:", "(primary)"),
            ("Reference: one constant density for all foods", "line K:", "(primary)"),
            ("Shipped energy lookup alone: kcal per 100 g at the true name", "shipped kcal per 100 g", "(primary)"),
            ("kcal at the true volume (shipped mass times shipped energy lookup)", "kcal at true volume", "(primary)")]
    rows = []
    for label, start, end in spec:
        d = row(start, end)
        rows.append([label, d["n obj"], d["n fam"], d["median APE [95% CI]"], d["p90 APE [95% CI]"], d["median signed [95% CI]"]])
    return T("shipped_rule", "The shipped density rule at the true volume and the true name, development objects", "development",
             ["quantity", "objects", "families", "median APE [95 % CI]", "90th percentile of APE [95 % CI]", "median signed error [95 % CI]"], rows,
             "APE is the absolute percentage error of the predicted against the sheet value. The primary line leaves out objects whose sheet weight is flagged as suspect. "
             + INTERVAL_TEXT, [K0A])


def b_shipped_by_kind():
    t2 = find_table(md_tables(K0A), "T2 By shipped kind: shipped rule: mass at true volume and true name")
    rows = []
    for d in t2:
        if "(with suspect)" in d["subset"]:
            continue
        flag = "†" in d["n fam"]
        rows.append([KIND.get(d["subset"], d["subset"]), d["n obj"], d["n fam"].replace("†", ""), d["median APE [95% CI]"], d["median signed [95% CI]"],
                     "no (fewer than 5 families)" if flag else "yes"])
    return T("shipped_by_kind", "The shipped density rule at the true volume, by the kind the rule gives the food", "development",
             ["shipped kind", "objects", "families", "median APE [95 % CI]", "median signed error [95 % CI]", "interval meaningful"], rows,
             "The kind is how the shipped rule treats the food: whole items (single) use the material density, the other kinds a bulk (cup) density. Primary objects only. " + INTERVAL_TEXT,
             [K0A])


def b_new_food():
    tab = find_table(md_tables(K1), "T1 NEW FOOD (leave-one-family-out), primary objects")
    d = {r["estimator"]: r for r in tab}
    rows = []
    for k in ["S", "K", "Mk", "Mg", "C0", "C1a", "C1k", "C1g", "Bsc", "Gsc", "Sk", "Sg", "W", "Bsm"]:
        r = d[k]
        rows.append([K1_NAMES[k], r["n obj"], r["n fam"], r["median APE [95% CI]"], r["against S: difference of the medians [95% CI]"], r["word"]])
    return T("new_food", "Name-only density estimators for a food without a measured row (leave-one-family-out), development objects", "development",
             ["method", "objects", "families", "median APE [95 % CI]", "difference of medians against the shipped rule [95 % CI]", "word"], rows,
             "Each method is fitted on the other families and scored on the left-out family, at the true volume and the true name. The word is BETTER only when the interval of the difference "
             "lies entirely below zero and the median of the per-object differences is negative; WORSE is the mirror image; DISAGREE when the two point estimates have opposite signs. "
             "Four diagnostic variants that use the object's own sheet composition are in the source and are not shown (not deployable). " + INTERVAL_TEXT, [K1])


def b_seen_food():
    tab = find_table(md_tables(K1), "T2 SEEN FOOD (leave-one-object-out), primary objects")
    d = {r["estimator"]: r for r in tab}
    rows = []
    for k in ["S", "F", "D(S)", "Dsh(S)"]:
        r = d[k]
        rows.append([K1_NAMES[k], r["n obj"], r["n fam"], r["median APE [95% CI]"], r["against S: difference of the medians [95% CI]"],
                     r["against S: median of per-object differences [95% CI]"], r["word"]])
    return T("seen_food", "A measured density row for a food that has measured objects (leave-one-object-out), development objects", "development",
             ["method", "objects", "families", "median APE [95 % CI]", "difference of medians against the shipped rule [95 % CI]",
              "median of per-object differences [95 % CI]", "word"], rows,
             "Each object is scored with a row built from the other objects of its food; the object itself never trains. This is a cross-validated figure inside the development objects, not a held-out one. "
             + INTERVAL_TEXT, [K1])


def b_ranges():
    h1 = rd_json("results/par_kcal/frozen/halfwidths.json")["half_widths"]
    h2 = rd_json("results/par_kcal/v2/halfwidths.json")["half_widths"]
    qn = {"mass": "mass", "kcal_e0": "kcal, shipped energy lookup", "kcal_e1": "kcal, nutrition-database-only lookup"}
    sn = {"row": "name with a measured row", "shipped rule": "name priced by the shipped rule"}
    rows = []
    for key in sorted(h1):
        if key not in h2:
            continue
        q, s = key.split("|")
        rows.append([qn.get(q, q), sn.get(s, s), num(h1[key]["h"], 3), num(h2[key]["h"], 3), h1[key]["n"], h2[key]["n"]])
    return T("ranges", "The half-widths of the stated 80 % ranges, version 1 and version 2", "development",
             ["quantity", "price comes from", "half-width, version 1", "half-width, version 2", "residuals, version 1", "residuals, version 2"], rows,
             "A range for a value v is [v exp(-h), v exp(h)], with h the 80 % split-conformal half-width of the log error at the true volume, fitted on development objects only. "
             "The range holds the spread of the density rule and of the kcal lookup; it holds no volume error.",
             ["results/par_kcal/frozen/halfwidths.json", "results/par_kcal/v2/halfwidths.json"])


def b_first_endpoints():
    ep = rd_json(HO1 + "/endpoints.json")
    dev = find_table(md_tables(K0A), "T1 All objects")[0]["median APE [95% CI]"]
    dev_med = float(dev.split()[0])
    p1, p2, p3 = ep["P1"]["cell"], ep["P2"]["cells"], ep["P3"]["cell"]
    exp = ep["planner_expectation"]
    e1 = "near the development figure of 10.6 with a wide interval"
    e3 = "between 65 and 90 %"
    assert e1 in exp and e3 in exp
    rows = [["mass at the true volume, shipped rule", ci(p1["median_ape"], p1["median_ape_lo"], p1["median_ape_hi"]), p1["n"], p1["n_fam"], e1,
             "development figure inside the interval: " + ("yes" if p1["median_ape_lo"] <= dev_med <= p1["median_ape_hi"] else "no")]]
    for sensor, nm in (("ip", "iPhone LiDAR model"), ("v3b", "second sensor model")):
        c = p2[sensor]
        rows.append([f"kcal with the blended volume, ground-truth masks, {nm}", ci(c["median_ape"], c["median_ape_lo"], c["median_ape_hi"]), c["n"], c["n_fam"],
                     "none declared", "no verdict"])
    rows.append(["share of the stated 80 % mass ranges that hold the sheet weight", pci(p3["share"], p3["ci_lo"], p3["ci_hi"]) + f" ({p3['n_covered']} of {p3['n']})",
                 p3["n"], p3["n_fam"], e3, "inside the band: " + ("yes" if 65 <= p3["share"] * 100 <= 90 else "no") + "; nominal 80 % inside the interval: "
                 + ("yes" if p3["ci_lo"] <= 0.8 <= p3["ci_hi"] else "no")])
    return T("first_endpoints", "First held-out scoring: the three declared endpoints (46 held-out objects, 31 of them in the primary line)", "sealed test",
             ["endpoint", "value [95 % CI]", "objects", "families", "declared expectation", "outcome"], rows,
             "Version 1 and the shipped rule were frozen first; the scoring ran once. For these foods no object has a measured row, so the function equals the shipped rule. "
             "The primary line leaves out objects whose sheet weight is flagged as suspect. " + INTERVAL_TEXT, [HO1 + "/endpoints.json", K0A])


def b_first_groups():
    cells = rd_csv(HO1 + "/h1_cells.csv")
    gname = {"G1": "weighed objects of the single-food test scenes", "G2": "development-scene objects with held-out meshes", "G1+G2": "both groups together"}
    lname = {"primary": "primary (no suspect weight)", "with_suspect": "all weighed objects"}
    rows = []
    for g in ("G1", "G2", "G1+G2"):
        for ln in ("primary", "with_suspect"):
            r = pick(cells, group=g, line=ln, kind="all", measure="mass")
            rows.append([gname[g], lname[ln], r["n"], r["n_fam"], ape_ci(r), mean_ci(r), p90_ci(r), sgn_ci(r)])
    return T("first_groups", "First held-out scoring: mass at the true volume and the true name, by group", "sealed test",
             ["group", "line", "objects", "families", "median APE [95 % CI]", "mean APE [95 % CI]", "90th percentile [95 % CI]", "median signed error [95 % CI]"], rows,
             "Shipped rule on foods that have no measured row. " + INTERVAL_TEXT, [HO1 + "/h1_cells.csv"])


def b_first_seen():
    h = rd_json(HO1 + "/h2_summary.json")
    ln = h["lines"]["primary"]
    rows = [["shipped rule", num(ln["median_ape"]["s"]), "-"],
            ["measured row, not shrunk", num(ln["median_ape"]["d"]), f"{ln['n_improve_d']} of {ln['n_objects']} better than the shipped rule, {ln['n_worse_d']} worse"],
            ["measured row, shrunk towards the shipped rule", num(ln["median_ape"]["dsh"]), f"{ln['n_improve_dsh']} of {ln['n_objects']} better than the shipped rule, {ln['n_worse_dsh']} worse"]]
    return T("first_seen", "First held-out scoring: a measured row for a seen food (descriptive, seven objects)", "sealed test",
             ["density used", "median APE", "objects improved against the shipped rule"], rows,
             f"Rows were built from the {sum(r['n'] for r in h['rows'])} weighed objects of bagel, baked potato and tomato that are not objects of the single-food scenes, and applied to {ln['n_objects']} objects "
             "of the same foods at the true volume. Descriptive only: three categories cannot carry a family interval, so there is no interval and no word.", [HO1 + "/h2_summary.json"])


def b_version2_dev():
    cells, pr = rd_csv(K7 + "/a_cells.csv"), rd_csv(K7 + "/a_paired.csv")
    thirteen = ["K", "Mk", "Mg", "C0", "C1a", "C1k", "C1g", "Bsc", "Gsc", "Sk", "Sg", "W", "Bsm"]
    s = pick(cells, table="T1", protocol="NEW", estimator="S", population="mass_ok", subset_type="all")
    words = [pick(pr, table="T1", protocol="NEW", estimator=k, against="S", population="mass_ok", subset_type="all")["word"] for k in thirteen]
    cnt = {w: words.count(w) for w in ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")}
    rows = [["food without a row (leave-one-family-out)", plain(K1_NAMES["S"]), s["n"], s["n_fam"], ape_ci(s), "-",
             "13 name-only methods against the shipped rule: " + ", ".join(f"{w} {n}" for w, n in cnt.items())]]
    for k in ("F", "D(S)", "Dsh(S)"):
        c = pick(cells, table="T2", protocol="SEEN", estimator=k, population="mass_ok", subset_type="all")
        p = pick(pr, table="T2", protocol="SEEN", estimator=k, against="S", population="mass_ok", subset_type="all")
        rows.append(["food with measured objects (leave-one-object-out)", plain(K1_NAMES[k]), c["n"], c["n_fam"], ape_ci(c),
                     ci(p["diff_median"], p["diff_median_lo"], p["diff_median_hi"]), p["word"]])
    c = pick(cells, table="T2", protocol="SEEN", estimator="S", population="mass_ok", subset_type="all")
    rows.insert(1, ["food with measured objects (leave-one-object-out)", plain(K1_NAMES["S"]), c["n"], c["n_fam"], ape_ci(c), "-", "-"])
    return T("version2_dev", "Version 2 on the larger development universe (243 objects, mass-ok line), cross-validated", "development",
             ["setting", "method", "objects", "families", "median APE [95 % CI]", "difference of medians against the shipped rule [95 % CI]", "word"], rows,
             "Version 2 was developed after the first held-out scoring had been seen; its table holds the objects it is scored on, except the one left out each time. "
             "The choices that made version 2 (the mass-ok population, the merge of families, rows for every food of the universe) are not measured by this figure. " + INTERVAL_TEXT,
             [K7 + "/a_cells.csv", K7 + "/a_paired.csv"])


def b_pipeline_lines():
    cells = rd_csv(K7 + "/b_cells.csv")
    spec = [("the pipeline as it runs (its own mass and kcal)", "pipeline|mass", "pipeline|kcal"),
            ("version 1, pipeline's name, the run's own volume", "f_V1L_chain_own_mass", "f_V1L_chain_own_kcal_e0"),
            ("version 2, pipeline's name, the run's own volume", "f_V2La_chain_own_mass", "f_V2La_chain_own_kcal_e0"),
            ("version 1, pipeline's name, blended volume", "f_V1L_chain_c1_mass", "f_V1L_chain_c1_kcal_e0"),
            ("version 2, pipeline's name, blended volume", "f_V2La_chain_c1_mass", "f_V2La_chain_c1_kcal_e0"),
            ("version 1, true name, blended volume", "f_V1L_true_c1_mass", "f_V1L_true_c1_kcal_e0"),
            ("version 2, true name, blended volume", "f_V2La_true_c1_mass", "f_V2La_true_c1_kcal_e0")]
    rows = []
    for arm in ("BASE", "SEG", "CAP", "NAM8", "FROZEN1"):
        for label, sm, sk in spec:
            try:
                m = pick(cells, group="W46", line="primary", arm=arm, series=sm)
                k = pick(cells, group="W46", line="primary", arm=arm, series=sk)
            except KeyError:
                continue
            rows.append([ARM[arm], label, m["n"], m["n_fam"], ape_ci(m), k["n"], ape_ci(k)])
    return T("pipeline_lines", "The pipeline as it runs and the density function with version 1 and version 2, 46 weighed development items (primary line)", "development",
             ["run", "line", "objects (mass)", "families", "mass: median APE [95 % CI]", "objects (kcal)", "kcal: median APE [95 % CI]"], rows,
             "Every object is priced with a table built without itself. The runs are the reference runs of the volume stage; reference runs 1 to 4 are the source's BASE, SEG, CAP and NAM8, in that order, and frozen configuration 1 is its FROZEN1. "
             "A run has blended-volume lines only when it reads the standard capture. kcal uses the shipped energy lookup. Four more reference runs whose name equals the true name are in the source and are not shown. "
             + INTERVAL_TEXT, [K7 + "/b_cells.csv"])


def b_names_dev():
    rows_in = rd_csv(K7 + "/b_names_n1.csv")
    rows = []
    for r in sorted(rows_in, key=lambda x: ["BASE", "SEG", "CAP", "NAM8", "FROZEN1"].index(x["arm"])):
        n = int(r["items"])
        rows.append([ARM[r["arm"]], n, f"{r['main_exact']} ({r['main_exact_text']})", f"{r['a_true']} ({pct(r['a_true'], n)} %)", f"{r['a_other']} ({pct(r['a_other'], n)} %)",
                     f"{r['a_none']} ({pct(r['a_none'], n)} %)"])
    tot = sum(int(r["items"]) for r in rows_in)
    sm = lambda k: sum(int(r[k]) for r in rows_in)
    rows.append([ARM["all"], tot, "-", f"{sm('a_true')} ({pct(sm('a_true'), tot)} %)", f"{sm('a_other')} ({pct(sm('a_other'), tot)} %)", f"{sm('a_none')} ({pct(sm('a_none'), tot)} %)"])
    return T("names_dev", "Where the pipeline's names go in the version 2 table, five runs, 51 development items", "development",
             ["run", "items", "name equals the true name (count and share [95 % CI], from the name study's own levels)", "name reaches the true food's row",
              "name reaches another food's row", "name reaches no row"], rows,
             "A name reaches a row only when its normalised spelling equals the row's name. The third column is quoted from the name study's file of name levels; the last three columns are counted from the item files. "
             "The runs are those of the table of the pipeline lines.", [K7 + "/b_names_n1.csv"])


def b_census():
    cs = rd_json(HO2 + "/census_names.json")["summary"]
    run = rd_json(HO2 + "/endpoints.json")["counts"]["status"]
    nm = {"R12": "category has a row in version 1 and in version 2", "R2": "category has a row in version 2 only", "R0": "category has a row in neither version",
          "R1": "category has a row in version 1 only"}
    rows = []
    for k in ("R12", "R2", "R0", "R1"):
        b = cs["by_status"][k]
        rows.append([nm[k], b["objects"], b["categories"], b["families"], run[k]])
    rows.append(["all", cs["objects"], cs["categories"], cs["families"], sum(run.values())])
    return T("census", "Census by name of the 102 held-out objects, declared before the objects were read", "sealed test",
             ["row status of the object's name", "objects (census)", "categories (census)", "families (census)", "objects (run)"], rows,
             "The census was made from ids, categories and families and the two frozen tables alone; no weight, volume, kcal, density or flag was read for it. One family has objects in two statuses, so the families of the statuses add to more than the families of the list.",
             [HO2 + "/census_names.json", HO2 + "/endpoints.json"])


def b_census_categories():
    r = rd_csv(HO2 + "/census_names.csv")
    rows = []
    for d in sorted(r, key=lambda x: (x["status"], x["category"].lower())):
        rows.append([d["category"], d["family"].replace("+", " + "), d["n_objects"], "yes" if d["row_v1"] == "1" else "no",
                     (f"yes ({d['row_n_v2']} object{'' if d['row_n_v2'] == '1' else 's'})" if d["row_v2"] == "1" else "no"), {"R2": "row in version 2 only", "R0": "no row", "R12": "row in both", "R1": "row in version 1 only"}[d["status"]]])
    return T("census_categories", "The 30 categories of the held-out objects and whether the frozen tables hold a row for them", "sealed test",
             ["category", "family (merged categories)", "objects", "row in version 1", "row in version 2", "status"], rows,
             "Counted from names alone before the run.", [HO2 + "/census_names.csv"])


def _mass_row(part, stratum, fn, r):
    return [part, STRATUM[stratum], METHOD[fn], r["n"], r["n_fam"], ape_ci(r), mean_ci(r), p90_ci(r), sgn_ci(r)]


def b_second_mass():
    a, b = rd_csv(HO2 + "/cells.csv"), rd_csv(LOO + "/cells.csv")
    rows = []
    for st, fn in (("all", "S"), ("all", "F1"), ("all", "F2"), ("R2", "S"), ("R2", "F2"), ("R0", "S")):
        rows.append(_mass_row("first part: scorer of note A5 (97 mass-ok objects)", st, fn, pick(a, line="mass_primary", stratum=st, function=fn, measure="mass", kind="all")))
    for st, fn in (("all", "S"), ("all", "F2"), ("all", "L"), ("R2", "S"), ("R2", "F2"), ("R2", "L"), ("R0", "S"), ("R0", "L")):
        rows.append(_mass_row("second part: leave-one-object-out of note A5.2 (96 mass-ok objects with a row)", st, fn, pick(b, line="mass_primary", stratum=st, function=fn, measure="mass", kind="all")))
    return T("second_mass", "Second held-out scoring: mass at the true volume and the true name, mass-ok objects", "sealed test",
             ["part", "group", "method", "objects", "families", "median APE [95 % CI]", "mean APE [95 % CI]", "90th percentile [95 % CI]", "median signed error [95 % CI]"], rows,
             "Version 1 equals the shipped rule on every object because no held-out object's food has a version 1 row. The leave-one-object-out row is built by the frozen recipe of version 2 from all other pool objects and is cross-fitted inside these objects; "
             "in the group without a version 2 row its rows come from held-out objects only. " + INTERVAL_TEXT, [HO2 + "/cells.csv", LOO + "/cells.csv"])


def b_second_paired():
    a, b = rd_csv(HO2 + "/paired.csv"), rd_csv(LOO + "/paired.csv")
    nm = {"F2": "version 2", "F1": "version 1", "S": "shipped rule", "L": "leave-one-object-out row"}
    rows = []
    for src, part in ((a, "first part"), (b, "second part")):
        for r in src:
            if r["line"] != "mass_primary" or r["measure"] != "mass" or r["stratum"] == "seen":
                continue
            rows.append([part, f"{nm[r['A']]} minus {nm[r['B']]}", STRATUM.get(r["stratum"], r["stratum"]), r["n"], r["n_fam"], num(r["median_ape_A"]), num(r["median_ape_B"]),
                         ci(r["diff_of_medians"], r["diff_of_medians_lo"], r["diff_of_medians_hi"], 2), ci(r["median_of_diffs"], r["median_of_diffs_lo"], r["median_of_diffs_hi"], 2), r["word"]])
    return T("second_paired", "Second held-out scoring: paired differences of the median absolute error of the mass (negative favours the first method)", "sealed test",
             ["part", "comparison", "group", "objects", "families", "median APE, first", "median APE, second", "difference of medians [95 % CI]", "median of per-object differences [95 % CI]", "word"], rows,
             "Same objects for both methods, same family draws. The word is BETTER only when the interval of the difference of medians lies entirely below zero and the median of the per-object differences is negative; "
             "WORSE is the mirror image; DISAGREE when the two point estimates have opposite signs; otherwise NO RESOLVABLE DIFFERENCE. " + INTERVAL_TEXT, [HO2 + "/paired.csv", LOO + "/paired.csv"])


def b_second_kind():
    b = rd_csv(LOO + "/cells.csv")
    rows = []
    for kd in ("pieces", "pile", "single", "solid"):
        for fn in ("S", "F2", "L"):
            r = pick(b, line="mass_primary", stratum="all", function=fn, measure="mass", kind=kd)
            rows.append([KIND[kd], METHOD[fn], r["n"], r["n_fam"], ape_ci(r), "yes" if r["assessed"] == "yes" else "no (fewer than 5 families)"])
    return T("second_kind", "Second held-out scoring: mass at the true volume by shipped kind, mass-ok objects with a leave-one-object-out row", "sealed test",
             ["shipped kind", "method", "objects", "families", "median APE [95 % CI]", "interval meaningful"], rows,
             "Cells with fewer than 5 families are printed with their numbers and are not assessed. " + INTERVAL_TEXT, [LOO + "/cells.csv"])


def b_second_coverage():
    a, b = rd_csv(HO2 + "/coverage.csv"), rd_csv(LOO + "/coverage.csv")
    src_nm = {"shipped rule": "shipped rule's half-width", "row": "row's half-width", "row+shipped rule": "row's or shipped rule's half-width, by object"}
    rows = []

    def add(part, rr):
        h = rr["h"]
        rows.append([part, STRATUM[rr["stratum"]], METHOD[rr["function"]], src_nm[rr["source"]], num(h, 3) if h else "-", rr["n"], rr["n_fam"], f"{rr['n_covered']} of {rr['n']}",
                     pci(rr["share"], rr["ci_lo"], rr["ci_hi"]), "yes" if rr["nominal_in_ci"] == "1" else "no"])
    for st in ("all", "R2", "R0"):
        for fn in ("F1", "F2"):
            add("first part", pick(a, line="mass_primary", stratum=st, function=fn))
    for st in ("all", "R2", "R0"):
        for fn in ("L", "F2"):
            add("second part", pick(b, line="mass_primary", stratum=st, function=fn))
    return T("second_coverage", "Second held-out scoring: share of the mass-ok objects whose sheet weight lies inside the stated 80 % mass range", "sealed test",
             ["part", "group", "method", "range taken from", "half-width h", "objects", "families", "inside", "share inside [95 % CI]", "nominal 80 % inside the interval"], rows,
             "The ranges were fitted on development objects and not re-fitted on these objects. A range for a value v is [v exp(-h), v exp(h)]. " + INTERVAL_TEXT, [HO2 + "/coverage.csv", LOO + "/coverage.csv"])


def b_second_kcal():
    b = rd_csv(LOO + "/cells.csv")
    rows = []
    for st, fn in (("all", "S"), ("all", "F2"), ("all", "L"), ("R2", "S"), ("R2", "F2"), ("R2", "L"), ("R0", "S"), ("R0", "L")):
        r = pick(b, line="kcal_primary", stratum=st, function=fn, measure="kcal_e0", kind="all")
        rows.append([{"all": "all objects without a suspect weight"}.get(st, STRATUM[st]), METHOD[fn], r["n"], r["n_fam"], ape_ci(r), sgn_ci(r)])
    return T("second_kcal", "Second held-out scoring: kcal at the true volume and the true name (shipped energy lookup), objects without a suspect weight", "sealed test",
             ["group", "method", "objects", "families", "median APE [95 % CI]", "median signed error [95 % CI]"], rows,
             "Objects with a leave-one-object-out row only. The sheet kcal is the dataset's own nutrition-table value times the weight, so these figures measure agreement with that table. " + INTERVAL_TEXT, [LOO + "/cells.csv"])


def b_expectations():
    e1, e2 = rd_json(HO2 + "/endpoints.json"), rd_json(LOO + "/endpoints.json")
    x1, x2, q1 = e1["expectations"], e2["expectations"], e1["endpoints"]
    q2 = e2["endpoints"]["Q2x"]

    def io(h):
        return "inside" if h is True else ("outside" if h is False else "no value")

    def band(key):
        m = re.search(r"between_(\d+)_and_(\d+)", key)
        return f"{m.group(1)} to {m.group(2)}"
    k = x1["counts_most_have_a_row"]
    rows = [["A5 item 6", "objects in a category with a row (version 1 or 2)", "most of the 102 objects", k["n_R12_or_R2"], f"{k['n_objects']} objects", io(k["holds"])]]
    f2, s, pq = q1["Q1"]["F2"], q1["Q1"]["S"], q1["Q1"]["paired_F2_minus_S"]
    rows.append(["A5 item 6", "version 2, median APE of the mass, foods with a version 2 row", band("Q1_F2_between_5_and_9"), num(f2["median_ape"]), f"n {f2['n']}, {f2['n_fam']} fam", io(x1["Q1_F2_between_5_and_9"]["holds"])])
    rows.append(["A5 item 6", "shipped rule on the same objects", band("Q1_S_between_9_and_14"), num(s["median_ape"]), f"n {s['n']}, {s['n_fam']} fam", io(x1["Q1_S_between_9_and_14"]["holds"])])
    pb = x1["Q1_paired_BETTER_if_12_families"]
    rows.append(["A5 item 6", "version 2 minus shipped rule, word", "BETTER if at least 12 families", pb["word"], f"{pb['n_fam']} fam", "does not apply" if not pb["applies"] else io(pb["holds"])])
    rows.append(["A5.2 (ii)", "version 2 minus shipped rule, word", f"no resolvable word with {pb['n_fam']} families", pb["word"], f"{pb['n_fam']} fam",
                 "inside" if pb["word"] == "NO RESOLVABLE DIFFERENCE" else "outside"])
    rows.append(["A5 item 6", "version 1, median APE of the mass, foods with a row in both versions", "5 to 9", "no value", "0 objects", io(x1["Q2_F1_between_5_and_9"]["holds"])])
    rows.append(["A5 item 6", "version 1 minus shipped rule, word", "BETTER", "no word", "0 objects", io(x1["Q2_paired_BETTER"]["holds"])])
    q3 = q1["Q3"]["F2"]
    rows.append(["A5 item 6", "version 2, share inside the 80 % mass range", "68 to 82 %", pci(q3["share"], q3["ci_lo"], q3["ci_hi"]).split(" [")[0], f"n {q3['n']}, {q3['n_fam']} fam", io(x1["Q3_F2_between_68_and_82_percent"]["holds"])])
    nf = q1["NEW_FOOD"]["S"]
    rows.append(["A5 item 6", "shipped rule on the foods without a row", "8 to 14 if at least 10 objects", num(nf["median_ape"]), f"n {nf['n']}, {nf['n_fam']} fam", io(x1["NEW_FOOD_S_between_8_and_14_if_10_objects"]["holds"])])
    L, S = q2["L"], q2["S"]
    rows.append(["A5.2 point 4", "shipped rule on the objects of the leave-one-out endpoint", band("Q2x_S_between_10_and_18"), num(S["median_ape"]), f"n {S['n']}, {S['n_fam']} fam", io(x2["Q2x_S_between_10_and_18"]["holds"])])
    rows.append(["A5.2 point 4", "leave-one-object-out row, median APE of the mass", band("Q2x_L_between_5_and_10"), num(L["median_ape"]), f"n {L['n']}, {L['n_fam']} fam", io(x2["Q2x_L_between_5_and_10"]["holds"])])
    pb2 = x2["Q2x_paired_BETTER_if_12_families"]
    rows.append(["A5.2 point 4", "leave-one-object-out row minus shipped rule, word", "BETTER if at least 12 families", pb2["word"], f"{pb2['n_fam']} fam", io(pb2["holds"])])
    cv = e2["endpoints"]["Q2x"]
    rows.append(["A5.2 point 4", "leave-one-object-out row, share inside the 80 % mass range", band("Q2x_coverage_L_between_65_and_82_percent") + " %", num(x2["Q2x_coverage_L_between_65_and_82_percent"]["value_percent"]) + " %",
                 f"n {S['n']}, {S['n_fam']} fam", io(x2["Q2x_coverage_L_between_65_and_82_percent"]["holds"])])
    return T("expectations", "Expectations written before the objects were read, against the results of the second held-out scoring", "sealed test",
             ["note", "what", "band declared before the reading", "value", "cell", "inside or outside"], rows,
             "Inside and outside are the files' own flags (holds true or false); a row marked 'does not apply' has a condition that was not met, and 'no value' has no object. The row of note A5.2 (ii) compares the word printed in the file with the note, "
             "because the file holds no flag for it. Values are printed as the source tables print them.", [HO2 + "/endpoints.json", LOO + "/endpoints.json"])


def b_vocab_rule():
    sm = rd_json(VOC + "/check_v0/summary.json")
    pa = rd_csv(VOC + "/check_v0/per_alias.csv")
    nk = sum(1 for r in pa if r["block"] == "non-kind-of")
    kk = sum(1 for r in pa if r["block"] == "kind-of")
    v = sm["verdict"]
    rows = [["synonyms, spelling variants, regional and menu names, abbreviations", nk, v["nonko"]["right"], v["nonko"]["wrong"], "removed (wrong rows exceed right rows)" if v["nonko"]["verdict"] == "fails" else "kept"],
            ["narrower names pointing to a generic row ('kind-of')", kk, v["ko"]["right"], v["ko"]["wrong"], "removed (wrong rows exceed right rows)" if v["ko"]["verdict"] == "fails" else "kept"],
            ["map after the rule", sm["v1"]["aliases"], "-", "-", f"{sm['v1']['removed_aliases']} aliases removed"]]
    return T("vocab_rule", "The vocabulary map: the rule declared before the check, and its verdict", "development",
             ["block of the map", "aliases", "rows sent to the true food's row (right)", "rows sent to another food's row (wrong)", "verdict"], rows,
             "Counted over rows with a pipeline name that the lookup by spelling does not resolve, the five runs and both plate sets together, among foods whose true category has a row. "
             "A block stays unless it sends more rows to another food's row than to the true food's row. Nothing was fitted and nothing was added to the map.",
             [VOC + "/check_v0/summary.json", VOC + "/check_v0/per_alias.csv"])


def vocab_counts():
    sm = rd_json(VOC + "/check_v0/summary.json")["scopes"]
    return [(lbl, sm[sc]["all"]["rows"]) for sc, lbl in (("dev", "development plates"), ("val", "validation plates"), ("both", "both sets"))]


def b_vocab_landing():
    rows = []
    for lbl, d in vocab_counts():
        n = d["rows"]
        rows.append([lbl, n, f"{d['a_true']} ({pct(d['a_true'], n)} %)", f"{d['a_other']} ({pct(d['a_other'], n)} %)", f"{d['not_a']} ({pct(d['not_a'], n)} %)", d["no_true_row"]])
    return T("vocab_landing", "Where the pipeline's names land in the version 2 table (spelling lookup alone), five runs together", "development",
             ["plates", "rows with a pipeline name", "name reaches the true food's row", "name reaches another food's row", "name reaches no row", "rows whose true food has no row"], rows,
             "A row is one item named by one run; the runs are those of the table of the pipeline lines, counted together. Development plates are the older development plates, validation plates the validation plates. "
             "The files are described as plates but have no dish-type column, so no plate and bowl split could be made or checked.", [VOC + "/check_v0/summary.json"])


def b_lines_proofs():
    g = rd_json(LINES + "/gates_real.json")
    what = [("The pack of leave-one-object-out tables built a second time on another interpreter has the same bytes and the same hash", "proof1"),
            ("The leave-one-out line prices the 102 held-out objects exactly as the scorer's leave-one-out masses (102 of 102 within tolerance); identical on two interpreters", "proof2"),
            ("With an empty object id the full table prices the objects (the object id selects the table)", "proof3"),
            ("The version 1 and version 2 lines reproduce the scorer's masses of the 102 objects (102 of 102 each)", "proof4"),
            ("The four call forms run and give identical bytes on two interpreters", "proof5"),
            ("The tests pass on both interpreters and both freeze files verify", "proof6")]
    rows = []
    for i, (txt, key) in enumerate(what, 1):
        ok = g.get(key, {}).get("pass")
        rows.append([i, txt, "pass" if ok is True else ("fail" if ok is False else "not recorded")])
    rows.append(["all", "every proof", "pass" if g.get("all_pass") is True else "not all pass"])
    return T("lines_proofs", "The two descriptive lines delivered for the second sealed set: what was proved about the command", "no accuracy result (engineering proofs)",
             ["proof", "what it shows", "result"], rows,
             "The proofs concern the delivered command and its pack of tables, not the accuracy of the lines on the sealed set.", [LINES + "/gates_real.json"])


# ----------------------------------------------------------------- figures
FIGURES = ["mass_error_second", "mass_error_kind", "coverage_second", "names_landing"]
COLOR = {"S": "#0072B2", "F1": "#CC79A7", "F2": "#E69F00", "L": "#009E73"}
FNAME = {"S": "Shipped rule", "F1": "Version 1 as frozen", "F2": "Version 2 as frozen", "L": "Leave-one-object-out row"}


def fig_data_mass_error(kinds=False):
    b = rd_csv(LOO + "/cells.csv")
    groups = ("pieces", "pile", "single", "solid") if kinds else ("all", "R2", "R0")
    out = []
    for g in groups:
        vals = {}
        for fn in ("S", "F2", "L"):
            try:
                r = pick(b, line="mass_primary", stratum="all" if kinds else g, function=fn, measure="mass", kind=g if kinds else "all")
            except KeyError:      # version 2 equals the shipped rule where no row exists and is not listed there
                continue
            vals[fn] = (float(r["median_ape"]), float(r["median_ape_lo"]), float(r["median_ape_hi"]), r["assessed"] == "yes")
        n0 = pick(b, line="mass_primary", stratum="all" if kinds else g, function="S", measure="mass", kind=g if kinds else "all")
        lab = (KIND[g] if kinds else {"all": "All objects", "R2": "Foods with a\nversion 2 row", "R0": "Foods without\na row"}[g]) + f"\n{n0['n']} objects, {n0['n_fam']} families"
        if kinds and n0["assessed"] != "yes":
            lab += "\n(not assessed)"
        out.append((lab, vals))
    return out


def fig_data_coverage():
    a, b = rd_csv(HO2 + "/coverage.csv"), rd_csv(LOO + "/coverage.csv")
    out = []
    for st, lab in (("all", "All objects"), ("R2", "Foods with a\nversion 2 row"), ("R0", "Foods without\na row")):
        vals = {}
        for fn in ("F1", "F2"):
            r = pick(a, line="mass_primary", stratum=st, function=fn)
            vals[fn] = (float(r["share"]) * 100, float(r["ci_lo"]) * 100, float(r["ci_hi"]) * 100, int(r["n"]))
        r = pick(b, line="mass_primary", stratum=st, function="L")
        vals["L"] = (float(r["share"]) * 100, float(r["ci_lo"]) * 100, float(r["ci_hi"]) * 100, int(r["n"]))
        out.append((lab, vals))
    return out


def fig_data_names():
    sm = rd_json(VOC + "/check_v0/summary.json")["scopes"]
    out = []
    for sc, lbl in (("dev", "Development plates"), ("val", "Validation plates")):
        rows = []
        for arm in ("BASE", "SEG", "CAP", "NAM8", "FROZEN1", "all"):
            d = sm[sc][arm]["rows"]
            rows.append((ARM[arm].capitalize(), int(d["rows"]), 100.0 * d["a_true"] / d["rows"], 100.0 * d["a_other"] / d["rows"], 100.0 * d["not_a"] / d["rows"]))
        out.append((lbl, rows))
    return out


def draw_all(outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "pdf.fonttype": 42, "savefig.facecolor": "white"})
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.savefig(outdir / f"{PFX}{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None, "Creator": "writeup_par_kcal.py"})
        fig.savefig(outdir / f"{PFX}{name}.png", dpi=300, bbox_inches="tight", metadata={"Software": None})
        plt.close(fig)

    def dots(ax, data, methods, width=0.24):
        for j, m in enumerate(methods):
            off = (j - (len(methods) - 1) / 2) * width
            for i, (_, vals) in enumerate(data):
                v = vals.get(m)
                if v is None:
                    continue
                ok = v[3] if isinstance(v[3], bool) else True
                ax.errorbar(i + off, v[0], yerr=[[v[0] - v[1]], [v[2] - v[0]]], fmt="o", color=COLOR[m], mfc=COLOR[m] if ok else "white", capsize=2.5, ms=5, lw=1.2)
            ax.plot([], [], "o", color=COLOR[m], label=FNAME[m])
        ax.set_xticks(range(len(data)))
        ax.set_xticklabels([d[0] for d in data])

    for kinds, name in ((False, "mass_error_second"), (True, "mass_error_kind")):
        data = fig_data_mass_error(kinds)
        fig, ax = plt.subplots(figsize=(7.2, 3.8))
        dots(ax, data, ("S", "F2", "L"))
        ax.set_ylabel("Median absolute error of the mass\n(percent of the sheet weight)")
        ax.set_ylim(bottom=0)
        ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
        if kinds:
            ax.set_xlabel("Open markers: fewer than 5 food families in the cell, the interval is not meaningful.", fontsize=8)
        save(fig, name)

    data = fig_data_coverage()
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    dots(ax, data, ("F1", "F2", "L"))
    ax.axhline(80, color="#444444", lw=1.0, ls="--")
    ax.annotate("nominal 80 %", xy=(1.0, 80), xycoords=("axes fraction", "data"), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8, color="#444444")
    ax.set_ylabel("Objects whose sheet weight lies inside\nthe stated 80 % range (percent)")
    ax.set_ylim(0, 105)
    ax.legend(frameon=False, loc="lower left")
    save(fig, "coverage_second")

    names = fig_data_names()
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.6), sharex=True, gridspec_kw={"wspace": 0.85})
    cols = ("#56B4E9", "#D55E00", "#BBBBBB")
    labs = ("true food's row", "another food's row", "no row")
    for ax, (lbl, rows) in zip(axes, names):
        ys = list(range(len(rows)))[::-1]
        left = [0.0] * len(rows)
        for k in range(3):
            vals = [r[2 + k] for r in rows]
            ax.barh(ys, vals, left=left, color=cols[k], height=0.65, label=labs[k])
            left = [a + b for a, b in zip(left, vals)]
        ax.set_yticks(ys)
        ax.set_yticklabels([f"{r[0]} ({r[1]})" for r in rows])
        ax.set_title(lbl, fontsize=9)
        ax.set_xlabel("Share of the pipeline's names (percent)")
        ax.set_xlim(0, 100)
    axes[0].legend(frameon=False, loc="upper center", bbox_to_anchor=(1.1, -0.2), ncol=3)
    save(fig, "names_landing")


# --------------------------------------------------------------------- core
BUILDERS = [b_shipped_rule, b_shipped_by_kind, b_new_food, b_seen_food, b_ranges, b_first_endpoints, b_first_groups, b_first_seen, b_version2_dev, b_pipeline_lines,
            b_names_dev, b_census, b_census_categories, b_second_mass, b_second_paired, b_second_kind, b_second_coverage, b_second_kcal, b_expectations,
            b_vocab_rule, b_vocab_landing, b_lines_proofs]


def build_all():
    _used.clear()
    tables = [b() for b in BUILDERS]
    fig_data_mass_error(False), fig_data_mass_error(True), fig_data_coverage(), fig_data_names()      # registers the chart sources
    blocks = {t.name: render_block(t) for t in tables}
    paths = sorted(set(list(_used) + PROSE_SOURCES))
    for p in paths:
        assert P(p).is_file(), f"source file missing: {p}"
    blocks["sources"] = "\n".join([BEGIN_FMT.format("sources"), ""] + [f"- `{p}` (commit {commit_of(p)})" for p in paths] + ["", END_FMT.format("sources")])
    return tables, blocks


def extract_blocks(text):
    out = {}
    for m in BLOCK_RE.finditer(text):
        if m.group(1) in out:
            raise SystemExit(f"duplicate block {m.group(1)}")
        out[m.group(1)] = m.group(0)
    return out


def write_all(md_path):
    tables, blocks = build_all()
    text = Path(md_path).read_text(encoding="utf-8")
    have = extract_blocks(text)
    miss = [n for n in blocks if n not in have]
    extra = [n for n in have if n not in blocks]
    if miss or extra:
        print("blocks missing in the md:", miss, "| blocks without a generator:", extra, file=sys.stderr)
        return 1
    text = BLOCK_RE.sub(lambda m: blocks[m.group(1)], text)
    Path(md_path).write_text(text, encoding="utf-8")
    tdir = P(TABLE_DIR)
    tdir.mkdir(parents=True, exist_ok=True)
    for t in tables:
        (tdir / f"{PFX}{t.name}.csv").write_text(to_csv(t), encoding="utf-8")
        (tdir / f"{PFX}{t.name}.tex").write_text(to_tex(t), encoding="utf-8")
    print(f"wrote {len(blocks)} blocks into {md_path} and {2 * len(tables)} table files into {TABLE_DIR}")
    return 0


def first_diff(a, b):
    la, lb = a.splitlines(), b.splitlines()
    for i in range(max(len(la), len(lb))):
        x, y = (la[i] if i < len(la) else "<end>"), (lb[i] if i < len(lb) else "<end>")
        if x != y:
            return f"line {i + 1} of the block: file has {x[:160]!r}, the script writes {y[:160]!r}"
    return "no line differs"


def check(md_path=None, mask_commits=False):
    md_path = Path(md_path) if md_path else P(MD_REL)
    tables, blocks = build_all()
    probs = []
    have = extract_blocks(md_path.read_text(encoding="utf-8"))
    norm = (lambda s: re.sub(r"\(commit [^)]*\)", "(commit X)", s)) if mask_commits else (lambda s: s)
    for n, want in blocks.items():
        if n not in have:
            probs.append(f"block {n}: missing in {md_path.name}")
        elif norm(have[n]) != norm(want):
            probs.append(f"block {n}: differs ({first_diff(norm(have[n]), norm(want))})")
    probs += [f"block {n}: in the md but no generator" for n in have if n not in blocks]
    for t in tables:
        for ext, content in (("csv", to_csv(t)), ("tex", to_tex(t))):
            f = P(TABLE_DIR) / f"{PFX}{t.name}.{ext}"
            if not f.is_file():
                probs.append(f"table file missing: {f.relative_to(ROOT)}")
            elif f.read_text(encoding="utf-8") != content:
                probs.append(f"table file differs: {f.relative_to(ROOT)}")
    for nm in FIGURES:
        for ext in ("pdf", "png"):
            if not (P(FIG_DIR) / f"{PFX}{nm}.{ext}").is_file():
                probs.append(f"chart file missing: {FIG_DIR}/{PFX}{nm}.{ext}")
    return probs


# ------------------------------------------------------------ number check
NUM_RE = re.compile(r"(?<![A-Za-z_\d.])-?\d+(?:\.\d+)?")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def prose_of(text):
    t = BLOCK_RE.sub("", text)
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    t = re.sub(r"`[^`\n]*`", "", t)
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"\]\([^)]*\)", "]", t)
    t = re.sub(r"(?m)^\s{0,3}#+\s*\d+(\.\d+)*\.?\s", "## ", t)
    t = re.sub(r"(?m)^\s*\d+[.)]\s", "", t)
    return t


def source_paths_of(text):
    m = re.search(r"<!-- BEGIN GENERATED par:sources -->(.*?)<!-- END GENERATED par:sources -->", text, re.S)
    return re.findall(r"`([^`]+)`", m.group(1)) if m else []


def check_numbers(md_path=None):
    md_path = Path(md_path) if md_path else P(MD_REL)
    text = md_path.read_text(encoding="utf-8")
    paths = source_paths_of(text)
    if not paths:
        return ["no sources block in the md"]
    corpus = "\n".join(P(p).read_text(encoding="utf-8", errors="replace") for p in paths if P(p).is_file())
    missing = [p for p in paths if not P(p).is_file()]
    probs = [f"source file missing: {p}" for p in missing]
    prose = prose_of(text)
    for d in sorted(set(DATE_RE.findall(prose))):
        if d not in corpus:
            probs.append(f"date not found in the sources: {d}")
    # every interval string of the generated tables must be found in a source file as that source prints it
    cells = set()
    for m in BLOCK_RE.finditer(text):
        if m.group(1) != "sources":
            cells.update(re.findall(r"-?\d+\.\d+(?: %)? \[-?\d+\.\d+, -?\d+\.\d+\]", m.group(0)))
    for c in sorted(cells):
        if c not in corpus:
            probs.append(f"table cell not found in the sources at the printed precision: {c}")
    prose = DATE_RE.sub("", prose)
    seen = set()
    for m in NUM_RE.finditer(prose):
        tok = m.group(0)
        if tok in seen:
            continue
        seen.add(tok)
        if not re.search(r"(?<![\d.])" + re.escape(tok) + r"(?!\d|\.\d)", corpus):
            ctx = prose[max(0, m.start() - 40):m.end() + 20].replace("\n", " ")
            probs.append(f"number not found in the sources: {tok}   (...{ctx}...)")
    return probs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--check-numbers", action="store_true")
    ap.add_argument("--figures", action="store_true")
    ap.add_argument("--mask-commits", action="store_true")
    ap.add_argument("--md", default=None)
    a = ap.parse_args(argv)
    md = Path(a.md) if a.md else P(MD_REL)
    rc = 0
    if not (a.write or a.check or a.check_numbers or a.figures):
        ap.print_help()
        return 2
    if a.write:
        rc |= write_all(md)
    if a.figures:
        draw_all(P(FIG_DIR))
        print(f"wrote charts into {FIG_DIR}")
    if a.check:
        probs = check(md, a.mask_commits)
        print("check:", "OK, every block, table file and chart file is as --write makes it" if not probs else f"{len(probs)} problem(s)")
        for p in probs:
            print("  -", p)
        rc |= 1 if probs else 0
    if a.check_numbers:
        probs = check_numbers(md)
        print("check-numbers:", "OK, every number of the prose is in a listed source file" if not probs else f"{len(probs)} problem(s)")
        for p in probs:
            print("  -", p)
        rc |= 1 if probs else 0
    return rc


if __name__ == "__main__":
    sys.exit(main())
