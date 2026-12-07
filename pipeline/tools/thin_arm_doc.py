"""thin_arm_doc: the generated blocks of docs/FULL_PLATES_THIN.md from section 3 onward (stage 4B), rendered from the committed result files of results/fullplates/thin/.

    PYTHONPATH=pipeline:. python3 -m tools.thin_arm_doc tables | doc | check [--thin DIR] [--doc FILE]

tables  writes results/fullplates/thin/TABLES_THIN.md: every generated block (`<!-- block: NAME -->` ... `<!-- end: NAME -->`), rendered from score4.json, decision4.json, identity4.json and the csv
        tables of the scoring stage (and, once the HOLD stage has run, from hold4.json and hold4_*.csv: the blocks of the HOLD stage are added after the earlier ones, which do not change).
doc     pastes those blocks into the regions of the document that carry the same names; the hand-written text between the regions, the planner's part, section 1 and section 2 are not touched.
check   verifies the document: the planner's four files, section 1 (the generator of stage 4A), section 2 (pinned by its length and sha256), the blocks of the document equal the blocks of
        TABLES_THIN.md and these equal the blocks regenerated from the files, the layout, the result sentences of the decision record, and that the hand-written text of sections 3 onward holds no number.

Nothing is typed by hand in a block: every number, verdict and name is a value of a file.  The text between the blocks (written by the worker) holds no number outside headings, code spans and the
blocks; `prose_numbers` finds one if it does.  This module computes nothing new: it formats the values of the record and counts rows of the committed tables.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from eval import fullplates_blend as FB
from eval import fullplates_chain as FC
from tools import thinprior_doc as TD

REPO = Path(__file__).resolve().parents[2]
THIN = REPO / "results/fullplates/thin"
DOC = REPO / "docs/FULL_PLATES_THIN.md"
TABLES_NAME = "TABLES_THIN.md"
RESULT_BLOCK = "thin_outcome"                                                  # the block that the HOLD stage requires in the committed document
DECISION_FILES = ("decision4.json", "score4.json", "identity4.json", "rows_thin.csv.gz", "cells4.csv", TABLES_NAME)
SECTION2_BYTES = 16546                                                         # section 2 as committed (44e7c8ed): from the empty line before "## 2. " to the end of that commit's document
SECTION2_SHA256 = "6cdb5e8edaff288f4966e3a3276f098dffe1c916c972d00cb4104cdfcc8e7c1b"
HEADS_RESULTS = ("## 3. Results", "## 4. The decision record")
HEADS_HOLD = ("## 5. HOLD families", "## 6. Reproduce", "## 7. Not verified and limits")
FORBIDDEN_WORDS = ("significant", "significantly", "proves", "proven", "proved", "demonstrates", "demonstrated", "established")       # whole words, any case, anywhere in sections 3 onward
EXPLAINING_WORDS = ("because", "due to", "owing to", "explained by", "caused by", "in spite of")   # the decision record explains nothing away: sections 3 and 4
LIMIT_SENTENCE = ("Limit of every report of T and T2: the benefit rests on one food family of one simulator (the chips of a few scanned meshes); the thickness is the general knowledge of two language "
                  "models, not a measurement; no real scan of a thin food exists in the project; the second sealed set shares its meshes and families with the first (declaration, `0.9`).")

ARMS4 = ("T_C1", "T_C2", "T2_C1", "T2_C2")
CELLS4 = ("G/ip", "G/v3b", "K/ip", "K/v3b")
K_CELLS = ("K/ip", "K/v3b")
BASE_SHOWN = ("R0", "C2", "C1")
SHOWN = BASE_SHOWN + ARMS4
READOUTS = ("T_cap", "T_one", "T_flat", "T_any", "T_nosize", "T2_nosize", "T_true", "T2_true")
BINDS_CELLS = ("G/ip", "G/v3b", "G/val", "K/ip", "K/v3b", "K/val")
CLASS_VARIANTS = ("S", "S2", "cap", "one", "flat", "any")
CELL_TEXT = {"G/ip": "G, FIT items, iphone_v2", "G/v3b": "G, FIT items, lidar_v3b nominal", "G/val": "G, validation plates, iphone_v2", "G/T0_ip": "G, FIT items, capture T0, iphone_v2 (read-out)",
             "G/T0_v3b": "G, FIT items, capture T0, lidar_v3b (read-out)", "G/D_T0": "G, older plates, T0 (read-out)", "G/D_T2": "G, older plates, T2 (read-out)",
             "K/ip": "K, FIT items, iphone_v2 (root main)", "K/v3b": "K, FIT items, lidar_v3b nominal (root v3b_nom)", "K/val": "K, validation plates (root val)"}


# ------------------------------------------------------------------ formatting
def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def num(x, nd: int = 1) -> str:
    v = _f(x)
    return "-" if v is None else f"{v:.{nd}f}"


def snum(x, nd: int = 1) -> str:
    v = _f(x)
    return "-" if v is None else f"{v:+.{nd}f}"


def ints(x) -> str:
    v = _f(x)
    return "-" if v is None else str(int(round(v)))


def pct(x, nd: int = 1) -> str:
    v = _f(x)
    return "-" if v is None else f"{100.0 * v:.{nd}f} %"


def arrow(a, b, nd: int = 1) -> str:
    return f"{num(a, nd)} -> {num(b, nd)}"


def ci(est, lo, hi, nd: int = 1, signed: bool = False) -> str:
    fmt = snum if signed else num
    if _f(est) is None:
        return "-"
    if _f(lo) is None or _f(hi) is None:
        return fmt(est, nd)
    return f"{fmt(est, nd)} [{fmt(lo, nd)}, {fmt(hi, nd)}]"


def yn(b) -> str:
    return {True: "yes", False: "no"}.get(b if isinstance(b, bool) else (None if _f(b) is None else bool(b)), "-")


def pf(b) -> str:
    return "pass" if b else "fail"


def held(b) -> str:
    return "HELD" if b else "FAILED"


def fails(lst) -> str:
    return ", ".join(str(x) for x in lst) or "none"


def label(arm: str) -> str:
    """T2_C1 -> T2(C1), T_nosize_C2 -> T_nosize(C2); the base arms stay."""
    m = re.fullmatch(r"(.+)_(C[12])", arm)
    return f"{m.group(1)}({m.group(2)})" if m else arm


def md(header: list, rows: list) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(out)


def block(name: str, lines) -> str:
    return FB.block(name, "\n".join(lines) if not isinstance(lines, str) else lines)


def order_key(seq):
    pos = {k: i for i, k in enumerate(seq)}
    return lambda k: pos.get(k, len(pos))


# ------------------------------------------------------------------ files
def jload(path: Path):
    return json.loads(Path(path).read_text())


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


CSV_FILES = ("cells4", "binds4", "affected4_family", "affected4_names_K", "plates4_affected", "chips4_K", "plates4_K_val", "overall4_G", "overall4_K", "plates4_G")
HOLD_CSV = ("hold4_cells", "hold4_affected", "hold4_plates")


def first_commit(thin: Path, name: str) -> str:
    """The first 12 characters of the commit that added `name` to the repository ('unknown' when the history cannot say)."""
    try:
        p = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", name], cwd=Path(thin).resolve(), capture_output=True, text=True, timeout=60)
        ids = [x for x in p.stdout.split() if x]
        return ids[-1][:12] if ids else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def load_files(thin: Path = THIN) -> dict:
    thin = Path(thin)
    d = {"score": jload(thin / "score4.json"), "decision": jload(thin / "decision4.json"), "identity": jload(thin / "identity4.json")}
    for k in CSV_FILES:
        d[k] = pd.read_csv(thin / f"{k}.csv", float_precision="round_trip")
    d["hold"] = jload(thin / "hold4.json") if (thin / "hold4.json").exists() else None
    if d["hold"] is not None:
        for k in HOLD_CSV:
            d[k] = pd.read_csv(thin / f"{k}.csv", float_precision="round_trip")
    d["commits"] = {k: first_commit(thin, k) for k in ("decision4.json", "score4.json", "identity4.json", "hold4.json")}
    return d


def verify_inputs(thin: Path, dec: dict, hold: dict | None) -> None:
    """The blocks are rendered from the files the decision record names: their sha256 must be the recorded ones (and the HOLD record must name this decision record)."""
    thin = Path(thin)
    bad = [f for f, h in dec["inputs_sha256"].items() if sha256_file(thin / f) != h]
    if bad:
        raise ValueError(f"the files {bad} are not the ones the decision record was made from")
    if hold is not None and hold["decision_sha256"] != sha256_file(thin / "decision4.json"):
        raise ValueError("hold4.json was made from another decision record than the present decision4.json")


# ------------------------------------------------------------------ section 3: results before the HOLD step
def arm_sentence(a: str, r: dict) -> str:
    s = f"{label(a)} {'holds' if r['holds_0_6'] else 'does not hold'} by `0.6`"
    if r["failing_0_6"]:
        s += f" (conditions that fail: {fails(r['failing_0_6'])})"
    s += f"; it {'meets' if r['meets_stage2_five'] else 'does not meet'} stage 2's five conditions"
    if r["failing_stage2"]:
        s += f" (conditions that fail: {fails(r['failing_stage2'])})"
    return s + f"; it {'may' if r['offered_as_primary_before_hold'] else 'may not'} be offered as a primary arm before the HOLD step."


def render_outcome(dec: dict) -> str:
    head = ["arm", "class", "holds by 0.6", "conditions of 0.6 that fail", "meets stage 2's five conditions (A2)", "conditions of stage 2 that fail", "may be offered as a primary arm before the HOLD step"]
    rows = [[label(a), dec["arms"][a]["label"], yn(dec["arms"][a]["holds_0_6"]), fails(dec["arms"][a]["failing_0_6"]), yn(dec["arms"][a]["meets_stage2_five"]),
             fails(dec["arms"][a]["failing_stage2"]), yn(dec["arms"][a]["offered_as_primary_before_hold"])] for a in ARMS4]
    lines = ["**What rule `0.6` and amendment A2 returned, applied mechanically to each arm (before the HOLD step; the rule does not rank the arms)**", "", md(head, rows), ""]
    lines += ["- " + arm_sentence(a, dec["arms"][a]) for a in ARMS4]
    rep = dec["stage2_reproduced"]
    lines += ["", "Stage 2's own verdicts of C1 and C2 were recomputed from this run's numbers with stage 2's functions and compared with the committed `decision2.json`: "
              + "; ".join(f"{x} reproduced: {yn(rep[x]['reproduced'])} ({rep[x]['n_numbers']} numbers, largest difference {rep[x]['max_abs_diff']:.1e})" for x in ("C1", "C2")) + ".", ""]
    lines.append("**Expectations of `0.8` and A3, judged mechanically (details in the block of the expectations; (g) is judged at the HOLD step)**")
    lines.append("")
    for spec in ("T", "T2"):
        e = dec["expectations"][spec]
        lines.append(f"- {spec}: " + ", ".join(f"({k}) {held(e[k]['held'])}" for k in "cdef") + f", (g) {e['g']}.")
    lines += ["", dec["a_and_b"] + ".", "", LIMIT_SENTENCE]
    return block(RESULT_BLOCK, lines)


def stage2_margins(c: dict) -> dict:
    return {k: c[f"cond{k}"]["margin"] for k in range(1, 6)}


def render_notes(dec: dict, cells: pd.DataFrame, fam: pd.DataFrame) -> str:
    lines = ["**Read together with the verdicts (facts of the same files; nothing here changes a verdict)**", ""]
    for a in ARMS4:
        c = dec["stage2_conditions"][a]
        m = stage2_margins(c)
        low = min(m, key=lambda k: m[k])
        lines.append(f"- Stage 2's condition 1 for {label(a)}: difference of the scores to R0 {ci(c['cond1']['diff'], c['cond1']['lo'], c['cond1']['hi'], 3, True)} (family clusters, as stage 2 reads it), "
                     f"{pf(c['cond1']['pass'])}, margin {num(c['cond1']['margin'], 3)} points. The smallest margin of the five conditions is that of condition {low}: {num(m[low], 3)} points.")
    d = cells[cells["arm"].isin(ARMS4) & cells["cell"].isin(CELLS4)]
    groups = {"below": [], "not_below": [], "point": [], "none": []}
    for r in d.itertuples():
        tag = f"{label(r.arm)} {r.cell}"
        if r.n_affected == 0:
            groups["none"].append(tag)
        elif _f(r.aff_diff_family_lo) is None or _f(r.aff_diff_family_hi) is None:
            groups["not_below"].append(tag)
        elif abs(r.aff_diff_family_hi - r.aff_diff_family_lo) <= 1e-12:
            groups["point"].append(tag)
        elif r.aff_diff_family_hi < 0:
            groups["below"].append(tag)
        else:
            groups["not_below"].append(tag)
    lines += ["- Family-clustered intervals of the difference of the medians on the affected items (they decide nothing under `0.6`, declaration `0.5`): upper end below 0 in " + (", ".join(groups["below"]) or "no cell")
              + "; upper end not below 0, or not defined, in " + (", ".join(groups["not_below"]) or "no cell") + "; reduced to a single point (lower end equal to upper end) in "
              + (", ".join(groups["point"]) or "no cell") + "; no affected item in " + (", ".join(groups["none"]) or "no cell") + "."]
    counts = fam.groupby(["arm", "cell"])["family"].nunique()
    parts = [f"{label(a)} {c} {int(counts[(a, c)])}" for a in ARMS4 for c in CELLS4 if (a, c) in counts.index]
    lines.append("- Family units that hold at least one affected item (count per arm and cell): " + ("; ".join(parts) or "none") + ".")
    return block("thin_notes", lines)


def render_rows(score: dict, ident: dict) -> str:
    c = score["counts"]
    cells = [[k, CELL_TEXT.get(k, ""), v["set"], v["role"], ints(v["n"]), ints(v["n_found"]), ints(v["n"] - v["n_found"]), ints(v["plates"]), ints(v["families"])] for k, v in score["cells"].items()]
    fit_txt = ", ".join(r + " " + ints(v) + " items on " + ints(c["fit_plates"][r]) + " plates" for r, v in c["fit_items"].items())
    hold_txt = ", ".join(r + " " + ints(v) for r, v in c["hold_items"].items())
    left_txt = ", ".join(r + " " + ints(v) for r, v in c["plates_left_out"].items())
    unknown_txt = "; ".join(k + ": " + ints(sum(v.values()) if v else 0) for k, v in score["unknown_names"].items())
    lines = ["**Cells (the four cells of `0.6` are G/ip, G/v3b, K/ip and K/v3b; items = scored ground-truth items; a missed item has volume 0 and APE 100 in every arm)**", "",
             md(["cell", "what it is", "set", "role", "items", "found", "missed", "plates", "family units"], cells), "",
             "FIT items of K: " + fit_txt + "; " + ints(c["fit_families"]) + " family units. Validation: " + ints(c["val_items"]) + " items on " + ints(c["val_plates"]) + " plates in "
             + ints(c["val_families"]) + " family units. HOLD items (counted here, not loaded, not scored): " + hold_txt + "; HOLD families: " + ", ".join(c["hold_families"]) + ".",
             "Plates of K that the identity gate of stage 2 left out: " + left_txt + ". Names that are in no row of the frozen table, per cell: " + unknown_txt + "."]
    return block("thin_rows", lines)


def render_identity(ident: dict, score: dict) -> str:
    chk = [[k.replace("_", " "), yn(v)] for k, v in ident["checks"].items()]
    cmp_rows = [[name, ints(ident[key]["n_numbers"]), f"{ident[key]['max_abs_diff']:.1e}", ints(ident[key]["n_keys_in_one_only"])]
                for name, key in (("G: score block of the true-mask FIT rows against stage 1's `core.json`", "g_score_block"), ("K: score block against `score2.json`", "k_score_block"),
                                  ("K: stage 2's core numbers against `score2.json`", "k_core_vs_score2"), ("K: core numbers with the wrappers that add no arm against the plain call", "k_wrapped_vs_plain"))]
    arms = [[r, num(ident["g_arms_vs_formula"][r], 1), num(ident["k_arms_vs_formula"][r], 1)] for r in BASE_SHOWN]
    p, n = ident["prior"], ident["names"]
    empty, missed_k = n["fit_names_not_in_table"].get("", 0), sum(score["cells"][c]["n"] - score["cells"][c]["n_found"] for c in K_CELLS)
    empty_note = (f" (the empty name is the name of an item without a chain item, a missed item; K/ip and K/v3b hold {ints(missed_k)} missed items{', the same number' if empty == missed_k else ', NOT the same number'})"
                  if empty else "")
    lines = [f"**Identity gate (before any number of an arm T): passed {yn(ident['passed'])}**", "", md(["check", "passed"], chk), "",
             md(["comparison", "numbers compared", "largest absolute difference", "keys in one record only"], cmp_rows), "",
             md(["base arm", "G: largest difference to a plain-numpy formula", "K: largest difference to a plain-numpy formula"], arms), "",
             f"Code that ran: git head {ident['code']['git_head'][:12]}, `pipeline/eval/fullplates_thin.py` sha256 {ident['code']['code_sha256']['pipeline/eval/fullplates_thin.py']}, "
             f"`pipeline/tests/test_fullplates_thin.py` sha256 {ident['code']['code_sha256']['pipeline/tests/test_fullplates_thin.py']}; code dirty: {yn(ident['code']['code_dirty'])}; B = {ints(ident['B'])}.",
             f"Frozen table: sha256 {p['table_sha256']}, {ints(p['n_names'])} names. Class S: {', '.join(p['S'])}. Class S2: {', '.join(p['S2'])}. Names in the read-out classes: T_cap {ints(p['n_cap'])}, "
             f"T_one {ints(p['n_one'])}, T_flat {ints(p['n_flat'])}, T_any {ints(p['n_any'])}.",
             f"Names: {ints(n['found_fit_items'])} found FIT items of K, of which {ints(n['found_without_name'])} without a chain name; FIT names not in the table: "
             f"{', '.join(f'{(k if k else chr(34) * 2)} {ints(v)}' for k, v in n['fit_names_not_in_table'].items()) or 'none'}{empty_note}; names of G not in the table: {fails(list(n['g_names_not_in_table']))}."]
    return block("thin_identity", lines)


def render_rule(dec: dict, arm: str) -> str:
    r, a2 = dec["rules"][arm], dec["stage2_conditions"][arm]
    c1, c2, c3 = r["cond1"], r["cond2"], r["cond3"]
    t1 = [[lab, ints(c1[lab]["n_affected"]), num(c1[lab]["med_x"]), num(c1[lab]["med_t"]), snum(c1[lab]["diff"]), snum(c1[lab]["hi"]), yn(c1[lab]["n_ok"]), yn(c1[lab]["lower"]), yn(c1[lab]["below_0"]),
           pf(c1[lab]["pass"])] for lab in CELLS4]
    t2 = [[lab, arrow(c2["cells"][lab]["med_x"], c2["cells"][lab]["med_t"], 2), arrow(c2["cells"][lab]["mean_x"], c2["cells"][lab]["mean_t"], 2), yn(c2["cells"][lab]["median_ok"]),
           yn(c2["cells"][lab]["mean_ok"]), pf(c2["cells"][lab]["pass"])] for lab in CELLS4]
    tv = [[side, arrow(v["med_x"], v["med_t"], 2), snum(v["median_diff"], 2), arrow(v["plate_med_x"], v["plate_med_t"], 2), snum(v["plate_diff"], 2), num(v["limit"], 2), pf(v["pass"])]
          for side, v in c2["val"].items()]
    t3 = [[lab, ints(c3[lab]["n_affected"]), ints(c3[lab]["n_worse"]), pct(c3[lab]["share"]), pct(c3[lab]["limit"], 0), pf(c3[lab]["pass"])] for lab in K_CELLS]
    c = a2
    rows5 = [[f"1: score({label(arm)}) minus score(R0), family clusters, upper end below 0", ci(c["cond1"]["diff"], c["cond1"]["lo"], c["cond1"]["hi"], 3, True), num(c["cond1"]["margin"], 3), pf(c["cond1"]["pass"])],
             [f"2: validation plates, median APE of the arm minus R0, at most {FC.COND_PP:.1f}", f"{snum(c['cond2']['diff'], 3)} (arm {num(c['cond2']['x'], 3)}, R0 {num(c['cond2']['r0'], 3)})",
              num(c["cond2"]["margin"], 3), pf(c["cond2"]["pass"])]]
    for rt in ("main", "v3b_nom"):
        v = c["cond3"][rt]
        rows5.append([f"3: items of {FC.BIG_ML:g} mL and above, FIT, median APE of the arm minus R0, at most {FC.COND_PP:.1f}, root {rt}", f"{snum(v['diff'], 3)} (arm {num(v['x'], 3)}, R0 {num(v['r0'], 3)})",
                      num(v["margin"], 3), pf(v["pass"])])
    for rt in ("main", "v3b_nom"):
        v = c["cond4"][rt]
        rows5.append([f"4: absolute signed median of the arm not larger than that of R0, found FIT items, root {rt}", f"{num(v['abs_x'], 3)} against {num(v['abs_r0'], 3)}", num(v["margin"], 3), pf(v["pass"])])
    rows5.append([f"5: validation plates, median per-plate total APE of the arm minus R0, at most {FC.COND_PP:.1f}", f"{snum(c['cond5']['diff'], 3)} (arm {num(c['cond5']['x'], 3)}, R0 {num(c['cond5']['r0'], 3)})",
                  num(c["cond5"]["margin"], 3), pf(c["cond5"]["pass"])])
    lines = [f"**{label(arm)}: the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**", "",
             "Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):", "",
             md(["cell", "affected items", "median APE x", "median APE t", "difference t minus x", "upper end", "at least the minimum count", "lower", "upper end below 0", "verdict"], t1), "",
             f"Condition 1 {pf(c1['pass'])}. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):", "",
             md(["cell", "median APE", "mean APE", "median not larger", "mean not larger", "verdict"], t2), "",
             md(["validation, set", "median item APE", "difference", "median per-plate total APE", "difference", "limit", "verdict"], tv), "",
             f"Condition 2 {pf(c2['pass'])}. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):", "",
             md(["cell", "affected items", "worse by more than 10 points", "share", "limit", "verdict"], t3), "",
             f"Condition 3 {pf(c3['pass'])}. Failing conditions of `0.6`: {fails(r['failing'])}. Rule `0.6` {'holds' if r['holds'] else 'does not hold'} for {label(arm)}.", "",
             f"**{label(arm)}: the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**", "",
             md(["condition", "numbers", "margin", "verdict"], rows5), "", f"Failing conditions of stage 2: {fails(a2['failing'])}.", "", f"Result: {a2['sentence']}"]
    return block(f"thin_rule_{arm}", lines)


def render_affected(cells: pd.DataFrame) -> str:
    d = cells[cells["arm"].isin(ARMS4) & cells["cell"].isin(CELLS4)].copy()
    d["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(CELLS4))
    d = d.sort_values(["_a", "_c"])
    t1 = [[label(r.arm), r.cell, ints(r.n), ints(r.n_affected), pct(r.share_affected), ints(r.n_affected_true_in_class), ints(r.n_affected_chips_by_truth), ints(r.n_affected_not_chips),
           ints(r.n_worse10)] for r in d.itertuples()]
    t2 = [[label(r.arm), r.cell, ints(r.n_affected), arrow(r.aff_med_x, r.aff_med_t), arrow(r.aff_mean_x, r.aff_mean_t), ci(r.aff_diff, r.aff_diff_scene_lo, r.aff_diff_scene_hi, 1, True),
           ci(r.aff_diff, r.aff_diff_family_lo, r.aff_diff_family_hi, 1, True), f"{ints(r.nan_draws_scene)} / {ints(r.nan_draws_family)}"] for r in d.itertuples()]
    lines = ["**Affected FIT items per arm and cell (an item is affected when the arm's volume differs from the base arm's; x = the base arm of the arm, t = the arm; in K the true name is the matched ground-truth "
             "item's; `-` = not defined, e.g. no affected item or a cell of G)**", "",
             md(["arm", "cell", "FIT items", "affected items", "share of the FIT items", "affected items whose true name is in the class", "affected items that are chips by truth",
                 "affected items that are not chips by truth", "affected items worse by more than 10 points"], t1), "",
             "**APE of the affected items before and after (percent; the difference is the median of the arm minus the median of x, with the 95 % interval of the scene clusters and then of the family units; "
             "the last column counts the bootstrap replicates without an affected item, scene / family, which are left out of the percentiles)**", "",
             md(["arm", "cell", "affected items", "median APE x -> t", "mean APE x -> t", "difference of medians, scene clusters", "difference of medians, family units", "replicates without an affected item"], t2)]
    return block("thin_affected", lines)


def render_affected_family(fam: pd.DataFrame) -> str:
    d = fam[fam["arm"].isin(ARMS4) & fam["cell"].isin(CELLS4)].copy()
    d["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(CELLS4))
    d = d.sort_values(["_a", "_c", "n_affected", "family"], ascending=[True, True, False, True])
    rows = [[label(r.arm), r.cell, r.family, ints(r.n_affected), arrow(r.med_ape_x, r.med_ape_t), arrow(r.mean_ape_x, r.mean_ape_t)] for r in d.itertuples()]
    return block("thin_affected_family", ["**Affected FIT items by true family unit (G and K; APE in percent, x -> t)**", "",
                                          md(["arm", "cell", "family unit", "affected items", "median APE x -> t", "mean APE x -> t"], rows)])


def render_affected_names(names: pd.DataFrame) -> str:
    d = names[names["arm"].isin(ARMS4) & names["cell"].isin(K_CELLS)].copy()
    d["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(K_CELLS))
    d = d.sort_values(["_a", "_c", "n_affected", "name", "true_name"], ascending=[True, True, False, True, True])
    rows = [[label(r.arm), r.cell, r.name, r.true_name, yn(bool(r.true_in_class)), ints(r.n_affected), arrow(r.med_ape_x, r.med_ape_t)] for r in d.itertuples()]
    return block("thin_affected_names_K", ["**Affected FIT items of K by the chain's name and the matched item's true name (`true name in the class` is the literal reading of `0.7`; APE in percent, x -> t)**", "",
                                           md(["arm", "cell", "chain's name", "true name", "true name in the class", "affected items", "median APE x -> t"], rows)])


def render_chips(score: dict, chips: pd.DataFrame) -> str:
    cm = score["chips"]
    t1 = [["chips by truth (found items)"] + [f"{ints(cm[c]['n_chips'])} ({ints(cm[c]['n_found'])})" for c in CELLS4]]
    t1 += [[label(a)] + [num(cm[c]["median_ape"][a]) for c in CELLS4] for a in SHOWN]
    t2 = []
    for c in K_CELLS:
        k = cm[c]
        n = k["n_found"]
        t2.append([c, ints(n), f"{ints(k['named_tortilla_chips'])} ({pct(k['named_tortilla_chips'] / n if n else float('nan'))})"]
                  + [f"{ints(k['in_class'][v])} ({pct(k['in_class'][v] / n if n else float('nan'))})" for v in CLASS_VARIANTS])
    d = chips.copy()
    d["_c"] = d["cell"].map(order_key(K_CELLS))
    d = d.sort_values(["_c", "n_found_chips", "name"], ascending=[True, False, True])
    t3 = [[r.cell, r.name, ints(r.n_found_chips)] + [yn(bool(getattr(r, f"in_{v}"))) for v in ("S", "S2", "cap", "one", "flat", "any")] for r in d.itertuples()]
    lines = ["**Median APE of the chips (the FIT items whose true name is `tortilla chips`) per arm and cell, percent**", "",
             md(["arm"] + list(CELLS4), t1), "",
             "**K: the true chips that the chain found: how many carry the name `tortilla chips` and how many carry a name in each class**", "",
             md(["cell", "found true chips", "named `tortilla chips`"] + [f"in {v}" for v in CLASS_VARIANTS], t2), "",
             "**K: the names the chain gave to the found true chips (the chips named outside the classes are the misses of the class)**", "",
             md(["cell", "chain's name", "found true chips", "in S", "in S2", "in cap", "in one", "in flat", "in any"], t3)]
    return block("thin_chips", lines)


OVERALL_HEAD = ["unit", "arm", "items", "median APE, scene clusters", "median APE, family units", "mean APE", "90th percentile", "signed median", "share APE up to 10", "minus R0, scene clusters", "minus C2, scene clusters"]


def render_overall(df: pd.DataFrame, name: str, title: str) -> str:
    d = df[df["arm"].isin(SHOWN)].copy()
    units = list(dict.fromkeys(df["unit"]))
    d["_u"], d["_a"] = d["unit"].map(order_key(units)), d["arm"].map(order_key(SHOWN))
    d = d.sort_values(["_u", "_a"])
    rows = [[r.unit, label(r.arm), ints(r.n), ci(r.median_ape, r.ape_scn_lo, r.ape_scn_hi), ci(r.median_ape, r.ape_fam_lo, r.ape_fam_hi), num(r.mean_ape), num(r.p90_ape), snum(r.median_signed),
             pct(r.share_ape_le_10), ci(r.d_R0, r.d_R0_scn_lo, r.d_R0_scn_hi, 2, True), ci(r.d_C2, r.d_C2_scn_lo, r.d_C2_scn_hi, 2, True)] for r in d.itertuples()]
    return block(name, [title, "", md(OVERALL_HEAD, rows)])


def render_binds(binds: pd.DataFrame) -> str:
    d = binds[binds["arm"].isin(ARMS4) & binds["cell"].isin(BINDS_CELLS)].copy()
    d["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(BINDS_CELLS))
    d = d.sort_values(["_a", "_c"])
    rows = [[label(r.arm), r.cell, ints(r.in_class), ints(r.fail_height_only), ints(r.fail_area_only), ints(r.fail_both), ints(r.pass_both), ints(r.pass_both_capped), ints(r.pass_both_cap_not_below_v)]
            for r in d.itertuples()]
    return block("thin_binds", ["**The size conditions (found items whose name is in the class: how often the height condition h <= H and the footprint condition A <= L^2 / 100 bind; `capped` = the cap A t / 10 is "
                                "below the base volume, so the item is affected)**", "",
                                md(["arm", "cell", "items in the class", "fail the height condition only", "fail the footprint condition only", "fail both", "pass both", "pass both and capped",
                                    "pass both, cap not below the volume"], rows)])


def render_plates(g: pd.DataFrame, kval: pd.DataFrame, aff: pd.DataFrame) -> str:
    def plate_rows(df, with_cell):
        d = df[(df["group"] == "all") & df["arm"].isin(SHOWN)].copy()
        if with_cell:
            cells = list(dict.fromkeys(df["cell"]))
            d["_c"] = d["cell"].map(order_key(cells))
        else:
            d["_c"] = 0
        d["_a"] = d["arm"].map(order_key(SHOWN))
        d = d.sort_values(["_c", "_a"])
        return [([r.cell] if with_cell else []) + [label(r.arm), ints(r.n_plates), ci(r.median_ape, r.ape_scn_lo, r.ape_scn_hi), snum(r.median_signed), num(r.mean_ape), ci(r.d_R0, r.d_R0_scn_lo, r.d_R0_scn_hi, 2, True),
                                                   ci(r.d_C2, r.d_C2_scn_lo, r.d_C2_scn_hi, 2, True)] for r in d.itertuples()]
    head = ["arm", "plates", "median per-plate total APE, scene clusters", "signed median", "mean APE", "minus R0, scene clusters", "minus C2, scene clusters"]
    a = aff[aff["arm"].isin(ARMS4)].copy()
    rows_a = []
    for arm in ARMS4:
        for cell in list(dict.fromkeys(a["cell"])):
            s = a[(a["arm"] == arm) & (a["cell"] == cell)]
            if len(s):
                rows_a.append([label(arm), cell, ints(len(s)), arrow(s["ape_x"].median(), s["ape_t"].median()), arrow(s["ape_x"].mean(), s["ape_t"].mean()), ints(int((s["ape_t"] < s["ape_x"]).sum())),
                               ints(int((s["ape_t"] > s["ape_x"]).sum()))])
    lines = ["**Per-plate totals of G over the scored items of a plate (cells G/ip, G/v3b and G/val; the carve and plane strata of stage 1 are in `plates4_G.csv`)**", "",
             md(["cell"] + head, plate_rows(g, True)), "",
             "**Per-plate totals of K on the validation plates (all kept chain items of a plate; the sealed plates are totalled at the HOLD step only)**", "",
             md(head, plate_rows(kval, False)), "",
             "**Plates that hold at least one affected item (G; per-plate total over the scored items of the plate; APE in percent, x -> t over those plates)**", "",
             md(["arm", "cell", "plates with an affected item", "median APE of the plate total x -> t", "mean x -> t", "plates where the APE falls", "plates where the APE rises"], rows_a)]
    return block("thin_plates", lines)


def render_readouts(cells: pd.DataFrame) -> str:
    d = cells[cells["arm"].map(lambda a: re.sub(r"_C[12]$", "", a) in READOUTS) & cells["cell"].isin(CELLS4)].copy()
    d["_s"] = d["arm"].map(lambda a: order_key(READOUTS)(re.sub(r"_C[12]$", "", a)))
    d["_b"], d["_c"] = d["base"].map(order_key(("C1", "C2"))), d["cell"].map(order_key(CELLS4))
    d = d.sort_values(["_s", "_b", "_c"])
    rows = [[label(r.arm), r.cell, ints(r.n_affected), arrow(r.aff_med_x, r.aff_med_t), arrow(r.med_x, r.med_t, 2), arrow(r.mean_x, r.mean_t, 2), ints(r.n_worse10)] for r in d.itertuples()]
    v = cells[cells["cell"].isin(("G/val", "K/val")) & cells["arm"].map(lambda a: re.sub(r"_C[12]$", "", a) in READOUTS or a in ARMS4)].copy()
    arms = sorted(set(v["arm"]), key=order_key(list(ARMS4) + [a + "_" + x for a in READOUTS for x in ("C1", "C2")]))
    val_rows = [[label(a)] + [ints(v[(v["arm"] == a) & (v["cell"] == c)]["n_affected"].iloc[0]) if len(v[(v["arm"] == a) & (v["cell"] == c)]) else "-" for c in ("G/val", "K/val")] for a in arms]
    lines = ["**Read-out variants (no decision; x = the base arm of the arm, t = the arm; APE in percent; the variants are defined in `0.3`, A1 and section 2.1; the `true` variants exist on K only)**", "",
             md(["arm", "cell", "affected items", "median APE of the affected items x -> t", "median APE over all FIT items x -> t", "mean APE over all FIT items x -> t", "affected items worse by more than 10 points"], rows), "",
             "**Validation plates: affected items per arm and read-out variant**", "", md(["arm", "G/val", "K/val"], val_rows)]
    return block("thin_readouts", lines)


def render_expectations(dec: dict) -> str:
    ex = dec["expectations"]
    rows_c = [[spec + "(C2)", num(ex[spec]["c"]["values"]["ip"]), num(ex[spec]["c"]["values"]["v3b"]), f"{num(ex[spec]['c']['range'][0], 0)} to {num(ex[spec]['c']['range'][1], 0)}", held(ex[spec]["c"]["held"])]
              for spec in ("T", "T2")]
    rows_d = []
    for spec in ("T", "T2"):
        for s, p in ex[spec]["d"]["parts"].items():
            rows_d.append([spec, s, ints(p["n_found_chips"]), pct(p["share_in_class"]), pct(p["share_named_chips"]), held(p["first_part"]), ints(p["n_affected"]), pct(p["share_affected_not_chips"]),
                           held(p["second_part"])])
    rows_e = []
    for spec in ("T", "T2"):
        rg = ex[spec]["e"]["ranges"]
        for x, per in ex[spec]["e"]["parts"].items():
            for s, p in per.items():
                rows_e.append([spec, x, s, yn(ex[spec]["e"]["holds"][x]), snum(p["mean_fall"], 2), f"{num(rg['mean'][0], 1)} to {num(rg['mean'][1], 1)}", snum(p["median_fall"], 2),
                               f"{num(rg['median'][0], 1)} to {num(rg['median'][1], 1)}", held(p["in_range"])])
    rows_f = [[spec, ", ".join(f"{k} {ints(v)}" for k, v in ex[spec]["f"]["n_affected"].items()), ints(ex[spec]["f"]["limit"]), held(ex[spec]["f"]["held"])] for spec in ("T", "T2")]
    rows_all = [[spec] + [held(ex[spec][k]["held"]) for k in "cdef"] + [ex[spec]["g"]] for spec in ("T", "T2")]
    lines = ["**(c) G: median APE of the chips under the arm on the base C2, per sensor model (percent)**", "",
             md(["arm", "G/ip", "G/v3b", "range", "verdict"], rows_c), "",
             "**(d) K: the found true chips and the affected items, per sensor model (for T the first part reads the share of found true chips whose chain name is in S, at least 80 %; for T2 it reads the share that "
             "carry the name `tortilla chips`, between 50 and 75 %; the second part reads the share of the affected FIT items that are not chips by truth, at most 15 %)**", "",
             md(["arm family", "sensor", "found true chips", "share named in S (T) or S2 (T2)", "share named `tortilla chips`", "first part", "affected items", "share not chips by truth", "second part"], rows_d), "",
             "**(e) both arms of the family hold by `0.6` and the mean and median APE over all FIT items of K fall (base minus arm, points)**", "",
             md(["arm family", "base", "sensor", "the arm holds by `0.6`", "fall of the mean", "range", "fall of the median", "range", "verdict"], rows_e), "",
             "**(f) validation: affected items (G and K, each base arm)**", "", md(["arm family", "affected items", "limit", "verdict"], rows_f), "",
             "**All expectations, as judged from the record**", "", md(["arm family", "(c)", "(d)", "(e)", "(f)", "(g)"], rows_all)]
    return block("thin_expectations", lines)


def render_decision(dec: dict, score: dict, commits: dict) -> str:
    inp = [[k, v] for k, v in dec["inputs_sha256"].items()]
    cs = lambda c: f"git head {c['git_head'][:12]}, module sha256 {c['code_sha256']['pipeline/eval/fullplates_thin.py']}, tests sha256 {c['code_sha256']['pipeline/tests/test_fullplates_thin.py']}, code dirty: {yn(c['code_dirty'])}"
    lines = [f"**The decision record `decision4.json` (first committed in {commits['decision4.json']}; `score4.json` in {commits['score4.json']}; `identity4.json` in {commits['identity4.json']})**", "",
             f"The record was made from the files below (sha256 as recorded) with B = {ints(dec['B'])} and the declared seeds (scene clusters {ints(score['seeds']['scene'])}, family units {ints(score['seeds']['family'])}), "
             f"on the planner's part of {ints(dec['planner_part_bytes'])} bytes.", "", md(["file of `results/fullplates/thin/`", "sha256"], inp), "",
             f"Code of the scoring stage: {cs(dec['score_code'])}. Code of the decision stage: {cs(dec['code'])}. Code of the identity gate: {cs(dec['identity_code'])}.", ""]
    lines += ["- " + arm_sentence(a, dec["arms"][a]) for a in ARMS4]
    lines += ["", "The HOLD second gate and expectation (g) are not part of this record; they are judged at the HOLD step, once, after this record and this document are committed."]
    return block("thin_decision", lines)


# ------------------------------------------------------------------ the HOLD stage
def share_worse(c: dict) -> float:
    n = c["n_affected"]
    return (c["n_worse10"] / n) if n else float("nan")


def render_hold_outcome(dec: dict, hold: dict) -> str:
    rows, sents = [], []
    for a in ARMS4:
        g, ga, ar = hold["g"][a], hold["gate"][a], dec["arms"][a]
        k = ga["cells"]
        rows.append([label(a), yn(ar["holds_0_6"]), yn(ar["meets_stage2_five"]), arrow(k["K/ip"]["mean_x"], k["K/ip"]["mean_t"], 2), arrow(k["K/v3b"]["mean_x"], k["K/v3b"]["mean_t"], 2), yn(ga["triggered"]),
                     f"{pct(g['shares']['K/ip'])} / {pct(g['shares']['K/v3b'])}", held(g["held"]), yn(g["offered_as_primary_final"])])
        sents.append(f"- {label(a)}: the second gate is {'triggered' if ga['triggered'] else 'not triggered'}; expectation (g) {held(g['held'])}; "
                     f"the arm {'may' if g['offered_as_primary_final'] else 'may not'} be offered as a primary arm (final).")
    lines = [f"**HOLD, once ({hold['label']}; code git head {hold['code']['git_head'][:12]}; B = {ints(hold['B'])}). The second gate and expectation (g) for the four arms**", "",
             md(["arm", "holds by 0.6", "meets stage 2's five conditions", "K/ip: mean APE of all HOLD items, base -> arm", "K/v3b: mean APE, base -> arm", "second gate triggered", "share of the HOLD items affected, K/ip / K/v3b",
                 "(g)", "offered as a primary arm: final"], rows), ""]
    lines += sents
    lines += ["", "**Every expectation of `0.8` and A3, from the decision record and the HOLD record ((g) per arm)**", ""]
    for spec in ("T", "T2"):
        e = dec["expectations"][spec]
        gs = ", ".join(f"{label(spec + '_' + x)} {held(hold['g'][spec + '_' + x]['held'])}" for x in ("C1", "C2"))
        lines.append(f"- {spec}: " + ", ".join(f"({k}) {held(e[k]['held'])}" for k in "cdef") + f", (g) {gs}.")
    lines.append("- " + dec["a_and_b"] + ".")
    lines += ["", f"The second gate is triggered when, under either sensor model, the mean APE over all HOLD items of K (found and missed) of the arm is larger than that of its base by more than 1e-9; expectation (g) "
              f"is held when under both sensor models the share of affected HOLD items is below {pct(next(iter(hold['g'].values()))['limit'], 0)} and the second gate is not triggered.", "", LIMIT_SENTENCE]
    return block("thin_hold_outcome", lines)


def render_hold_cells(hold: dict) -> str:
    rows = []
    for a in ARMS4:
        for lab in CELLS4:
            c = hold["cmp"][a][lab]
            rows.append([label(a), lab, ints(c["n"]), ints(c["n_found"]), ints(c["n_affected"]), pct(c["share_affected"]), ints(c["n_worse10"]), pct(share_worse(c)), arrow(c["med_x"], c["med_t"], 2),
                         arrow(c["mean_x"], c["mean_t"], 2), arrow(c["aff_med_x"], c["aff_med_t"]), arrow(c["aff_mean_x"], c["aff_mean_t"])])
    cells = [[k, ints(v["n"]), ints(v["n_found"]), ints(v["plates"]), ints(len(v["families"]))] for k, v in hold["cells"].items()]
    ro = []
    for spec in READOUTS:
        for x in ("C1", "C2"):
            a = f"{spec}_{x}"
            if a in hold["cmp"]:
                ro.append([label(a)] + [f"{ints(hold['cmp'][a][lab]['n_affected'])} ({pct(hold['cmp'][a][lab]['share_affected'])})" if lab in hold["cmp"][a] else "-" for lab in CELLS4])
    lines = [f"**HOLD items per cell ({hold['label']})**", "", md(["cell", "HOLD items", "found", "plates", "family units"], cells), "",
             "**The four arms on the HOLD items: affected items, items worse by more than 10 points, medians and means before and after (APE in percent, x -> t; x = the base arm of the arm; the all-items "
             "columns include the missed items)**", "",
             md(["arm", "cell", "items", "found", "affected", "share of the items", "affected and worse by more than 10 points", "share of the affected", "median APE, all items x -> t", "mean APE, all items x -> t",
                 "median APE, affected x -> t", "mean APE, affected x -> t"], rows), "",
             "**Read-out variants on the HOLD items: affected items (share of the items)**", "", md(["arm"] + list(CELLS4), ro)]
    return block("thin_hold_cells", lines)


def render_hold_affected(aff: pd.DataFrame) -> str:
    d = aff[aff["arm"].isin(ARMS4)].copy()
    cells = list(CELLS4)
    d["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(cells))
    fam = d.groupby(["_a", "_c", "arm", "cell", "family"], sort=True).agg(n=("ape_x", "size"), mx=("ape_x", "median"), mt=("ape_t", "median")).reset_index().sort_values(["_a", "_c", "n", "family"], ascending=[True, True, False, True])
    rows_f = [[label(r.arm), r.cell, r.family, ints(r.n), arrow(r.mx, r.mt)] for r in fam.itertuples()]
    k = d[d["cell"].isin(K_CELLS)]
    nm = k.groupby(["_a", "_c", "arm", "cell", "name", "true_name"], sort=True).agg(n=("ape_x", "size"), mx=("ape_x", "median"), mt=("ape_t", "median")).reset_index().sort_values(["_a", "_c", "n", "name", "true_name"], ascending=[True, True, False, True, True])
    rows_n = [[label(r.arm), r.cell, r.name, r.true_name, ints(r.n), arrow(r.mx, r.mt)] for r in nm.itertuples()]
    lines = ["**Affected HOLD items by true family unit (APE in percent, x -> t, median of the affected items)**", "", md(["arm", "cell", "family unit", "affected items", "median APE x -> t"], rows_f), "",
             "**Affected HOLD items of K by the chain's name and the matched item's true name**", "", md(["arm", "cell", "chain's name", "true name", "affected items", "median APE x -> t"], rows_n)]
    return block("thin_hold_affected", lines)


def render_hold_plates(hold: dict) -> str:
    rows = []
    for cell, per in hold["plates"].items():
        for a in SHOWN:
            if a in per:
                p = per[a]
                rows.append([cell, label(a), ints(p["n_plates"]), num(p["med_plate"], 2), num(p["mean_plate"], 2), snum(p["signed_plate"], 2), ints(p.get("n_plates_affected")), arrow(p.get("aff_plate_med_x"), p.get("aff_plate_med_t")),
                             ints(p.get("n_extras")), ints(p.get("n_missed"))])
    return block("thin_hold_plates", ["**Per-plate totals of the first sealed set over ALL items of a plate (the HOLD items enter; APE in percent; K: every kept chain item, an extra capped by its own name; the table of "
                                      "every plate is `hold4_plates.csv`)**", "",
                                      md(["cell", "arm", "plates", "median per-plate total APE", "mean", "signed median", "plates with an affected item", "median APE of those plates x -> t", "extras", "missed items"], rows)])


def render_records(mut_arm: dict | None, mut_doc: dict | None, hold: dict | None, score: dict) -> str:
    rows = []
    for name, m in (("`pipeline/eval/fullplates_thin.py` against `pipeline/tests/test_fullplates_thin.py`", mut_arm), ("`pipeline/tools/thin_arm_doc.py` against `pipeline/tests/test_thin_arm_doc.py`", mut_doc)):
        if m is not None:
            rows.append([name, ints(m["n_mutants"]), ints(m["n_caught"]), fails(m["missed"]), fails(m["undecided"]), m["module_sha256"]])
    lines = ["**Mutation records (one-line deliberate defects of a module; a mutant is caught when a test fails)**", "",
             md(["module against its tests", "mutants", "caught", "missed", "undecided", "module sha256 at the run"], rows), ""]
    if hold is not None:
        lines.append(f"Run times: scoring stage {num(score['seconds'], 1)} s, HOLD stage {num(hold['seconds'], 1)} s.")
    return block("thin_records", lines)


# ------------------------------------------------------------------ assembling
def build_blocks(thin: Path = THIN, files: dict | None = None) -> dict:
    thin = Path(thin)
    d = files if files is not None else load_files(thin)
    verify_inputs(thin, d["decision"], d["hold"])
    dec, sc = d["decision"], d["score"]
    bl = {}
    for text in (render_outcome(dec), render_notes(dec, d["cells4"], d["affected4_family"]), render_rows(sc, d["identity"]), render_identity(d["identity"], sc)):
        bl.update(FB.parse_blocks(text))
    for a in ARMS4:
        bl.update(FB.parse_blocks(render_rule(dec, a)))
    for text in (render_affected(d["cells4"]), render_affected_family(d["affected4_family"]), render_affected_names(d["affected4_names_K"]), render_chips(sc, d["chips4_K"]),
                 render_overall(d["overall4_G"], "thin_overall_G", "**Overall tables of stage 1 (true masks, true names) with the arms T and T2 added: all items of a unit; APE in percent; intervals 95 %, B = 10000**"),
                 render_overall(d["overall4_K"], "thin_overall_K", "**Overall tables of stage 2 (the chain's masks and names) with the arms T and T2 added: all scored items of a unit, missed items counted at APE 100; APE in percent**"),
                 render_binds(d["binds4"]), render_plates(d["plates4_G"], d["plates4_K_val"], d["plates4_affected"]), render_readouts(d["cells4"]), render_expectations(dec), render_decision(dec, sc, d["commits"])):
        bl.update(FB.parse_blocks(text))
    if d["hold"] is not None:
        h = d["hold"]
        for text in (render_hold_outcome(dec, h), render_hold_cells(h), render_hold_affected(d["hold4_affected"]), render_hold_plates(h)):
            bl.update(FB.parse_blocks(text))
        mut_arm = jload(thin / "mutants_arm.json") if (thin / "mutants_arm.json").exists() else None
        mut_doc = jload(thin / "mutants_arm_doc.json") if (thin / "mutants_arm_doc.json").exists() else None
        bl.update(FB.parse_blocks(render_records(mut_arm, mut_doc, h, sc)))
    return bl


def tables_md(blocks: dict) -> str:
    head = "# Generated tables of docs/FULL_PLATES_THIN.md (tools.thin_arm_doc; every number of sections 3 onward is in one of these blocks)\n"
    return head + "\n" + "\n".join(blocks.values())


def stage_tables(thin: Path = THIN) -> dict:
    blocks = build_blocks(thin)
    (Path(thin) / TABLES_NAME).write_text(tables_md(blocks))
    return blocks


# ------------------------------------------------------------------ the document
CODE_SPAN = re.compile(r"`[^`\n]*`")
REFERENCE = re.compile(r"\b(?:stages?|sections?)\s+\d+(?:\.\d+)?(?:\s*(?:to|and)\s*\d+(?:\.\d+)?)*", re.I)       # a name of a stage or a section of a document is not a result
NUMBER = re.compile(r"(?<![A-Za-z0-9_])\d+(?:[.,:/]\d+)*(?![A-Za-z0-9_])")


def prose_numbers(text: str) -> list:
    """The numbers in the hand-written text: what is left after the generated blocks, the code fences, the code spans and the heading lines are removed; digits that are part of an identifier (T2, C1, A3, sha256,
    4B) are not numbers."""
    t = FB.BLOCK_RE.sub("", text)
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    t = CODE_SPAN.sub("", t)
    t = t.replace("CONFIRM-2", "CONFIRM")
    t = REFERENCE.sub("", t)
    t = "\n".join(line for line in t.splitlines() if not line.startswith("#"))
    return NUMBER.findall(t)


def sections(b: bytes) -> dict:
    """The document cut as the generators cut it: the planner's part, section 1, section 2 and the rest (sections 3 onward); None where a heading is missing."""
    i2 = b.find(b"\n## 2. ")
    i3 = b.find(b"\n## 3. ", max(i2, 0))
    return {"planner": b[:TD.PLANNER_BYTES], "s1": TD.section1_bytes(b), "s2": None if i2 < 0 else (b[i2:] if i3 < 0 else b[i2:i3]), "rest": b"" if i3 < 0 else b[i3:]}


