"""voldial_test_numcheck: check section 5 of docs/VOL_DIAL.md (the TEST scoring of the frozen arms, A7) against the committed files of the TEST event (track MAIN/voldial).

    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_numcheck --doc docs/VOL_DIAL.md --out results/voldial/test/numcheck_section5.json

It parses the WRITTEN document (not the generator `tools.voldial_test_section5`) and checks four things:

1. Marked blocks.  A table or list that follows a marker line `<!-- numcheck KIND key=value ... -->` is checked cell by cell and position by position against the file the marker names, with the rows looked up by their own
   keys (arm, comparison, category, rank): every number must equal the file's value rounded to the number of decimals written (a tie matches both neighbours; a number written with a sign must carry the file value's sign; a count must be exact),
   labels and verdict words must equal the file's strings.  Kinds: `arms` (arms.csv style: per-sensor rows of a scored context), `comparisons`, `devtest` (DEV and TEST file side by side), `gates` (gates_before_scoring.json),
   `statements` (the scorer's printed statements: exact lines of report.md and the numbers and verdicts of statements.json), `verbatim` (every line must be a line of the named file), `posthoc_categories`, `posthoc_top`.
   A table without a marker is reported and fails the check.
2. The prose (everything that is not a marked block): `tools.voldial_r2a_numcheck.Checker` (the model tool, reused unchanged): every decimal must be a cell of a file named in its paragraph or on the `Sources:` line of its
   subsection, within rounding; an interval `x [lo, hi]` must be the point and the two ends of ONE row; a named file must exist.  The only change is that the (diff, lo, hi) columns of `comparisons.csv` are known as an interval triple.
   Declared values that are not results (`--allow`, default 0.1: the target of A7 item 5) are listed in the output.
3. Claims about counts and structure: each claim computes its value from the files (pandas / json / git), compares it with the value the text states, and requires that the quoted text is in the section.
4. Completeness: every table of the section has a marker; every file named in the prose or by a marker exists.
5. Counts in words: every phrase "N items in N scenes and N categories" (and its short forms) must be a context of the arms files, and the caption of a table with a fixed context must state that context's counts.

Writes the full result as JSON (`--out`), prints a short summary, exit 1 if anything fails.  The wording warnings of the model tool (a sentence with better / worse and no interval that excludes 0) are listed, not failures.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from tools import voldial_r2a_numcheck as R

# the model tool knows the (point, lo, hi) column triples of its own tables; comparisons.csv names them diff / lo / hi
_orig_triples = R.interval_triples


def _triples(cols):
    out = _orig_triples(cols)
    if {"diff", "lo", "hi"} <= set(cols):
        out.append(("diff", "lo", "hi"))
    return out


R.interval_triples = _triples

DEC_RE = re.compile(r"(?<![\w.])([+\-])?(\d+\.\d+)(?![\w.])")


def tok_ok(sg: str, txt: str, x, signed: bool) -> bool:
    """One written number against the file's value: a count must be exact; a decimal equals the value rounded to the decimals written (a tie matches both neighbours); a written sign must be the value's sign; in a signed column a sign must be written."""
    if isinstance(x, (int, np.integer)) and not isinstance(x, bool):
        return "." not in txt and int(txt) == int(x) and not sg
    d = len(txt.split(".")[1]) if "." in txt else 0
    half = 0.5 * 10 ** (-d) + 1e-9
    v = float(txt)
    if sg:
        return abs(float(x) - (-v if sg == "-" else v)) <= half
    return (not signed) and abs(abs(float(x)) - v) <= half


MARK_RE = re.compile(r"^<!--\s*numcheck\s+(\w+)\s*(.*?)\s*-->\s*$")
NUM_RE = re.compile(r"(?<![\w.])([+\-])?(\d+(?:\.\d+)?)(?![\w.])")
POPS = {"all items": "all", "20 mL and above": "ge20"}
SELF_REF = "results/voldial/test/numcheck_section5.json"
DECLARED = "target of 0.1"
ARM_COLS = ["arm", "label", "items / categories", "score [95 %]", "median ip [95 %]", "median v3b [95 %]", "signed ip / v3b", "p90 ip / v3b", "mean ip / v3b", "G1", "G2 viol."]


class Block:
    def __init__(self, kind: str, params: dict, line: int, body: list[str]):
        self.kind, self.params, self.line, self.body = kind, params, line, body
        self.n = 0
        self.rows = 0
        self.errors: list[str] = []

    def cmp(self, cell: str, expected: list, where: str, signed: bool = False) -> None:
        """The numbers of `cell`, in order, against `expected` (ints must match exactly; decimals within the rounding of the written number; signed columns must carry the sign)."""
        toks = [(m.group(1) or "", m.group(2)) for m in NUM_RE.finditer(cell)]
        if len(toks) != len(expected):
            self.errors.append(f"{where}: {len(toks)} numbers in '{cell}', expected {len(expected)}")
            return
        for (sg, txt), x in zip(toks, expected):
            self.n += 1
            ok = tok_ok(sg, txt, x, signed)
            if not ok:
                self.errors.append(f"{where}: '{sg}{txt}' against {x!r} in '{cell}'")

    def eq(self, cell: str, expected: str, where: str) -> None:
        self.n += 1
        if cell != expected:
            self.errors.append(f"{where}: '{cell}' against '{expected}'")


def parse_table(body: list[str]) -> tuple[list[str], list[list[str]]]:
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in body if ln.lstrip().startswith("|")]
    if len(rows) < 3 or not all(re.fullmatch(r":?-{3,}:?", c) for c in rows[1]):
        raise ValueError("not a markdown table")
    return rows[0], rows[2:]


def need(head: list[str], cols: list[str], b: Block) -> bool:
    miss = [c for c in cols if c not in head]
    if miss:
        b.errors.append(f"missing columns {miss} in {head}")
    return not miss


def ctx_of(r: dict, p: dict) -> tuple[str, str, str]:
    rung = r.get("rung", p.get("rung"))
    cap = r.get("capture", p.get("capture"))
    pop = POPS[r["population"]] if "population" in r else p.get("pop")
    return rung, cap, pop


def sel(df: pd.DataFrame, masks: str, rung: str, cap: str, pop: str) -> pd.DataFrame:
    return df[(df.masks == masks) & (df.rung == rung) & (df.capture == cap) & (df["pop"] == pop)]


def arm_pair(df: pd.DataFrame, masks, rung, cap, pop, arm, b: Block, where: str):
    q = sel(df, masks, rung, cap, pop)
    q = q[q.arm == arm]
    if len(q) != 2 or set(q.sensor) != {"ip", "v3b"}:
        b.errors.append(f"{where}: {len(q)} rows for {masks}/{rung}/{cap}/{pop}/{arm}")
        return None, None
    return q[q.sensor == "ip"].iloc[0], q[q.sensor == "v3b"].iloc[0]


def k_arms(b: Block, root: Path) -> None:
    A = pd.read_csv(root / b.params["file"])
    head, rows = parse_table(b.body)
    if not need(head, ARM_COLS, b):
        return
    for row in rows:
        r = dict(zip(head, row))
        rung, cap, pop = ctx_of(r, b.params)
        where = f"{b.params['masks']}/{rung}/{cap}/{pop}/{r['arm']}"
        ip, v3 = arm_pair(A, b.params["masks"], rung, cap, pop, r["arm"], b, where)
        if ip is None:
            continue
        b.rows += 1
        b.eq(r["label"], str(ip.label).replace("|", "/"), where + " label")
        b.cmp(r["items / categories"], [int(ip.n), int(ip.n_categories)], where + " items/categories")
        b.cmp(r["score [95 %]"], [ip.score, ip.score_lo, ip.score_hi], where + " score")
        if abs(ip.score - v3.score) > 1e-12 or abs(ip.score_lo - v3.score_lo) > 1e-12 or abs(ip.score_hi - v3.score_hi) > 1e-12:
            b.errors.append(f"{where}: the score differs between the two sensor rows of the file")
        b.cmp(r["median ip [95 %]"], [ip.median_ape, ip.median_ape_lo, ip.median_ape_hi], where + " median ip")
        b.cmp(r["median v3b [95 %]"], [v3.median_ape, v3.median_ape_lo, v3.median_ape_hi], where + " median v3b")
        b.cmp(r["signed ip / v3b"], [ip.signed_median, v3.signed_median], where + " signed", signed=True)
        b.cmp(r["p90 ip / v3b"], [ip.p90_ape, v3.p90_ape], where + " p90")
        b.cmp(r["mean ip / v3b"], [ip.mean_ape, v3.mean_ape], where + " mean")
        b.eq(r["G1"], "yes" if bool(ip.g1) else "no", where + " G1")
        b.cmp(r["G2 viol."], [int(ip.g2_violations)], where + " G2")


def k_comparisons(b: Block, root: Path) -> None:
    C = pd.read_csv(root / b.params["file"])
    head, rows = parse_table(b.body)
    if not need(head, ["items / categories", "comparison", "difference of scores [95 %]", "ip median difference [95 %]", "v3b median difference [95 %]"], b):
        return
    A = pd.read_csv(root / b.params["arms"])
    for row in rows:
        r = dict(zip(head, row))
        rung, cap, pop = ctx_of(r, b.params)
        name = re.sub(r"\s*\(primary\)\s*$", "", r["comparison"]).replace(" ", "")
        where = f"{b.params['masks']}/{rung}/{cap}/{pop}/{name}"
        q = sel(C, b.params["masks"], rung, cap, pop)
        q = q[q.name == name]
        if len(q) != 1:
            b.errors.append(f"{where}: {len(q)} rows")
            continue
        c = q.iloc[0]
        b.rows += 1
        nc = sel(A, b.params["masks"], rung, cap, pop)[["n", "n_categories"]].drop_duplicates()
        if len(nc) != 1:
            b.errors.append(f"{where}: n / n_categories not unique in arms.csv for this context")
        else:
            b.cmp(r["items / categories"], [int(nc.iloc[0].n), int(nc.iloc[0].n_categories)], where + " items/categories")
        b.eq("(primary)" in r["comparison"], bool(c.primary), where + " primary flag")
        cell = r["difference of scores [95 %]"]
        b.eq(cell.endswith("*"), bool(c.hi < 0 or c.lo > 0), where + " star (interval excludes 0)")
        b.cmp(cell.rstrip("*"), [c["diff"], c.lo, c.hi], where + " diff", signed=True)
        b.cmp(r["ip median difference [95 %]"], [c.diff_ip, c.diff_ip_lo, c.diff_ip_hi], where + " ip", signed=True)
        b.cmp(r["v3b median difference [95 %]"], [c.diff_v3b, c.diff_v3b_lo, c.diff_v3b_hi], where + " v3b", signed=True)


def k_devtest(b: Block, root: Path) -> None:
    D, T = pd.read_csv(root / b.params["dev"]), pd.read_csv(root / b.params["test"])
    head, rows = parse_table(b.body)
    if not need(head, ["capture", "arm", "DEV basis", "DEV items / categories", "DEV score [95 %]", "DEV signed ip / v3b", "TEST items / categories", "TEST score [95 %]", "TEST signed ip / v3b"], b):
        return
    for row in rows:
        r = dict(zip(head, row))
        where = f"{b.params['masks']}/{b.params['rung']}/{r['capture']}/{b.params['pop']}/{r['arm']}"
        b.eq(r["DEV basis"], "in-sample" if r["arm"] in ("C1", "C4", "C5", "RO_BL075") else "fixed", where + " DEV basis (A7 items 2 and 4: the rule picks are in-sample)")
        for tag, df in (("DEV", D), ("TEST", T)):
            ip, v3 = arm_pair(df, b.params["masks"], b.params["rung"], r["capture"], b.params["pop"], r["arm"], b, f"{where} {tag}")
            if ip is None:
                continue
            b.cmp(r[f"{tag} items / categories"], [int(ip.n), int(ip.n_categories)], f"{where} {tag} items/categories")
            b.cmp(r[f"{tag} score [95 %]"], [ip.score, ip.score_lo, ip.score_hi], f"{where} {tag} score")
            b.cmp(r[f"{tag} signed ip / v3b"], [ip.signed_median, v3.signed_median], f"{where} {tag} signed", signed=True)
        b.rows += 1


GATE_INTS = {"cells in the lists (`inputs_check.json`)": ["cells_in_inputs_check"], "cell JSONs collected (rows of `_scenes.csv`)": ["scenes_csv_rows"], "scenes": ["scenes", "scenes_in_inputs_check"],
             "categories": ["categories_in_inputs_check"], "cells in every scene": ["cells_per_scene_min", "cells_per_scene_max"], "cell tags (groups of cells)": ["celltags", "group_cells"],
             "error cells": ["n_error_cells"], "missing cells": ["missing_cells"], "error groups": ["error_groups"], "TEST rows dropped by the collector": ["test_rows_dropped"],
             "unjoined scenes": ["unjoined_scenes"], "rows with a split mismatch": ["split_mismatch_rows"], "item rows collected": ["n_items_collected"], "item rows scored": ["n_items_scored"]}
GATE_STRS = {"code commit in every cell": "commit_values", "harness in every cell": "harness_values", "knob set in every cell": "knob_values", "fingerprint_ok in every cell": "fingerprint_ok_values",
             "frozen_sha256 in every cell (first 12 characters)": "frozen_sha256_values"}


def k_gates(b: Block, root: Path) -> None:
    G = json.loads((root / b.params["file"]).read_text())["batches"]
    head, rows = parse_table(b.body)
    if not need(head, ["gate", "tst_gt (GT masks)", "tst_sam (the chain's masks)"], b):
        return
    cols = {"tst_gt": "tst_gt (GT masks)", "tst_sam": "tst_sam (the chain's masks)"}
    for row in rows:
        r = dict(zip(head, row))
        g = r["gate"]
        b.rows += 1
        for batch, col in cols.items():
            if g in GATE_INTS:
                vals = {G[batch][k] for k in GATE_INTS[g]}
                if len(vals) != 1:
                    b.errors.append(f"{g} {batch}: the file's keys disagree {vals}")
                    continue
                b.cmp(r[col], [int(vals.pop())], f"{g} {batch}")
            elif g in GATE_STRS:
                vs = G[batch][GATE_STRS[g]]
                exp = vs[0][:12] if g.startswith("frozen_sha256") else vs[0]
                if len(vs) != 1:
                    b.errors.append(f"{g} {batch}: more than one value {vs}")
                b.eq(r[col], exp, f"{g} {batch}")
            else:
                b.errors.append(f"unknown gate row '{g}'")
    unknown = [g for g in (dict(zip(head, row))["gate"] for row in rows) if g not in GATE_INTS and g not in GATE_STRS]
    if unknown:
        b.errors.append(f"rows without a rule: {unknown}")


STMT_A = re.compile(r"^\* \(a\) C1, (gt|sam) masks \((.*?)\), population (all|ge20): score ([\d.]+), upper end ([\d.]+), signed median ([+\-][\d.]+) / ([+\-][\d.]+): \*\*(.*?)\*\*$")
STMT_B = re.compile(r"^\* \(b\) C1 against the shipped gate, (gt|sam) masks, population (all|ge20)( \(the primary statement\))?: C1 - R0 = ([+\-][\d.]+) \[([+\-][\d.]+), ([+\-][\d.]+)\]: \*\*(.*?)\*\*$")
STMT_C = re.compile(r"^\* \(c\) C1 against C2, (gt|sam) masks, population (all|ge20): C1 - C2 = ([+\-][\d.]+) \[([+\-][\d.]+), ([+\-][\d.]+)\]: \*\*(.*?)\*\*$")


def k_statements(b: Block, root: Path) -> None:
    S = json.loads((root / b.params["json"]).read_text())
    report = {ln.strip() for ln in (root / b.params["file"]).read_text().splitlines()}
    seen = set()
    for ln in b.body:
        b.rows += 1
        if ln.strip() not in report:
            b.errors.append(f"line is not a line of {b.params['file']}: {ln[:90]}")
        m = STMT_A.match(ln) or STMT_B.match(ln) or STMT_C.match(ln)
        if not m:
            b.errors.append(f"unparsed statement line: {ln[:90]}")
            continue
        letter = ln[3]
        masks, pop = m.group(1), (m.group(3) if letter == "a" else m.group(2))
        recs = [s for s in S if s["statement"] == letter and s["masks"] == masks and s["pop"] == pop]
        if len(recs) != 1:
            b.errors.append(f"{len(recs)} records in statements.json for ({letter}) {masks} {pop}")
            continue
        s = recs[0]
        seen.add((letter, masks, pop))
        where = f"({letter}) {masks} {pop}"
        if letter == "a":
            b.cmp(f"{m.group(4)} {m.group(5)} {m.group(6)} {m.group(7)}", [s["score"], s["score_hi"], s["signed_median"]["ip"], s["signed_median"]["v3b"]], where, signed=False)
            b.eq(m.group(8), s["verdict"], where + " verdict")
            b.eq(m.group(2), s["label"], where + " label")
        else:
            i0 = 4 if letter == "b" else 3
            b.cmp(f"{m.group(i0)} [{m.group(i0 + 1)}, {m.group(i0 + 2)}]", [s["diff"], s["lo"], s["hi"]], where, signed=True)
            b.eq(m.group(i0 + 3), s["verdict"], where + " verdict")
            if letter == "b":
                b.eq(bool(m.group(3)), bool(s["primary"]), where + " primary flag")
    if len(seen) != len(S):
        b.errors.append(f"{len(seen)} of {len(S)} records of statements.json are in the list")


def k_verbatim(b: Block, root: Path) -> None:
    lines = {ln.strip() for ln in (root / b.params["file"]).read_text().splitlines()}
    for ln in b.body:
        b.rows += 1
        b.n += 1
        if ln.strip() not in lines:
            b.errors.append(f"line is not a line of {b.params['file']}: {ln[:100]}")


def k_posthoc_categories(b: Block, root: Path) -> None:
    P = pd.read_csv(root / b.params["file"]).set_index("category")
    head, rows = parse_table(b.body)
    if not need(head, ["category", "items"] + [f"{a} median APE ip / v3b" for a in ("C1", "C2", "R0")] + [f"{a} signed median ip / v3b" for a in ("C1", "C2", "R0")], b):
        return
    cats = set()
    for row in rows:
        r = dict(zip(head, row))
        c = r["category"]
        cats.add(c)
        if c not in P.index:
            b.errors.append(f"category {c} not in the file")
            continue
        p = P.loc[c]
        b.rows += 1
        b.cmp(r["items"], [int(p.n_items)], f"{c} items")
        for a in ("c1", "c2", "r0"):
            b.cmp(r[f"{a.upper()} median APE ip / v3b"], [p[f"{a}_median_ape_ip"], p[f"{a}_median_ape_v3b"]], f"{c} {a} median")
            b.cmp(r[f"{a.upper()} signed median ip / v3b"], [p[f"{a}_signed_median_ip"], p[f"{a}_signed_median_v3b"]], f"{c} {a} signed", signed=True)
    if cats != set(P.index):
        b.errors.append(f"categories of the table {sorted(cats)} differ from the file's {sorted(P.index)}")


def k_posthoc_top(b: Block, root: Path) -> None:
    P = pd.read_csv(root / b.params["file"])
    P = P[P.ranking == b.params["ranking"]].set_index("rank")
    head, rows = parse_table(b.body)
    if not need(head, ["rank", "scene", "object", "category", "true volume (mL)", "C1 APE ip / v3b", "C1 signed ip / v3b", "C1 absolute error (mL) ip / v3b", "C2 APE ip / v3b", "R0 APE ip / v3b"], b):
        return
    for row in rows:
        r = dict(zip(head, row))
        k = int(r["rank"])
        if k not in P.index:
            b.errors.append(f"rank {k} not in the file")
            continue
        p = P.loc[k]
        b.rows += 1
        b.cmp(r["rank"], [k], f"rank {k}")
        for col, key in (("scene", "scene"), ("object", "object"), ("category", "category")):
            b.eq(r[col], str(p[key]), f"rank {k} {col}")
        b.cmp(r["true volume (mL)"], [p.true_vol_ml], f"rank {k} true volume")
        b.cmp(r["C1 APE ip / v3b"], [p.c1_ape_ip, p.c1_ape_v3b], f"rank {k} C1 APE")
        b.cmp(r["C1 signed ip / v3b"], [p.c1_signed_ip, p.c1_signed_v3b], f"rank {k} C1 signed", signed=True)
        b.cmp(r["C1 absolute error (mL) ip / v3b"], [p.c1_abs_error_ml_ip, p.c1_abs_error_ml_v3b], f"rank {k} C1 abs error")
        b.cmp(r["C2 APE ip / v3b"], [p.c2_ape_ip, p.c2_ape_v3b], f"rank {k} C2 APE")
        b.cmp(r["R0 APE ip / v3b"], [p.r0_ape_ip, p.r0_ape_v3b], f"rank {k} R0 APE")
    if len(rows) != len(P):
        b.errors.append(f"{len(rows)} rows in the table, {len(P)} in the file for this ranking")


KINDS = {"arms": k_arms, "comparisons": k_comparisons, "devtest": k_devtest, "gates": k_gates, "statements": k_statements, "verbatim": k_verbatim,
         "posthoc_categories": k_posthoc_categories, "posthoc_top": k_posthoc_top}


# ----------------------------------------------------------------------------------------------------------- the document
def section_lines(text: str) -> tuple[list[str], int]:
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if re.match(r"## 5\. ", ln))
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"## ", lines[i])), len(lines))
    return lines[start:end], start


def find_blocks(lines: list[str]) -> tuple[list[Block], set[int]]:
    blocks, consumed, i = [], set(), 0
    while i < len(lines):
        m = MARK_RE.match(lines[i])
        if not m:
            i += 1
            continue
        params = dict(p.split("=", 1) for p in m.group(2).split())
        j, body = i + 1, []
        while j < len(lines) and lines[j].strip():
            body.append(lines[j])
            j += 1
        blocks.append(Block(m.group(1), params, i + 1, body))
        consumed.update(range(i, j))
        i = j
    return blocks, consumed


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("`", ""))


# ----------------------------------------------------------------------------------------------------------- count phrases
CNT = (("items_scenes_categories", re.compile(r"(\d+) items in (\d+) scenes and (\d+) categories")), ("items_categories", re.compile(r"(\d+) items in (\d+) categories")),
       ("items_categories", re.compile(r"(\d+) items, (\d+) categories")), ("scenes_categories", re.compile(r"(\d+) scenes, (\d+) categories")))


def count_checks(lines: list[str], consumed: set[int], blocks: list[Block], root: Path) -> dict:
    """Every phrase 'N items in N scenes and N categories' (and its short forms) of the prose must be a context of arms.csv, dev_frozen_arms/arms.csv or dev_added/arms.csv; the caption of a table with a fixed context must state that context's counts."""
    ctxs = set()
    A = {}
    for f in ("results/voldial/test/arms.csv", "results/voldial/test/dev_frozen_arms/arms.csv", "results/voldial/test/dev_added/arms.csv"):
        df = pd.read_csv(root / f)
        A[f] = df
        ctxs |= {tuple(int(x) for x in t) for t in df[["n", "n_scenes", "n_categories"]].drop_duplicates().values}
    ok = {"items_scenes_categories": ctxs, "items_categories": {(t[0], t[2]) for t in ctxs}, "scenes_categories": {(t[1], t[2]) for t in ctxs}}
    errs, n = [], 0
    for i, ln in enumerate(lines):
        if i in consumed:
            continue
        for kind, rx in CNT:
            for m in rx.finditer(ln):
                n += 1
                if tuple(int(x) for x in m.groups()) not in ok[kind]:
                    errs.append(f"line {i + 1}: '{m.group(0)}' is not a context of the files")
    for b in blocks:
        if b.kind != "arms" or not all(k in b.params for k in ("rung", "capture", "pop")):
            continue
        f = b.params["file"]
        if f not in A:
            A[f] = pd.read_csv(root / f)
        q = sel(A[f], b.params["masks"], b.params["rung"], b.params["capture"], b.params["pop"]).iloc[0]
        j = b.line - 2
        while j >= 0 and not lines[j].strip():
            j -= 1
        cap = lines[j] if j >= 0 else ""
        n += 1
        m1, m2 = CNT[0][1].search(cap), CNT[1][1].search(cap)
        want1, want2 = (int(q.n), int(q.n_scenes), int(q.n_categories)), (int(q.n), int(q.n_categories))
        if m1:
            if tuple(int(x) for x in m1.groups()) != want1:
                errs.append(f"caption of the table at line {b.line}: {m1.group(0)} against {want1}")
        elif m2:
            if tuple(int(x) for x in m2.groups()) != want2:
                errs.append(f"caption of the table at line {b.line}: {m2.group(0)} against {want2}")
        else:
            errs.append(f"caption of the table at line {b.line} states no counts: {cap[:80]}")
    return {"checked": n, "errors": errs}


