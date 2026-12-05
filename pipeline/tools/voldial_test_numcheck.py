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
   Declared values that are not results (`--allow`, default 0.1: the target of A7 item 5; and "tail of 0.025", the tail a 95 % interval leaves on each side, checked against the level of frozen.json) are listed in the output.
3. Claims about counts and structure: each claim computes its value from the files (pandas / json / git), compares it with the value the text states, and requires that the quoted text is in the section.
4. Completeness: every table of the section has a marker; every file named in the prose or by a marker exists.  The marked kind `indep` is Table 5.8a (the seeds and the exact probabilities of the independent check, `results/voldial/test/indep/`);
   the label "(primary)" of a comparison row is checked against statements.json (statement (b) with `primary` true: GT masks, rung B, T0), not against the column `primary` of comparisons.csv.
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
DECLARED2 = "tail of 0.025"          # the tail a 95 % interval leaves on each side, (1 - level) / 2 with the level of frozen.json: a declared value of the rule, not a result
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
    S = json.loads((root / b.params["statements"]).read_text())
    prim = {(x["masks"], x["pop"]) for x in S if x["statement"] == "b" and x.get("primary")}      # the primary statement (b) of A7 item 5: GT masks, both populations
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
        b.eq("(primary)" in r["comparison"], name == "C1-R0" and rung == "B" and cap == "T0" and (b.params["masks"], pop) in prim,
             where + " label (primary): only the rows of the primary statement (b) in statements.json (GT masks, rung B, T0), not the column `primary` of comparisons.csv")
        cell = r["difference of scores [95 %]"]
        b.eq(cell.endswith("*"), bool(c.hi < 0 or c.lo > 0), where + " star (interval excludes 0)")
        b.cmp(cell.rstrip("*"), [c["diff"], c.lo, c.hi], where + " diff", signed=True)
        b.cmp(r["ip median difference [95 %]"], [c.diff_ip, c.diff_ip_lo, c.diff_ip_hi], where + " ip", signed=True)
        b.cmp(r["v3b median difference [95 %]"], [c.diff_v3b, c.diff_v3b_lo, c.diff_v3b_hi], where + " v3b", signed=True)


INDEP_COLS = ["comparison", "masks", "population", "items / categories", "difference of scores [committed 95 %]", "20 seeds: intervals excluding 0", "200 further seeds: intervals excluding 0",
              "exact P(difference >= 0)", "exact 95 % interval (B = infinity)"]