def headings(text: str) -> list:
    return [ln for ln in text.splitlines() if ln.startswith("## ")]


def word_hits(text: str, words) -> list:
    low = text.lower()
    return [w for w in words if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low)]


def problems(doc_bytes: bytes, tables_text: str, blocks: dict, has_hold: bool) -> list:
    """Every way in which the document differs from what the generators and the tests of stage 4B pin; an empty list = in order."""
    out = []
    why = TD.planner_problem(doc_bytes)
    if why:
        out.append(why)
    sec = sections(doc_bytes)
    if sec["s2"] is None or len(sec["s2"]) != SECTION2_BYTES or hashlib.sha256(sec["s2"]).hexdigest() != SECTION2_SHA256:
        out.append("section 2 is not the committed text any more (length or sha256 differ)")
    text = doc_bytes.decode("utf-8")
    rest = sec["rest"].decode("utf-8")
    if blocks.keys() != FB.parse_blocks(tables_text).keys() or any(blocks[k] not in tables_text for k in blocks):
        out.append("TABLES_THIN.md is not the set of blocks regenerated from the files")
    if tables_text != tables_md(blocks):
        out.append("TABLES_THIN.md differs from the regenerated text")
    in_doc = FB.parse_blocks(text)
    if set(in_doc) != set(blocks):
        out.append(f"the blocks of the document differ from the generated ones: only in the document {sorted(set(in_doc) - set(blocks))}, only generated {sorted(set(blocks) - set(in_doc))}")
    out += [f"block {k} of the document is not the generated block" for k in blocks if k in in_doc and in_doc[k] != blocks[k]]
    if RESULT_BLOCK not in in_doc:
        out.append(f"the document has no block {RESULT_BLOCK}")
    wanted = ["## 0. Declaration", "## 1. The prior table", "## 2. Readings fixed before the numbers"] + list(HEADS_RESULTS) + (list(HEADS_HOLD) if has_hold else [])
    hs = headings(text)
    got = [next((h for h in hs if h.startswith(w)), None) for w in wanted]
    if None in got or [text.index(g) for g in got if g] != sorted(text.index(g) for g in got if g):
        out.append(f"the headings of the layout {wanted} are not all present in order")
    if not has_hold and any(h.startswith(w) for h in hs for w in HEADS_HOLD):
        out.append("the document has sections of the HOLD stage but hold4.json does not exist")
    nums = prose_numbers(rest)
    if nums:
        out.append(f"hand-written text of sections 3 onward holds numbers: {nums[:12]}")
    bad = word_hits(rest, FORBIDDEN_WORDS)
    if bad:
        out.append(f"forbidden words in sections 3 onward: {bad}")
    k = rest.find("\n## 5. ")
    decision_part = rest if k < 0 else rest[:k]
    bad = word_hits(decision_part, EXPLAINING_WORDS)
    if bad:
        out.append(f"explaining words in the decision record (sections 3 and 4): {bad}")
    return out