# ----------------------------------------------------------------------------------------------------------- claims
def claims(root: Path, section: str) -> dict:
    d = root / "results/voldial/test"
    A, C = pd.read_csv(d / "arms.csv"), pd.read_csv(d / "comparisons.csv")
    DEV, ADD = pd.read_csv(d / "dev_frozen_arms/arms.csv"), pd.read_csv(d / "dev_added/arms.csv")
    PI, CM = pd.read_csv(d / "per_item.csv"), pd.read_csv(d / "posthoc_category_medians.csv")
    TOP = pd.read_csv(d / "posthoc_c1_largest_errors.csv")
    ctx, meta, gates, ident, exc = (json.loads((d / f).read_text()) for f in ("contexts.json", "meta.json", "gates_before_scoring.json", "identity_dev.json", "export_check.json"))
    stm = json.loads((d / "statements.json").read_text())

    def one(df, masks, rung, cap, pop, arm="C1", sensor="ip"):
        return sel(df, masks, rung, cap, pop).query("arm == @arm and sensor == @sensor").iloc[0]

    def triple(r):
        return [int(r.n), int(r.n_scenes), int(r.n_categories)]

    out: list[dict] = []

    def same(a, b) -> bool:
        if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
            return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
        if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
            return isinstance(a, (bool, np.bool_)) and isinstance(b, (bool, np.bool_)) and bool(a) == bool(b)
        if isinstance(a, (int, float, np.integer, np.floating)) and isinstance(b, (int, float, np.integer, np.floating)):
            return abs(float(a) - float(b)) <= 1e-9
        return a == b

    def plain(v):
        if isinstance(v, (list, tuple)):
            return [plain(x) for x in v]
        return v.item() if isinstance(v, np.generic) else v

    def claim(cid: str, doc: str, value, expected) -> None:
        ok_doc = norm(doc) in norm(section)
        out.append({"id": cid, "doc": doc, "value": plain(value), "expected": expected, "doc_text_present": ok_doc, "ok": bool(ok_doc and same(value, expected))})

    def dclaim(cid: str, snippet: str, expected: list, signed: bool) -> None:
        """The decimals of a prose snippet, in order, against the values of the named context in the files (the model tool only asks that a number is some cell of a named file, and an interval some row's triple)."""
        toks = [(m.group(1) or "", m.group(2)) for m in DEC_RE.finditer(snippet)]
        ok_doc = norm(snippet) in norm(section)
        ok_val = len(toks) == len(expected) and all(tok_ok(sg, txt, x, signed) for (sg, txt), x in zip(toks, expected))
        out.append({"id": cid, "doc": snippet, "value": [sg + t for sg, t in toks], "expected": [round(float(x), 4) for x in expected], "doc_text_present": ok_doc, "ok": bool(ok_doc and ok_val)})

    def score3(df, masks, pop, arm, cap="T0", rung="B"):
        r = one(df, masks, rung, cap, pop, arm)
        return [r.score, r.score_lo, r.score_hi]

    def diff3(masks, pop, name, rung="B"):
        r = C[(C.masks == masks) & (C.rung == rung) & (C.capture == "T0") & (C["pop"] == pop) & (C.name == name)].iloc[0]
        return [r["diff"], r.lo, r.hi]

    def sgn2(df, masks, pop, arm, cap="T0", rung="B"):
        return [one(df, masks, rung, cap, pop, arm, s).signed_median for s in ("ip", "v3b")]

    def sgn3(df, masks, pop, arm, sensor, cap="T0", rung="B"):
        r = one(df, masks, rung, cap, pop, arm, sensor)
        return [r.signed_median, r.signed_median_lo, r.signed_median_hi]

    RA = pd.read_csv(root / "results/voldial/round2a/tables/ranked_all.csv")
    ra = RA[(RA.masks == "gt") & (RA.context == "T0") & (RA["pop"] == "all") & (RA.config == "blend|w0.75")]
    assert len(ra) == 1, "ranked_all.csv: the row of C1 is not unique"
    ra = ra.iloc[0]
    loco3, ins3 = [ra.loco_score, ra.loco_lo, ra.loco_hi], [ra.insample_score, ra.insample_lo, ra.insample_hi]

    dclaim("prose_c1_scores", "the score of C1 is 10.2 [6.7, 20.3] over all 28 items in 11 categories and 7.5 [6.7, 17.9] for 20 mL and above (24 items in 10 categories) (`arms.csv`); with the chain's masks 9.3 [7.1, 19.6] and 8.0 [7.0, 18.9]",
           score3(A, "gt", "all", "C1") + score3(A, "gt", "ge20", "C1") + score3(A, "sam", "all", "C1") + score3(A, "sam", "ge20", "C1"), False)
    dclaim("prose_r0_scores", "The shipped gate R0 scores 17.1 [8.9, 30.1] and 16.6 [7.4, 25.8] with GT masks, 16.0 [8.3, 30.9] and 15.6 [7.9, 27.7] with the chain's masks",
           score3(A, "gt", "all", "R0") + score3(A, "gt", "ge20", "R0") + score3(A, "sam", "all", "R0") + score3(A, "sam", "ge20", "R0"), False)
    dclaim("prose_c1_signed_gt_all", "(+10.2 [-4.3, +20.3] and +6.1 [-6.7, +13.0] over all items", sgn3(A, "gt", "all", "C1", "ip") + sgn3(A, "gt", "all", "C1", "v3b"), True)
    dclaim("prose_r0_signed_ip", "The iphone_v2 signed median of R0 over all items is +17.1 [8.9, 30.1]", sgn3(A, "gt", "all", "R0", "ip"), False)
    dclaim("prose_c1_r0_gt", "with GT masks the interval of C1 - R0 includes 0, for all items (28 items in 11 categories: -6.8 [-10.3, +0.1]) and for 20 mL and above (24 items in 10 categories: -9.1 [-10.3, +1.0]), "
           "so statement (b) is not made on TEST with GT masks (the scorer prints \"does not hold\"); the upper end for all items is +0.066", diff3("gt", "all", "C1-R0") + diff3("gt", "ge20", "C1-R0") + [diff3("gt", "all", "C1-R0")[2]], True)
    dclaim("prose_c1_r0_sam", "With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1]) and includes 0 for 20 mL and above (-7.6 [-10.2, +1.1])", diff3("sam", "all", "C1-R0") + diff3("sam", "ge20", "C1-R0"), True)
    dclaim("prose_c1_r0_sam_upper_end", "(28 items in 11 categories: -6.7 [-10.3, -0.1]; the upper end is -0.146 in `comparisons.csv`)", diff3("sam", "all", "C1-R0") + [diff3("sam", "all", "C1-R0")[2]], True)
    dclaim("prose_c1_r0_gt_upper_end", "(rung B, all items, 28 items in 11 categories: the upper end is +0.066)", [diff3("gt", "all", "C1-R0")[2]], True)
    dclaim("prose_c1_c2_gt_all", "C1 - C2 = +0.2 [-3.4, +3.7] with GT masks over all items", diff3("gt", "all", "C1-C2"), True)
    dclaim("prose_test_dev_c1", "the score of C1 is 10.2 [6.7, 20.3] on TEST (28 items, 11 categories) and 7.0 [4.9, 14.8] on DEV (46 items, 21 categories), and 8.5 [5.1, 14.8] under leave-one-category-out on DEV",
           score3(A, "gt", "all", "C1") + score3(DEV, "gt", "all", "C1") + loco3, False)
    dclaim("prose_test_dev_c2_r0", "that of C2 is 10.0 [8.1, 17.3] and 7.7 [4.1, 12.1]; that of R0 is 17.1 [8.9, 30.1] and 16.1 [10.9, 22.7]",
           score3(A, "gt", "all", "C2") + score3(DEV, "gt", "all", "C2") + score3(A, "gt", "all", "R0") + score3(DEV, "gt", "all", "R0"), False)
    dclaim("prose_test_dev_ge20", "the scores of C1, C2 and R0 are 7.5 [6.7, 17.9], 9.3 [7.8, 15.3] and 16.6 [7.4, 25.8] on TEST (24 items, 10 categories) and 5.9 [4.4, 10.6], 5.9 [3.1, 11.2] and 12.9 [10.5, 19.1] on DEV (37 items, 18 categories)",
           score3(A, "gt", "ge20", "C1") + score3(A, "gt", "ge20", "C2") + score3(A, "gt", "ge20", "R0") + score3(DEV, "gt", "ge20", "C1") + score3(DEV, "gt", "ge20", "C2") + score3(DEV, "gt", "ge20", "R0"), False)
    dclaim("prose_c2_signed_all", "+8.2 [-7.3, +17.2] and +3.5 [-8.4, +14.8] on TEST and +0.7 [-2.8, +8.0] and -0.1 [-3.0, +3.4] on DEV",
           sgn3(A, "gt", "all", "C2", "ip") + sgn3(A, "gt", "all", "C2", "v3b") + sgn3(DEV, "gt", "all", "C2", "ip") + sgn3(DEV, "gt", "all", "C2", "v3b"), True)
    dclaim("prose_c2_signed_ge20", "for 20 mL and above they are +0.9 and +0.5 on TEST and +0.7 and +0.5 on DEV",
           [sgn3(A, "gt", "ge20", "C2", s)[0] for s in ("ip", "v3b")] + [sgn3(DEV, "gt", "ge20", "C2", s)[0] for s in ("ip", "v3b")], True)
    dclaim("prose_dev_loco_in_5_6", "8.5 [5.1, 14.8] and its in-sample value is 7.0 [4.9, 14.8]", loco3 + ins3, False)

    claim("test_all_28_28_11", "28 items in 28 scenes and 11 categories", triple(one(A, "gt", "B", "T0", "all")) + triple(one(A, "sam", "B", "T0", "all")), [28, 28, 11, 28, 28, 11])
    claim("test_ge20_24_24_10", "24 items in 24 scenes and 10 categories", triple(one(A, "gt", "B", "T0", "ge20")) + triple(one(A, "sam", "B", "T0", "ge20")), [24, 24, 10, 24, 24, 10])
    claim("test_28_objects_11_categories", "28 objects in the 11 TEST categories", [int(PI[PI.masks == "gt"].scene.nunique()), int(PI[PI.masks == "gt"].category.nunique())], [28, 11])
    claim("redrawn_scenes_are_test_scenes", "s998010, s998019 and s998023", [s in set(PI.scene) for s in ("s998010", "s998019", "s998023")], [True, True, True])
    claim("contexts_24_empty_0", "It printed 24 contexts and 0 empty contexts", [len(ctx["contexts"]), sum(1 for c in ctx["contexts"] if c["n_items"] == 0)], [24, 0])
    claim("no_drop_no_imputation", "`n_dropped_missing_f7` 0, `counts` empty", [sum(c["n_dropped_missing_f7"] for c in ctx["contexts"]), all(c["counts"] == {} for c in ctx["contexts"])], [0, True])
    claim("declared_target_in_statements_json", "the target of 0.1 for C1 with GT masks", [sorted({s["label"] for s in stm if s["statement"] == "a" and s["masks"] == "gt"}), section.count(DECLARED) >= 3], [["target of 0.1"], True])
    claim("export_check", "1144 values, largest absolute difference 2.1e-14, no mismatch", [exc["values_compared"], len(exc["mismatches"]), bool(exc["pass"]), exc["largest_abs_difference"] < 1e-12], [1144, 0, True, True])
    claim("bootstrap_B_seed", "B = 10 000, seed 20261206", [meta["B"], meta["seed"]], [10000, 20261206])
    claim("frozen_prefix", "sha256 starting with `216ba49195b1`", meta["frozen_sha256"].startswith("216ba49195b1"), True)
    claim("sam_rows_203_168_168", "the collector found 203 item rows in the 168 SAM-mask cells, 168 of them scored", [gates["batches"]["tst_sam"][k] for k in ("n_items_collected", "scenes_csv_rows", "n_items_scored")], [203, 168, 168])
    claim("unscored_35", "`rows_unscored_or_dropped` 35", [ctx["counts"]["rows_unscored_or_dropped"], 203 - 168], [35, 35])
    cc = ctx["counts"]["category_check"]
    claim("category_check", "672 rows, 28 scenes, 11 categories, 6 rows named food", [cc["rows"], cc["scenes"], cc["categories"], cc["rows_named_food"]], [672, 28, 11, 6])
    gu = {b: gates["batches"][b]["gate_used_by_capture"]["T0"] for b in ("tst_gt", "tst_sam")}
    claim("gate_used_all_T0_gt", "all 168 GT-mask cells", [gu["tst_gt"].get("True", 0), gu["tst_gt"].get("False", 0)], [168, 0])
    claim("gate_used_all_T0_sam", "in all 56 chain-mask cells", [gu["tst_sam"].get("True", 0), gu["tst_sam"].get("False", 0)], [56, 0])
    un = gates["batches"]["tst_sam"]["sam_unscored_rows"]
    claim("sam_unscored_are_chain_detections", "The other 35 are chain detections that match no ground-truth item (`n_gt` = 0, in 5 of the 28 scenes", [un["rows"], un["n_gt_values"], un["scenes"], un["scored_rows_with_n_gt_not_1"]], [35, [0], 5, 0])
    g1 = PI[(PI.masks == "gt") & (PI.rung == "B") & (PI.capture == "T0") & (PI.sensor == "ip")]
    small = sorted((str(r.scene), str(r.category)) for r in g1[(g1["pop"] == "all") & (g1.true_vol_ml < 20)].itertuples())
    cats_ge20 = set(g1[g1["pop"] == "ge20"].category)
    claim("four_items_below_20_mL", "the four items below 20 mL are two bell pepper items (s998013, s998014) and both shrimp items (s998062, s998063), so that population has 24 items in 10 categories and no shrimp",
          [small, "shrimp" in cats_ge20, int(one(A, "gt", "B", "T0", "ge20").n), int(one(A, "gt", "B", "T0", "ge20").n_categories)], [[("s998013", "bell pepper"), ("s998014", "bell pepper"), ("s998062", "shrimp"), ("s998063", "shrimp")], False, 24, 10])
    inc = {arm: int(((A[(A.rung == "B") & (A.capture == "T0") & (A.arm == arm)].signed_median_lo <= 0) & (A[(A.rung == "B") & (A.capture == "T0") & (A.arm == arm)].signed_median_hi >= 0)).sum()) for arm in ("C1", "C2", "R0")}
    r0 = A[(A.rung == "B") & (A.capture == "T0") & (A.arm == "R0")]
    r0x = r0[~((r0.signed_median_lo <= 0) & (r0.signed_median_hi >= 0))]
    claim("signed_median_intervals_include_0", "the intervals of the signed medians of C1 and C2 include 0 in all eight rows (four contexts, two sensors), those of R0 in four of the eight (they exclude 0 for iphone_v2 in all four contexts)",
          [inc["C1"], inc["C2"], inc["R0"], sorted(set(r0x.sensor)), len(r0x)], [8, 8, 4, ["ip"], 4])
    ipx = C[(C.diff_ip_hi < 0) | (C.diff_ip_lo > 0)]
    claim("ip_excluding_rows", "the four are C1 - R0 with GT masks (all items, and 20 mL and above), C1 - R0 with the chain's masks (all items) and C2 - R0 with GT masks (all items), all at rung B",
          sorted((str(r.masks), str(r.rung), str(r.pop), str(r.name)) for r in ipx.itertuples()), [("gt", "B", "all", "C1-R0"), ("gt", "B", "all", "C2-R0"), ("gt", "B", "ge20", "C1-R0"), ("sam", "B", "all", "C1-R0")])
    R1 = pd.read_csv(root / "results/voldial/round1/r1_items.csv", usecols=["scene", "category", "split"])
    dev46 = R1[R1.split == "DEV"]
    cnt = {c: int(dev46[dev46.category == c].scene.nunique()) for c in ("kiwi", "melons", "onion", "strawberry", "mango")}
    claim("added_dev_scenes_categories", "kiwi, melons, onion and strawberry already had two DEV scenes each among the 46", [cnt["kiwi"], cnt["melons"], cnt["onion"], cnt["strawberry"], cnt["mango"], int(dev46.scene.nunique())], [2, 2, 2, 2, 0, 46])
    X = pd.read_csv(root / "results/voldial/test/test_arm_volumes.csv", usecols=["scene", "object"]).drop_duplicates()
    M = pd.read_csv(root / "results/mf3d/mesh_exposure.tsv", sep="\t")
    J = X.merge(M, left_on="object", right_on="id", how="left")
    used = J[["in_dev21", "in_val95", "in_train150_plan", "in_sealed285"]].fillna(0).astype(int).sum(axis=1) > 0
    claim("mesh_exposure_of_test_objects", "Of the 28 TEST objects, 27 are listed in `results/mf3d/mesh_exposure.tsv` and 26 of those were used as an item in at least one of the four earlier scene sets", [len(X), int(J.id.notna().sum()), int(used.sum())], [28, 27, 26])
    frz = json.loads((root / "results/voldial/frozen.json").read_text())
    rc = [ln for ln in (d / "real_cells_arms.md").read_text().splitlines() if ln.startswith("| C") or ln.startswith("| R")]
    g3 = {ln.split("|")[1].strip(): ln.strip().strip("|").split("|")[-1].strip() for ln in rc}
    claim("g3_guard", "G3 = each of the four real cells not worse than the shipped gate by more than 2 points of APE", [frz["guards"]["G3"]["max_excess_points"]], [2.0])
    claim("g3_column", "the column `G3` reads `fail` for every arm except R0 and R1", [sorted(k for k, v in g3.items() if v == "fail"), sorted(k for k, v in g3.items() if v == "pass")], [["C1", "C2", "C3", "C4", "C5"], ["R0", "R1"]])
    t0 = PI[PI.capture == "T0"]
    claim("R0_equals_R1_at_T0", "so R0 and R1 are the same estimate there", bool((t0.v_R0 == t0.v_R1).all() and len(t0) == 416), True)
    msg = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%B", "77e7ce37"], capture_output=True, text=True).stdout
    claim("time_in_commit_message", "from 08:53:09 to 08:53:12 CST", "ran from 08:53:09 to 08:53:12 CST" in msg or "08:53:09 to 08:53:12 CST" in msg, True)
    claim("clusters_test", "11 clusters for all items, 10 for 20 mL and above", [int(one(A, "gt", "B", "T0", "all").n_categories), int(one(A, "gt", "B", "T0", "ge20").n_categories)], [11, 10])
    claim("clusters_dev", "21 or 18 clusters on DEV, 11 or 10 on TEST", [int(one(DEV, "gt", "B", "T0", "all").n_categories), int(one(DEV, "gt", "B", "T0", "ge20").n_categories)], [21, 18])
    claim("dev_46_21", "the 46 DEV scenes in 21 categories", triple(one(DEV, "gt", "B", "T0", "all")), [46, 46, 21])
    claim("dev_ge20_37_18", "37 items in 18 categories for 20 mL and above", [int(one(DEV, "gt", "B", "T0", "ge20").n), int(one(DEV, "gt", "B", "T0", "ge20").n_categories)], [37, 18])
    claim("dev_added_5_5_4_4", "5 items in 5 categories (4 items in 4 categories for 20 mL and above)", [int(one(ADD, "gt", "B", "T0", "all").n), int(one(ADD, "gt", "B", "T0", "all").n_categories), int(one(ADD, "gt", "B", "T0", "ge20").n), int(one(ADD, "gt", "B", "T0", "ge20").n_categories)], [5, 5, 4, 4])
    claim("identity_dev_28_checks_1e-14", "compares 28 of its tables with committed round tables (12 required, 16 informative) and they agree to 1e-14",
          [ident["n_checks"], ident["n_required"], ident["n_info"], bool(ident["identity_pass"]), max(c["max_abs_diff"] for c in ident["checks"]) <= 1e-14], [28, 12, 16, True, True])
    claim("comparisons_48_in_8_contexts", "`comparisons.csv` holds 48 score-difference intervals (8 contexts x 6 comparisons", [len(C), C.groupby(["masks", "rung", "capture", "pop"]).ngroups, C.groupby(["masks", "rung", "capture", "pop"]).size().nunique()], [48, 8, 1])
    ex = C[(C.hi < 0) | (C.lo > 0)]
    claim("one_interval_excludes_0", "One of the 48 intervals excludes 0: C1 - R0 with the chain's masks, rung B, all items", [len(ex)] + [ex.iloc[0][k] for k in ("masks", "rung", "pop", "name")] if len(ex) == 1 else [len(ex)], [1, "sam", "B", "all", "C1-R0"])
    claim("none_of_the_other_47", "None of the other 47 does", [len(C) - len(ex), int(((C.hi < 0) | (C.lo > 0))[C.name.isin(["C1-C2", "C3-C1", "C4-C1", "C5-C1"])].sum()), int(((C.hi < 0) | (C.lo > 0))[(C.masks == "gt") & (C.rung == "B") & (C.name == "C1-R0")].sum())], [47, 0, 0])
    claim("per_sensor_excluding_0", "4 of 48 intervals exclude 0 for iphone_v2", [int(((C.diff_ip_hi < 0) | (C.diff_ip_lo > 0)).sum()), int(((C.diff_v3b_hi < 0) | (C.diff_v3b_lo > 0)).sum())], [4, 0])
    v = [s["verdict"] for s in stm]
    claim("statement_verdict_counts", "(a) is \"not met\" in all four rows; (b) \"does not hold\" with GT masks for both populations (the primary statement) and with the chain's masks for 20 mL and above, and \"holds\" with the chain's masks for all items only; (c) is \"no statement\" in all four rows",
          [sum(1 for s in stm if s["statement"] == "a" and s["verdict"] == "not met"), sum(1 for s in stm if s["statement"] == "b" and s["verdict"].startswith("does not hold")), sum(1 for s in stm if s["statement"] == "b" and s["verdict"].startswith("holds")),
           sum(1 for s in stm if s["statement"] == "c" and s["verdict"].startswith("no statement")), len(v)], [4, 3, 1, 4, 12])
    claim("statement_b_pattern", "with GT masks for both populations (the primary statement) and with the chain's masks for 20 mL and above, and \"holds\" with the chain's masks for all items only",
          [(s["masks"], s["pop"], s["verdict"].startswith("holds")) for s in stm if s["statement"] == "b"], [("gt", "all", False), ("gt", "ge20", False), ("sam", "all", True), ("sam", "ge20", False)])
    g1 = [bool(one(A, "gt", "B", "T0", p, "C1").g1) for p in ("all", "ge20")]
    claim("C1_G1_not_met_gt", "is not met by C1 in the TEST table with GT masks", g1, [False, False])
    claim("posthoc_categories", "(11 categories; a category has one to three items", [len(CM), int(CM.n_items.min()), int(CM.n_items.max()), int(CM.n_items.sum())], [11, 1, 3, 28])
    ape, ml = TOP[TOP.ranking == "ape"], TOP[TOP.ranking == "ml"]
    claim("posthoc_no_common_item", "The two lists have no item in common", [len(ape), len(ml), len(set(ape.scene) & set(ml.scene))], [5, 5, 0])
    bell = PI[(PI.masks == "gt") & (PI.category == "bell pepper")].scene.nunique()
    claim("posthoc_bell_pepper", "Three of the five items of Table 5.9b are the three bell pepper items of the TEST set, ranks 1, 3 and 4 (true volumes 13.1, 12.7 and 21.2 mL)",
          [int(bell), [str(c) for c in ape.sort_values("rank").category], [round(float(x), 1) for x in ape.sort_values("rank").true_vol_ml.iloc[[0, 2, 3]]]],
          [3, ["bell pepper", "shrimp", "bell pepper", "bell pepper", "cabbage"], [13.1, 12.7, 21.2]])
    claim("posthoc_ml_range", "true volumes of 79.2 to 218.5 mL", [round(float(ml.true_vol_ml.min()), 1), round(float(ml.true_vol_ml.max()), 1)], [79.2, 218.5])
    return {"checked": len(out), "verified": sum(1 for c in out if c["ok"]), "failed": [c for c in out if not c["ok"]], "all": out}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, default=Path("docs/VOL_DIAL.md"))
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--base", type=Path, default=Path("results/voldial/test"))
    ap.add_argument("--allow", nargs="*", default=[], help="document numbers that are declared values and not results (listed in the output); none by default")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    text = a.doc.read_text()
    lines, start = section_lines(text)
    section = "\n".join(lines)
    blocks, consumed = find_blocks(lines)
    # 1. marked blocks
    res_blocks = []
    for b in blocks:
        fn = KINDS.get(b.kind)
        if fn is None:
            b.errors.append(f"unknown kind {b.kind}")
        elif not b.body:
            b.errors.append("marker without a block")
        else:
            try:
                fn(b, a.root)
            except Exception as e:  # noqa: BLE001
                b.errors.append(f"check stopped: {e!r}")
        res_blocks.append({"line": start + b.line, "kind": b.kind, "params": b.params, "rows": b.rows, "numbers_checked": b.n, "errors": b.errors})
    # 4. tables without a marker
    unchecked = [start + i + 1 for i, ln in enumerate(lines) if ln.lstrip().startswith("|") and i not in consumed]
    # 2. prose by the model tool: everything that is not a marked block; the checker's own output file is not yet written when it first runs
    prose = "\n".join(ln.replace(SELF_REF, "the number-check output") for i, ln in enumerate(lines) if i not in consumed)
    declared = prose.count(DECLARED)          # the target of A7 item 5 is a declared value, not a result: masked here, counted, and checked against statements.json by a claim
    prose = prose.replace(DECLARED, "target of D")
    ck = R.Checker(a.root, a.base)
    pr = ck.check_doc(prose, a.allow)
    # every file named in the prose (a `Sources:` line included) or by a marker must exist: the model tool only resolves the names of units that contain decimals
    named = []
    for ln in prose.splitlines():
        named += R.named_files(ln)
    for b in blocks:
        named += [v for k, v in b.params.items() if k in ("file", "json", "dev", "test")]
    unresolved_named = []
    for n in dict.fromkeys(named):
        r = R.resolve(n, a.root, a.base)
        if isinstance(r, str):
            unresolved_named.append(r)
    # 3. claims, and the counts of the captions and the prose
    cl = claims(a.root, section)
    cn = count_checks(lines, consumed, blocks, a.root)
    tab_n = sum(b["numbers_checked"] for b in res_blocks)
    tab_err = sum(len(b["errors"]) for b in res_blocks)
    prose_bad = pr["not_found_count"] + len(pr["units_without_source"]) + len(pr["unresolved_files"]) + len(unresolved_named)
    ok = tab_err == 0 and not unchecked and prose_bad == 0 and not cl["failed"] and not cn["errors"]
    out = {"doc": str(a.doc), "section_first_line": start + 1, "section_lines": len(lines), "ok": ok,
           "summary": {"marked_blocks": len(res_blocks), "table_rows_checked": sum(b["rows"] for b in res_blocks), "table_numbers_checked": tab_n, "table_errors": tab_err, "unmarked_table_lines": len(unchecked),
                       "prose_decimals_checked": pr["numbers_checked"], "prose_not_found": pr["not_found_count"], "prose_units_without_source": len(pr["units_without_source"]), "prose_unresolved_files": len(pr["unresolved_files"]) + len(unresolved_named), "files_named_in_section": len(set(named)),
                       "claims_checked": cl["checked"], "claims_verified": cl["verified"], "claims_failed": len(cl["failed"]), "count_phrases_checked": cn["checked"], "count_phrase_errors": len(cn["errors"]), "numbers_checked_total": tab_n + pr["numbers_checked"],
                       "wording_warnings": len(pr["wording_warnings"]), "context_warnings": len(pr["context_warnings"])},
           "declared_values_masked": {DECLARED: declared}, "unresolved_named_files": unresolved_named, "count_phrases": cn, "blocks": res_blocks, "unmarked_table_lines": unchecked, "prose": pr, "claims": cl}
    if a.out:
        a.out.write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out["summary"], indent=1))
    for b in res_blocks:
        for e in b["errors"][:6]:
            print(f"block line {b['line']} ({b['kind']}): {e}")
    for key in ("not_found", "units_without_source", "unresolved_files"):
        for x in pr.get(key, []):
            print(f"prose {key}: {x}")
    for x in unresolved_named:
        print(f"named file does not resolve: {x}")
    for x in cn["errors"]:
        print(f"count phrase: {x}")
    for key in ("triples", "pairs", "table_rows"):
        for x in pr[key]["not_found"]:
            print(f"prose {key} not found: {x}")
    for c in cl["failed"]:
        print(f"claim failed: {json.dumps(c, default=str)[:300]}")
    for x in unchecked[:5]:
        print(f"table line without a marker: {x}")
    for x in pr["wording_warnings"]:
        print(f"wording warning: {x}")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