def k_indep(b: Block, root: Path) -> None:
    """Table 5.8a: the committed interval (comparisons.csv), the seeds whose interval excludes 0 (comparisons_spread.csv and, recounted, comparisons_seeds.csv for 20 seeds; many_seeds_c1_r0.csv for 200 further seeds of C1 - R0),
    the exact probability and the exact interval (exact_comparisons.csv), items and categories (arms.csv); the table must hold the 12 rows of C1 - R0, C1 - C2 and C2 - R0 in the four contexts, once each."""
    EX, SP, SEEDS, MANY = (pd.read_csv(root / b.params[k]) for k in ("exact", "spread", "seeds", "many"))
    C, A = pd.read_csv(root / b.params["comparisons"]), pd.read_csv(root / b.params["arms"])
    head, rows = parse_table(b.body)
    if not need(head, INDEP_COLS, b):
        return
    masks_of = {"GT masks": "gt", "the chain's masks": "sam"}
    want = {(n, m, p) for n in ("C1-R0", "C1-C2", "C2-R0") for m in ("gt", "sam") for p in ("all", "ge20")}
    seen = []
    for row in rows:
        r = dict(zip(head, row))
        name, masks, pop = r["comparison"].replace(" ", ""), masks_of.get(r["masks"]), POPS.get(r["population"])
        where = f"{masks}/B/T0/{pop}/{name}"
        if (name, masks, pop) not in want:
            b.errors.append(f"{where}: not a row of the table")
            continue
        seen.append((name, masks, pop))
        c = C[(C.masks == masks) & (C.rung == "B") & (C.capture == "T0") & (C["pop"] == pop) & (C.name == name)]
        e = EX[(EX.masks == masks) & (EX.rung == "B") & (EX["pop"] == pop) & (EX.name == name)]
        q = SP[(SP.masks == masks) & (SP.rung == "B") & (SP["pop"] == pop) & (SP.name == name)]
        sd = SEEDS[(SEEDS.masks == masks) & (SEEDS.rung == "B") & (SEEDS.capture == "T0") & (SEEDS["pop"] == pop) & (SEEDS.name == name)]
        nc = sel(A, masks, "B", "T0", pop)[["n", "n_categories"]].drop_duplicates()
        if len(c) != 1 or len(e) != 1 or len(q) != 1 or len(nc) != 1 or len(sd) == 0:
            b.errors.append(f"{where}: rows in comparisons.csv {len(c)}, exact {len(e)}, spread {len(q)}, seeds {len(sd)}, counts {len(nc)}")
            continue
        c, e, q = c.iloc[0], e.iloc[0], q.iloc[0]
        b.rows += 1
        b.cmp(r["items / categories"], [int(nc.iloc[0].n), int(nc.iloc[0].n_categories)], where + " items/categories")
        b.cmp(r["difference of scores [committed 95 %]"], [c["diff"], c.lo, c.hi], where + " committed interval", signed=True)
        recount = [int(sd.excludes0.astype(bool).sum()), int(sd.seed.nunique())]
        if recount != [int(q.seeds_excluding_0), int(q.n_seeds)]:
            b.errors.append(f"{where}: comparisons_spread.csv says {[int(q.seeds_excluding_0), int(q.n_seeds)]} seeds, comparisons_seeds.csv recounts {recount}")
        b.cmp(r["20 seeds: intervals excluding 0"], [int(q.seeds_excluding_0), int(q.n_seeds)], where + " 20 seeds")
        if name == "C1-R0":
            m = MANY[(MANY.masks == masks) & (MANY.rung == "B") & (MANY["pop"] == pop) & (MANY.name == name)]
            b.cmp(r["200 further seeds: intervals excluding 0"], [int(((m.hi < 0) | (m.lo > 0)).sum()), int(m.seed.nunique())], where + " 200 seeds")
        else:
            b.eq(r["200 further seeds: intervals excluding 0"], "not run", where + " 200 seeds")
        b.cmp(r["exact P(difference >= 0)"], [e.P_diff_ge0], where + " exact P")
        b.cmp(r["exact 95 % interval (B = infinity)"], [e.exact_lo, e.exact_hi], where + " exact interval", signed=True)
    if sorted(seen) != sorted(want):
        b.errors.append(f"the rows of the table {sorted(seen)} are not the 12 expected rows once each")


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
         "posthoc_categories": k_posthoc_categories, "posthoc_top": k_posthoc_top, "indep": k_indep}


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
    dclaim("prose_c1_r0_sam_upper_end", "excludes 0 (-6.7 [-10.3, -0.1]; the upper end is -0.146 in `comparisons.csv`)", diff3("sam", "all", "C1-R0") + [diff3("sam", "all", "C1-R0")[2]], True)
    dclaim("prose_c1_r0_gt_upper_end", "includes 0 (the upper end is +0.066)", [diff3("gt", "all", "C1-R0")[2]], True)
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
    # the exposure of the TEST objects (5.8): listed, in the sets that were built, with the plan counted as well, in the plan only
    BUILT, PLAN = ["in_dev21", "in_val95", "in_sealed285"], "in_train150_plan"
    LJ = J[J.id.notna()].copy()
    for col in BUILT + [PLAN]:
        LJ[col] = LJ[col].astype(int)
    n_listed, n_built = len(LJ), int((LJ[BUILT].sum(axis=1) > 0).sum())
    n_all4, n_plan_only = int((LJ[BUILT + [PLAN]].sum(axis=1) > 0).sum()), int(((LJ[PLAN] > 0) & (LJ[BUILT].sum(axis=1) == 0)).sum())
    assert n_all4 == int(used.sum()), "the four-set count differs from the first count"
    colnum = lambda col: int(re.search(r"\d+", col).group(0))        # the number in the name of a set column: in_dev21 -> 21 (older development set of 21 plates), in_val95 -> 95, in_train150_plan -> 150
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
    exc = (C.hi < 0) | (C.lo > 0)
    sam_a, gt_a = C[(C.masks == "sam") & (C.rung == "B") & (C["pop"] == "all") & (C.name == "C1-R0")].iloc[0], C[(C.masks == "gt") & (C.rung == "B") & (C["pop"] == "all") & (C.name == "C1-R0")].iloc[0]
    claim("committed_all_items_sam_excludes_0", "the interval of C1 - R0 with the chain's masks, rung B, all items (28 items in 11 categories) excludes 0", [bool(sam_a.hi < 0), bool(sam_a.lo < 0)], [True, True])
    claim("committed_all_items_gt_includes_0", "the interval of C1 - R0 with GT masks, rung B, all items (28 items in 11 categories) includes 0", [bool(gt_a.lo < 0 < gt_a.hi)], [True])
    four = C.name.isin(["C1-C2", "C3-C1", "C4-C1", "C5-C1"])
    claim("no_interval_of_the_four_excludes_0", "no interval of C1 - C2, C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts", [int(exc[four].sum()), int(four.sum()), C.groupby(["masks", "rung", "capture", "pop"]).ngroups], [0, 32, 8])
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
    # ====================================================================================================== corrections after the independent check (5.1, 5.3, 5.4, 5.8) and the new subsection 5.8a
    # every number group of the new text is bound here to a cell of a committed file, to a git fact or to a count recomputed from the files; a snippet must be in the section (min_count times where the same sentence stands in several places)
    I = root / "results/voldial/test/indep"
    EXA, SPR, MSE, SDS = (pd.read_csv(I / f) for f in ("exact_comparisons.csv", "comparisons_spread.csv", "many_seeds_c1_r0.csv", "comparisons_seeds.csv"))
    jl = lambda f: json.loads((I / f).read_text())
    oe, san, rep, cal, p3s, cps, mut, dis, s5c = (jl(f) for f in ("order_of_events.json", "sanity.json", "replay_summary.json", "calibration_summary.json", "points_three_sources_summary.json",
                                                                  "comparison_points_summary.json", "mutation_check.json", "disagreements.json", "section5_checks.json"))
    stin = jl("statements_indep.json")
    level = frz["endpoints"]["intervals"]["level"]
    tail, nB, lvl = (1 - level) / 2, meta["B"], round(level * 100, 9)
    CTX = (("gt", "all"), ("sam", "all"), ("gt", "ge20"), ("sam", "ge20"))

    def exr(masks, pop, name="C1-R0"):
        return EXA[(EXA.masks == masks) & (EXA.rung == "B") & (EXA["pop"] == pop) & (EXA.name == name)].iloc[0]

    def spr(masks, pop, name="C1-R0"):
        return SPR[(SPR.masks == masks) & (SPR.rung == "B") & (SPR["pop"] == pop) & (SPR.name == name)].iloc[0]

    def many(masks, pop):
        m = MSE[(MSE.masks == masks) & (MSE.rung == "B") & (MSE["pop"] == pop) & (MSE.name == "C1-R0")]
        return int(((m.hi < 0) | (m.lo > 0)).sum()), int(m.seed.nunique())

    def git(*a) -> str:
        r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else f"git failed: {r.stderr.strip()[:80]}"

    def ancestor(a, b) -> bool:
        return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", a, b], capture_output=True).returncode == 0

    NTOK = re.compile(r"(?<![\w.])([+\-])?(\d{1,3}(?: \d{3})+|\d+)(?:\.(\d+))?(?:[eE]([+\-]?\d+))?(?![\w.])")

    def ntok_ok(sg, ip, fp, ex, x) -> bool:
        """One written number against a value: an integer is exact (a space groups thousands) and carries no sign; a decimal equals the value rounded to the decimals written (a tie matches both neighbours); a number with an exponent equals it to the digits of its mantissa; a written sign must be the value's sign."""
        ip = ip.replace(" ", "")
        if fp is None and ex is None:
            return (not sg) and float(x).is_integer() and int(float(x)) == int(ip)
        d = len(fp) if fp else 0
        v = float(ip + ("." + fp if fp else ""))
        y = float(x) / (10.0 ** int(ex)) if ex is not None else float(x)
        half = 0.5 * 10 ** (-d) + 1e-9
        return abs(y - (-v if sg == "-" else v)) <= half if sg else abs(abs(y) - v) <= half

    def stands(snippet: str, min_count: int, count) -> bool:
        """The snippet stands in the section exactly `count` times when `count` is given (a sentence repeated in several places must be there in every place and nowhere else), else at least min_count times."""
        n = norm(section).count(norm(snippet))
        return n == count if count is not None else n >= min_count

    def nclaim(cid: str, snippet: str, expected: list, min_count: int = 1, count=None) -> None:
        """Every number of a prose snippet, in order, against the values computed from the files; the snippet must have exactly as many numbers as `expected` and must stand in the section (see `stands`)."""
        toks = [(m.group(1) or "", m.group(2), m.group(3), m.group(4)) for m in NTOK.finditer(snippet)]
        present = stands(snippet, min_count, count)
        ok_val = len(toks) == len(expected) and all(ntok_ok(*t, x) for t, x in zip(toks, expected))
        out.append({"id": cid, "doc": snippet, "value": [t[0] + t[1] + ("." + t[2] if t[2] else "") + ("e" + t[3] if t[3] else "") for t in toks], "expected": plain(expected), "doc_text_present": bool(present), "ok": bool(present and ok_val)})

    def pclaim(cid: str, snippet: str, value, expected, min_count: int = 1, count=None) -> None:
        """A claim about a value computed from the files, whose snippet must stand in the section (see `stands`)."""
        present = stands(snippet, min_count, count)
        out.append({"id": cid, "doc": snippet, "value": plain(value), "expected": expected, "doc_text_present": bool(present), "ok": bool(present and same(value, expected))})

    sam_a = C[(C.masks == "sam") & (C.rung == "B") & (C["pop"] == "all") & (C.name == "C1-R0")].iloc[0]
    gt_a = C[(C.masks == "gt") & (C.rung == "B") & (C["pop"] == "all") & (C.name == "C1-R0")].iloc[0]
    P_gt, P_sam = float(exr("gt", "all").P_diff_ge0), float(exr("sam", "all").P_diff_ge0)
    s20 = {k: spr(*k) for k in CTX}
    m200 = {k: many(*k) for k in CTX}
    c20 = lambda k: [int(s20[k].seeds_excluding_0), int(s20[k].n_seeds)]

    # ---- the heading and 5.1: what rests on the log
    CT = {h: git("log", "-1", "--format=%cI", h) for h in ("9885bb87", "c2235a71", "67a4433b", "6886ad12", "2ed70548", "77e7ce37")}
    mt = oe["file_mtimes_supplementary"]
    first_collect = min(mt["tst_gt_items.csv"], mt["tst_sam_items.csv"])
    pclaim("heading_window", "for the window from 08:07 to 08:52 CST on 2026-12-05 that statement rests on the session's log and not on git: section 5.1",
           [CT["6886ad12"][11:16], first_collect[11:16], CT["6886ad12"][:10], first_collect[:10]], ["08:07", "08:52", "2026-12-05", "2026-12-05"])
    pclaim("window_pointer", "(for the window between the scorer's last commit and the collection of the rows that rests on the session's log and not on git: see \"Order of events\" below)", True, True)
    pclaim("gates_checked_at_first_run", "(`checked_at` 09:41:10 CST); the first run of the same checks was made at 08:52 CST, before the scorer ran",
           [gates["checked_at"], "2026-12-05 at 08:52 CST, before the scorer ran" in gates["note"]], ["2026-12-05 09:41:10 CST", True])
    pclaim("gates_later_repetition", "`gates_before_scoring.json` is a later repetition of the checks (`checked_at` 09:41:10 CST) and says so in its note",
           [gates["checked_at"], "This file repeats them" in gates["note"] and "after the scoring" in gates["note"]], ["2026-12-05 09:41:10 CST", True])
    for h, label, t in (("9885bb87", "The freeze", "07:33:49"), ("c2235a71", "the scorer's first commit", "07:43:12"), ("67a4433b", "the TEST cells files", "07:50:02"), ("6886ad12", "the scorer's last commit", "08:07:24"),
                        ("2ed70548", "the run tool's per-item export of the arm volumes", "08:34:26"), ("77e7ce37", "the scoring commit", "08:57:01")):
        pclaim(f"git_time_{h}", f"{label} `{h}` at {t}", CT[h], f"2026-12-05T{t}-06:00")
    pclaim("git_ancestry", "`9885bb87` is an ancestor of `67a4433b` and of `77e7ce37`, and `67a4433b` is an ancestor of `77e7ce37`",
           [ancestor("9885bb87", "67a4433b"), ancestor("9885bb87", "77e7ce37"), ancestor("67a4433b", "77e7ce37")], [True, True, True])
    import hashlib
    blob = subprocess.run(["git", "-C", str(root), "show", "9885bb87:results/voldial/frozen.json"], capture_output=True).stdout
    pclaim("frozen_byte_identical_and_scorer_history", "`results/voldial/frozen.json` is byte-identical to its state in the freeze commit; `pipeline/eval/voldial_test.py` was changed only by `c2235a71` (its first version) and `6886ad12`",
           [hashlib.sha256(blob).hexdigest() == hashlib.sha256((root / "results/voldial/frozen.json").read_bytes()).hexdigest() == meta["frozen_sha256"],
            sorted(git("log", "--format=%h", "--abbrev=8", "77e7ce37", "--", "pipeline/eval/voldial_test.py").split()),
            git("log", "--diff-filter=A", "--format=%h", "--abbrev=8", "--", "pipeline/eval/voldial_test.py")], [True, ["6886ad12", "c2235a71"], "c2235a71"])
    watch = ["pipeline/eval/voldial_test.py", "pipeline/tools/voldial_test_run.py", "results/voldial/frozen.json", "results/voldial/easy_split_v2.tsv"] + [f"results/voldial/test/{f}" for f in
             ("arms.csv", "comparisons.csv", "statements.json", "contexts.json", "per_item.csv", "meta.json", "report.md")]
    pclaim("nothing_changed_after_scoring", "when the independent check ran, no commit after `77e7ce37` had changed the scorer, the run tool, `results/voldial/frozen.json`, the split table `results/voldial/easy_split_v2.tsv` or a file the scorer wrote",
           [git("log", "--format=%h", "77e7ce37..a6171f95", "--", *watch).split(), oe["files_changed_after_scoring_commit_in_watch_list"], oe["scoring_outputs_changed_after_scoring"]], [[], [], []])
    post = [(c["short"], c["time"][11:19]) for c in oe["commits_after_scoring_touching_voldial_paths"]]
    pclaim("post_scoring_commits", "`d62695ad` at 09:16:23, `01b271e6` at 09:18:24 and `6689efcd` at 09:46:10",
           [post, [(h, git("log", "-1", "--format=%cI", h)[11:19]) for h in ("d62695ad", "01b271e6", "6689efcd")]],
           [[("d62695ad", "09:16:23"), ("01b271e6", "09:18:24"), ("6689efcd", "09:46:10")]] * 2)
    ns = git("diff", "--numstat", "c2235a71", "6886ad12", "--", "pipeline/eval/voldial_test.py").split()
    nclaim("numstat_6886ad12", "29 lines added and 1 deleted", [int(ns[0]), int(ns[1])])
    pclaim("done_markers", "done markers at 08:05:46 for tst_sam and 08:07:06 for tst_gt, file times",
           [mt["tst_sam"]["last_mtime"][11:], mt["tst_gt"]["last_mtime"][11:], "error=0" in mt["tst_sam"]["done_marker"] and "error=0" in mt["tst_gt"]["done_marker"]], ["08:05:46", "08:07:06", True])
    pclaim("collected_file_times", "before the item rows were collected (08:52:15 and 08:52:20, file times)", [mt["tst_gt_items.csv"][11:], mt["tst_sam_items.csv"][11:]], ["08:52:15", "08:52:20"])
    pclaim("first_gate_run_time", "the time of the first run of the gate checks (08:52)",
           ["2026-12-05 at 08:52 CST, before the scorer ran" in gates["note"], first_collect[11:16], first_collect[11:] < "08:53:09"], [True, "08:52", True])
    le = oe["log_entries"]
    pclaim("log_entries", "its entries of 07:34 CST, written before any TEST list, scan, cell or row was opened, and of 08:49 CST, which says that no TEST row was opened or scored",
           [le["freeze_committed"][0].startswith("## 2026-12-05 07:34 CST") and "before any TEST list, scan, cell or row was opened" in le["freeze_committed"][0],
            le["freeze_finished"][0].startswith("## 2026-12-05 08:49 CST") and "NO TEST row opened or scored" in le["freeze_finished"][0]], [True, True])

    # ---- 5.3, 5.4: the label (primary) and the sentence about the two all-items rows of statement (b)
    Cp = C[C.primary]
    pclaim("primary_label_meaning", "(`results/voldial/test/statements.json`: `primary` true for both populations); the column `primary` of `comparisons.csv` is true in all eight C1 - R0 rows (both mask sources, rungs B, P and NP)",
           [sorted((x["masks"], x["pop"]) for x in stm if x["statement"] == "b" and x["primary"]), len(Cp), sorted(set(zip(Cp.masks, Cp.rung))), sorted(set(Cp.name))],
           [[("gt", "all"), ("gt", "ge20")], 8, [("gt", "B"), ("gt", "NP"), ("gt", "P"), ("sam", "B")], ["C1-R0"]])
    pclaim("registered_verdicts_stand_5_4", "These are the registered verdicts and they stand as committed.", [x["verdict"].split(":")[0] for x in stm if x["statement"] == "b"],
           ["does not hold", "does not hold", "holds", "does not hold"])
    pclaim("edge_sentence", "The two all-items rows of C1 - R0 (rung B, T0) are one borderline case, not a contrast between the mask sources", True, True, count=3)
    nclaim("edge_exact_probabilities", "is 0.02513 with GT masks and 0.02501 with the chain's masks", [P_gt, P_sam], count=4)           # the three places of the sentence and the reading of Table 5.8a
    nclaim("edge_tail", "against the tail of 0.025 that a 95 % interval leaves on each side", [tail, lvl], count=3)
    nclaim("edge_seeds", "excludes 0 in about half of the seeds with both mask sources (98 of 200 further seeds with GT masks and 109 of 200 with the chain's masks; 6 of 20 and 7 of 20 in the first 20 seeds)",
           [0, m200[("gt", "all")][0], m200[("gt", "all")][1], m200[("sam", "all")][0], m200[("sam", "all")][1]] + c20(("gt", "all")) + c20(("sam", "all")) + [int(s20[("gt", "all")].n_seeds)], count=3)
    pclaim("edge_about_half", "excludes 0 in about half of the seeds with both mask sources",             # operational: between 45 % and 55 % of the 200 further seeds, both mask sources
           [0.45 <= m200[("gt", "all")][0] / m200[("gt", "all")][1] <= 0.55, 0.45 <= m200[("sam", "all")][0] / m200[("sam", "all")][1] <= 0.55], [True, True], count=3)
    nclaim("edge_fresh_run_draws", "a fresh run of 10 000 draws with another seed", [nB], count=3)
    pclaim("edge_ge20_not_borderline", "the 20 mL and above rows are not borderline (their intervals include 0 in all 20 and all 200 seeds)",
           [[int(s20[k].seeds_excluding_0) for k in CTX[2:]], int(s20[CTX[2]].n_seeds), [m200[k][0] for k in CTX[2:]], m200[CTX[2]][1]], [[0, 0], 20, [0, 0], 200], count=3)
    pclaim("edge_registered_stand_5_3", "The registered verdicts stand as committed; Table 5.8a gives these numbers for C1 - R0, C1 - C2 and C2 - R0 in the four contexts.", True, True)

    # ---- 5.8: the exposure of the TEST objects, the plain reading
    nclaim("exposure_listed", "Of the 28 TEST objects, 27 are listed in `results/mf3d/mesh_exposure.tsv`.", [len(X), n_listed])
    nclaim("exposure_built", "Of those 27, 18 were used as an item in at least one of the three earlier scene sets that were built", [n_listed, n_built])
    nclaim("exposure_set_sizes", "`in_dev21`, the older development set of 21 plates; `in_val95`, the validation set of 95 scenes", [colnum("in_dev21"), colnum("in_val95")])
    sel_json = json.loads((root / "results/traindev/selection.json").read_text())
    nclaim("exposure_with_plan", "and 26 if the train development plan is counted as well (`in_train150_plan`, the 150 train scenes planned in `results/traindev/selection.json`", [n_all4, colnum(PLAN)])
    pclaim("train_plan_size", "the 150 train scenes planned in `results/traindev/selection.json`", [len(sel_json["chosen"]), sel_json["parameters"]["n"]], [150, 150])
    nclaim("exposure_plan_only", "8 of the 27 are in the plan only", [n_plan_only, n_listed])
    pclaim("train_dev_no_arm", "on which `docs/TRAIN_DEV.md` records that no pipeline arm had been run", "No pipeline arm has been run on these scenes" in (root / "docs/TRAIN_DEV.md").read_text(), True)
    nclaim("plain_reading", "scores about 7 points below the shipped gate R0 over all items (-6.8 with GT masks and -6.7 with the chain's masks, in percentage points of APE)", [7, gt_a["diff"], sam_a["diff"]])
    pclaim("plain_reading_rounds_to_7", "scores about 7 points below the shipped gate R0", [round(-gt_a["diff"]), round(-sam_a["diff"])], [7, 7])
    nclaim("plain_reading_95", "which is at the edge of the 95 % threshold with both mask sources", [lvl])
    pclaim("plain_reading_not_established", "the registered statement (b) is not established", [x["verdict"].startswith("does not hold") for x in stm if x["statement"] == "b" and x["masks"] == "gt"], [True, True])

    # ---- 5.8a
    import ast, sys
    imp = set()
    for node in ast.walk(ast.parse((root / "pipeline/tools/voldial_test_indep.py").read_text())):
        if isinstance(node, ast.Import):
            imp |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imp |= {node.module} | {f"{node.module}.{a.name}" for a in node.names}
    tops = {n.split(".")[0] for n in imp}
    forbidden = {"eval.voldial_test", "eval.voldial_stats", "eval.voldial_r2a", "eval.voldial_r2b", "eval.voldial_score", "tools.voldial_test_run"}
    pclaim("indep_imports", "uses the standard library, numpy and pandas only and imports none of `eval.voldial_test`, `eval.voldial_stats`, `eval.voldial_r2a`, `eval.voldial_r2b`, `eval.voldial_score` and `tools.voldial_test_run`",
           [sorted(tops - set(sys.stdlib_module_names) - {"numpy", "pandas"}), sorted(imp & forbidden), sorted(tops & {"eval", "tools"})], [[], [], []])
    nclaim("indep_mutants", "catches 13 of 13 deliberately broken copies of the tool", [mut["caught"], mut["mutants"]])
    pclaim("indep_mutants_none_survived", "(`results/voldial/test/indep/mutation_check.json`)", mut["survived"], [])
    pclaim("indep_commit", "committed in `a6171f95` (directory `results/voldial/test/indep/`)",
           [git("log", "--diff-filter=A", "--format=%h", "--abbrev=8", "--", "results/voldial/test/indep/indep_report.md"), git("log", "--diff-filter=A", "--format=%h", "--abbrev=8", "--", "pipeline/tools/voldial_test_indep.py")], ["a6171f95", "a6171f95"])
    touched = git("show", "--name-only", "--format=", "a6171f95").split()
    pclaim("indep_commit_touches_only_its_files", "The check only reports: it changed no result file, no scorer file and nothing in this document",
           sorted(f for f in touched if not (f.startswith("results/voldial/test/indep/") or f in ("pipeline/tools/voldial_test_indep.py", "pipeline/tests/test_voldial_test_indep.py"))), [])
    pclaim("indep_no_disagreements", "its list of disagreements is empty", dis["disagreements"], [])
    nclaim("indep_section5_counts", "It also compared 3442 table cells of this section as committed in `6689efcd` and 263 cells of the post hoc tables with its own numbers, and checked 22 prose claims against the files",
           [s5c["tables"]["cells_compared"], s5c["posthoc"]["cells_compared"], len(s5c["claims"])])
    pclaim("indep_section5_no_mismatch", "no mismatch (`results/voldial/test/indep/section5_checks.json`)", [s5c["tables"]["mismatches"], s5c["posthoc"]["mismatches"], all(c["agree"] for c in s5c["claims"]), s5c["doc_commit_of_the_file"].startswith("6689efcd")],
           [[], [], True, True])
    nclaim("indep_points", "of all 208 (arm, sensor, context) rows of `arms.csv`: the largest absolute difference among its two sets of values and `arms.csv` is 2.1e-14, and no value differs by more than 1e-9",
           [p3s["rows_compared"], p3s["max_abs_diff_overall"], p3s["tol"]])
    pclaim("indep_points_statistics", "recomputed n, scenes, categories, the median APE, the signed median, the 90th percentile, the mean, the score and the number of G2 violations",
           [sorted({k.split(":")[0] for k in p3s["max_abs_diff"]}), p3s["mismatches"], p3s["unmatched_keys"], p3s["g1_mismatches"]],
           [["g2_violations", "mean_ape", "median_ape", "n", "n_categories", "n_scenes", "p90_ape", "score", "signed_median"], [], 0, 0])
    nclaim("indep_comparison_points", "The point differences of the 48 rows of `comparisons.csv` agree to 2.8e-14", [cps["rows"], max(cps["max_abs_diff"].values())])
    pclaim("indep_comparison_points_no_mismatch", "(`results/voldial/test/indep/comparison_points_summary.json`)", [cps["mismatches"], cps["unmatched"]], [[], 0])
    nclaim("indep_seed_and_draws", "With the registered seed and number of draws (20261206 and 10 000)", [meta["seed"], nB])
    nclaim("indep_replay", "reproduces all 2368 interval ends of `arms.csv` (2080) and `comparisons.csv` (288), largest absolute difference 1.2e-13",
           [rep["ends_compared"], rep["by_table"]["arms.csv"]["ends"], rep["by_table"]["comparisons.csv"]["ends"], rep["max_abs_diff"]])
    pclaim("indep_replay_no_mismatch", "the committed intervals are what the registered procedure gives", [rep["n_abs_diff_gt_1e-9"], rep["first_mismatches"]], [0, []])
    kv = EXA.groupby("K").n_count_vectors.first()
    nclaim("indep_exact_counts", "(352 716 for 11 categories and 92 378 for 10;", [int(kv[11]), 11, int(kv[10]), 10])
    nclaim("indep_calibration", "no committed end is farther than 2.94 Monte-Carlo standard errors from the exact quantile", [cal["max_abs_z"]])
    pclaim("indep_calibration_none_beyond_3", "Its exact bootstrap distribution lists every multiset of drawn categories", [cal["n_abs_z_gt_3"], cal["ends_checked"]], [0, 2368])
    nclaim("indep_statements_follow", "in all 12 rows (`results/voldial/test/indep/statements_indep.json`)", [len(stin)])
    pclaim("indep_statements_follow_the_rules", "The committed verdicts of statements (a), (b) and (c) follow from the numbers by the registered rules",
           [all(x["agree"] for x in stin if x["statement"] == "a"), all(x["committed_verdict_follows_the_rule"] for x in stin if x["statement"] in ("b", "c")), sorted(set(x["statement"] for x in stin))], [True, True, ["a", "b", "c"]])
    nclaim("seed_sensitivity_rule", "At B = infinity the upper end of a 95 % interval of the score difference is below 0 only if the exact probability that the difference is at or above 0 is at most the tail of 0.025 that the interval leaves on each side",
           [lvl, 0, 0, tail])
    nclaim("seed_sensitivity_draws", "with 10 000 draws the interval of another seed is close to that rule but not equal to it, which is why a probability near 0.025 leaves the verdict to the seed", [nB, tail])
    nclaim("table_caption_seeds", "the number of 20 other seeds (1 to 20) and of 200 further seeds (1000 to 1199, C1 - R0 only) whose interval of 10 000 draws excludes 0",
           [int(SDS.seed.nunique()), int(SDS.seed.min()), int(SDS.seed.max()), int(MSE.seed.nunique()), int(MSE.seed.min()), int(MSE.seed.max()), nB, 0])
    nclaim("table_caption_exact", "the exact probability that the score difference is at or above 0 and the exact 95 % interval at B = infinity", [0, lvl])
    nclaim("reading_exact", "is 0.02513 with GT masks and 0.02501 with the chain's masks, against the tail of 0.025, and the exact upper ends of the 95 % interval are +0.0031 and +0.0222",
           [P_gt, P_sam, tail, lvl, exr("gt", "all").exact_hi, exr("sam", "all").exact_hi])
    pclaim("reading_neither_excludes_0", "at B = infinity neither interval excludes 0", [exr("gt", "all").exact_hi > 0, exr("sam", "all").exact_hi > 0, P_gt > tail, P_sam > tail], [True, True, True, True])
    nclaim("reading_fresh_run", "The probability that a fresh run of 10 000 draws excludes 0 is 0.46 to 0.48 with GT masks and 0.49 to 0.51 with the chain's masks",
           [nB, 0, exr("gt", "all").P_improves_B10000_low, exr("gt", "all").P_improves_B10000_high, exr("sam", "all").P_improves_B10000_low, exr("sam", "all").P_improves_B10000_high])
    nclaim("reading_seeds", "and the seeds agree: 6 of 20 and 7 of 20, 98 of 200 and 109 of 200",
           c20(("gt", "all")) + c20(("sam", "all")) + [m200[("gt", "all")][0], m200[("gt", "all")][1], m200[("sam", "all")][0], m200[("sam", "all")][1]])
    nclaim("reading_ge20", "the exact probability is 0.03691 with GT masks and 0.04180 with the chain's masks, and their intervals include 0 in all 20 and all 200 seeds",
           [exr("gt", "ge20").P_diff_ge0, exr("sam", "ge20").P_diff_ge0, 0, int(s20[CTX[2]].n_seeds), m200[CTX[2]][1]])
    c1c2, c2r0 = [exr(m, p, "C1-C2") for m, p in CTX], [spr(m, p, "C2-R0") for m, p in CTX]
    pclaim("reading_c1c2_c2r0", "C1 - C2 (statement (c)) is no statement in all four contexts: its exact interval includes 0 in each, and none of the 20 seeds excludes 0. No interval of C2 - R0 excludes 0 in any of the 20 seeds.",
           [all(r.exact_lo < 0 < r.exact_hi for r in c1c2), sum(int(spr(m, p, "C1-C2").seeds_excluding_0) for m, p in CTX), sum(int(r.seeds_excluding_0) for r in c2r0), sorted({int(spr(m, p, "C1-C2").n_seeds) for m, p in CTX}),
            sum(1 for x in stm if x["statement"] == "c" and x["verdict"].startswith("no statement"))], [True, 0, 0, [20], 4])
    # row sanity (sanity.json)
    nclaim("sanity_scenes", "The rows are the 28 TEST scenes in 11 categories of `results/voldial/easy_split_v2.tsv`", [san["scenes"]["scenes"], san["scenes"]["categories"]])
    pclaim("sanity_no_dev_no_dup", "with no row from a DEV scene and no duplicate row", [san["failures"], san["scenes"]["scenes_equal_the_TEST_scenes_of_the_split_file"], san["not_test_scenes"]["rows_with_scene_not_TEST_in_split_file"], list(san["duplicates"].values())],
           [[], True, 0, [0, 0]])
    o1 = san["one_scored_item_per_scene_and_context"]
    nclaim("sanity_contexts", "Each of the 24 contexts has exactly one scored item per scene (672 scene-context cells, none with another number of scored rows)", [o1["contexts(masks x rung x capture x sensor)"], o1["scene_context_cells"]])
    pclaim("sanity_one_item_per_cell", "none with another number of scored rows", [o1["cells_with_other_than_one_scored_row"], o1["scenes_per_context_min_max"]], [0, [28, 28]])
    pclaim("sanity_loss_rule", "no item was dropped for a missing arm volume and none was replaced by the stock volume", [san["loss_rule_in_my_contexts"]["items_dropped_for_a_missing_arm_volume"], san["loss_rule_in_my_contexts"]["rows_with_plane_or_carve_replaced_by_stock"]], [0, 0])
    eo = pd.read_csv(root / "results/mf3d/easy_objects.tsv", sep="\t", dtype=str)
    dec = int(eo["volume_ml"].dropna().map(lambda v: len(v.split(".")[1]) if "." in v else 0).max())
    nclaim("sanity_true_volumes", "equal those of `results/mf3d/easy_objects.tsv` to its 6 decimals (largest absolute difference 4.9e-07 mL)", [dec, san["true_volumes"]["max_abs_diff_vs_easy_objects_volume_ml"]])
    pclaim("sanity_true_volumes_identical", "The true volumes are identical for the two mask sources", [san["true_volumes"]["max_abs_diff_GT_vs_SAM_per_scene"], san["true_volumes"]["max_spread_within_a_scene_over_all_GT_rows"]], [0.0, 0.0])
    ro = san["rows_outside_every_population"]
    nclaim("sanity_unscored_rows", "The 35 rows outside every population are chain detections with `n_gt` 0", [ro["rows"], int(next(iter(ro["n_gt_values"])))])
    pclaim("sanity_unscored_rows_are_chain", "The 35 rows outside every population are chain detections", [ro["masks"], ro["scored_false"], ro["n_gt_values"]], [{"sam": 35}, 35, {"0": 35}])
    fn = san["rows_named_food"]
    pclaim("sanity_named_food", "the six scored rows of the chain's masks that carry the item name food all belong to scene s998013 (bell pepper), whose category they carry",
           [fn["scored_rows_in_populations"], fn["category_column_by_scene_of_the_scored_ones"], fn["scene_category_by_scene_of_the_scored_ones"]],
           [6, {"s998013": ["bell pepper"]}, {"s998013": "bell pepper"}])
    z = san["f7_volume_at_or_below_zero_in_the_populations"]
    nclaim("sanity_f7_zero", "it is exactly 0 mL in three rows of the populations, and the blend floors it at 1 mL",
           [z[0]["value"], int(re.search(r"at (\d+) mL", z[0]["note"]).group(1))])
    pclaim("sanity_f7_zero_rows", "One finding concerns the F7 volume of the chain's masks (`h_only_d2m1_ml`)", [sorted({(r["masks"], r["column"], r["value"]) for r in z}), len(z)], [[("sam", "h_only_d2m1_ml", 0.0)], 3])
    arm_rows = [r for r in z if "arm" in r]
    pclaim("sanity_f7_zero_arm_row", "In one of the three rows it enters an arm: C5 at T0 for lidar_v3b in scene s998022 (cauliflower, true volume 79.2 mL), where the C5 volume is 17.2 mL, an APE of 78.3 %",
           [len(arm_rows), arm_rows[0]["arm"], arm_rows[0]["capture"], arm_rows[0]["sensor"], arm_rows[0]["scene"], arm_rows[0]["category"], arm_rows[0]["rung"], arm_rows[0]["masks"]], [1, "C5", "T0", "v3b", "s998022", "cauliflower", "B", "sam"])
    nclaim("sanity_f7_zero_numbers", "(cauliflower, true volume 79.2 mL), where the C5 volume is 17.2 mL, an APE of 78.3 %", [arm_rows[0]["true_vol_ml"], arm_rows[0]["arm_volume_ml"], arm_rows[0]["arm_ape"]])
    other = [r for r in z if "arm" not in r]
    pclaim("sanity_f7_zero_other_rows", "the other two (scene s998011, baked potato, T6, both sensors) are on a capture without a C4 or C5 arm and enter no table",
           [sorted((r["scene"], r["category"], r["capture"], r["sensor"]) for r in other), all("no effect on any table" in r["note"] for r in other)],
           [[("s998011", "baked potato", "T6", "ip"), ("s998011", "baked potato", "T6", "v3b")], True])
    pclaim("sanity_f7_zero_finite", "A volume of 0 is finite, so it is not a missing volume and the loss rule neither drops nor replaces it",
           ["finite, so not dropped" in z[0]["note"], san["loss_rule_in_my_contexts"]["items_dropped_for_a_missing_arm_volume"], san["loss_rule_in_my_contexts"]["rows_with_plane_or_carve_replaced_by_stock"]], [True, 0, 0])
    rpt = (I / "indep_report.md").read_text()
    sec5 = rpt[rpt.index("## 5. Section 5 of docs/VOL_DIAL.md"):rpt.index("## 6. Row sanity")]
    pclaim("indep_order_clean", "The check found the order of events clean", "**Verdict: clean.**" in rpt, True)
    pclaim("indep_four_sentences", "The check flagged four sentences of the first version as stronger than, or different from, what the files support", len(re.findall(r"^\d\. \*\*", sec5, flags=re.M)), 4)
    pclaim("declared_tail", "tail of 0.025", [tail, section.count(DECLARED2) >= 5], [0.025, True])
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
    declared2 = prose.count(DECLARED2)
    prose = prose.replace(DECLARED2, "tail of D")
    ck = R.Checker(a.root, a.base)
    pr = ck.check_doc(prose, a.allow)
    # every file named in the prose (a `Sources:` line included) or by a marker must exist: the model tool only resolves the names of units that contain decimals
    named = []
    for ln in prose.splitlines():
        named += R.named_files(ln)
    for b in blocks:
        named += [v for k, v in b.params.items() if k in ("file", "json", "dev", "test", "arms", "statements", "exact", "spread", "seeds", "many", "comparisons")]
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
           "declared_values_masked": {DECLARED: declared, DECLARED2: declared2}, "unresolved_named_files": unresolved_named, "count_phrases": cn, "blocks": res_blocks, "unmarked_table_lines": unchecked, "prose": pr, "claims": cl}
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