def stage_doc(thin: Path = THIN, doc: Path = DOC) -> None:
    tables = FB.parse_blocks(Path(Path(thin) / TABLES_NAME).read_text())
    b = Path(doc).read_bytes()
    before = sections(b)
    new = FB.paste_blocks(b.decode("utf-8"), tables).encode("utf-8")
    after = sections(new)
    if any(before[k] != after[k] for k in ("planner", "s1", "s2")):
        raise ValueError("pasting the blocks changed the planner's part, section 1 or section 2")
    missing = [k for k, v in tables.items() if v.encode("utf-8") not in new]
    if missing:
        raise ValueError(f"blocks of {TABLES_NAME} that the document has no region for: {missing}")
    Path(doc).write_bytes(new)


def history_repo() -> Path:
    """The repository whose history the generators read: the committed files are reached through links in a test copy, so the path is resolved."""
    return Path(TD.T.THIN).resolve().parents[2]


def check(thin: Path = THIN, doc: Path = DOC) -> tuple:
    thin = Path(thin)
    blocks = build_blocks(thin)
    tables_text = (thin / TABLES_NAME).read_text()
    probs = problems(Path(doc).read_bytes(), tables_text, blocks, (thin / "hold4.json").exists())
    ok1, msg1 = TD.check(Path(doc), repo=history_repo())
    if not ok1:
        probs.append("section 1: " + msg1)
    if probs:
        return False, "; ".join(probs)
    return True, f"the document equals the {len(blocks)} blocks regenerated from the files of {thin.name}/ and TABLES_THIN.md; the planner's part, section 1 and section 2 are intact; the hand-written text holds no number"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("stage", choices=("tables", "doc", "check"))
    ap.add_argument("--thin", type=Path, default=THIN)
    ap.add_argument("--doc", type=Path, default=DOC)
    a = ap.parse_args(argv)
    if a.stage == "tables":
        blocks = stage_tables(a.thin)
        print(f"{TABLES_NAME} written: {len(blocks)} blocks")
        return 0
    if a.stage == "doc":
        stage_doc(a.thin, a.doc)
        print(f"blocks pasted into {a.doc}")
        return 0
    ok, msg = check(a.thin, a.doc)
    print(("OK: " if ok else "MISMATCH: ") + msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
