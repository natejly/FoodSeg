#!/usr/bin/env python3
"""The tables and the text of docs/S3D_FIT.md section 2.1 (the scoring event of track MAIN/s3dfit), cut out of the committed files of the event
(results/s3dfit/stage2/*, results/s3dfit/ceil/*): nothing is recomputed.  Every number that is written is a cell of a named file, rounded as the number check expects (an interval `x [lo, hi]` = the point and the two ends of
ONE row); the only things computed here are counts of rows and file hashes (and the hash of the staged input, reconstructed from two committed files).  A cell that is missing is written `n/a`, never filled.
The prose of the section is a template (scripts/s3f_doc21_text.md) whose numbers are `{{ expression }}` placeholders filled from the files by the functions below, so that no number of the prose is typed by hand.

Run from the repository root:
    python3 scripts/s3f_doc21_tables.py OUTDIR                              one .md file per table, and a summary
    python3 scripts/s3f_doc21_tables.py OUTDIR --text scripts/s3f_doc21_text.md    also OUTDIR/section_2_1.md = the rendered section
"""
from __future__ import annotations

import argparse
import csv as _csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

R = Path("results/s3dfit")
S2 = R / "stage2"
RO = S2 / "readouts_a42"
R1 = S2 / "run1_readout"
CEIL = R / "ceil"

CTX = {"gtB": ("gt", "B"), "gtNP": ("gt", "NP"), "samB": ("sam", "B")}
CTX_LABEL = {"gtB": "GT masks, rung B", "gtNP": "GT masks, rung NP", "samB": "the chain's masks, rung B"}
REFS = ["plane|stock", "blend|w0.75", "stock|stock", "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2"]
GUARD_LABEL = "guarded (read-out; defined after run 2's truth-free read-out)"
RUN1_LABEL = "first run, double-wall input"
VAR3 = ["all46_ge20", "without6_all", "without6_ge20"]
VAR_LABEL = {"all46_ge20": "20 mL and above", "without6_all": "without the six flagged scenes", "without6_ge20": "without the six flagged scenes, 20 mL and above"}
NA = "n/a"
NA_COUNT = [0]
_C: dict = {}


# ------------------------------------------------------------------------------------------------------------------------------ files and numbers
def rcsv(p) -> pd.DataFrame:
    p = Path(p)
    if p not in _C:
        _C[p] = pd.read_csv(p, low_memory=False)
    return _C[p]


def js(p):
    p = Path(p)
    if p not in _C:
        _C[p] = json.loads(p.read_text())
    return _C[p]


def isna(x) -> bool:
    return x is None or (isinstance(x, float) and x != x)


def f(x, d: int = 2) -> str:
    if isna(x):
        NA_COUNT[0] += 1
        return NA
    return f"{float(x):.{d}f}"


def iv(p, lo, hi, d: int = 2) -> str:
    if isna(p) or isna(lo) or isna(hi):
        NA_COUNT[0] += 1
        return NA
    return f"{f(p, d)} [{f(lo, d)}, {f(hi, d)}]"


def sg(x, d: int = 2) -> str:
    if isna(x):
        NA_COUNT[0] += 1
        return NA
    return f"{float(x):+.{d}f}"


def sd(p, lo, hi, d: int = 2) -> str:
    if isna(p) or isna(lo) or isna(hi):
        NA_COUNT[0] += 1
        return NA
    return f"{float(p):+.{d}f} [{f(lo, d)}, {f(hi, d)}]"


def sci(x) -> str:
    """A tiny number as the files hold it: 7.1e-15; an exact zero as 0.0."""
    x = float(x)
    return "0.0" if x == 0 else f"{x:.1e}"


def md(header, rows) -> str:
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


def cn(c: str) -> str:
    """A configuration name as written in tables: the slash stands for the vertical bar of the committed name."""
    return c.replace("|", "/")


def lohi(base: str) -> tuple[str, str]:
    """The names of the two interval columns of a point column, as the number check recognises them."""
    if base.startswith("median_"):
        return "lo_" + base[7:], "hi_" + base[7:]
    return base + "_lo", base + "_hi"


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------------------------------ the scorer's tables
def tabfile(ctx: str, var: str = "all46_all", run: int = 2, calibrated: bool = False) -> Path:
    m, r = CTX[ctx]
    return (R1 if run == 1 else S2) / f"fit_table_{'calibrated_' if calibrated else ''}{m}_{r}_{var}.csv"


def row(ctx: str, config: str, var: str = "all46_all", run: int = 2, calibrated: bool = False) -> pd.Series:
    d = rcsv(tabfile(ctx, var, run, calibrated))
    m = d[d["config"] == config]
    if len(m) != 1:
        raise KeyError(f"{tabfile(ctx, var, run, calibrated)}: {len(m)} rows for {config!r}")
    return m.iloc[0]


def cand_df(ctx: str, var: str = "all46_all", run: int = 2) -> pd.DataFrame:
    d = rcsv(tabfile(ctx, var, run))
    return d[d["kind"] == "candidate"]


def cand_order() -> list[str]:
    return list(cand_df("gtB")["config"])


def rows26() -> list[str]:
    return cand_order() + REFS


def C(ctx, config, col, d=2, **kw) -> str:
    return f(row(ctx, config, **kw)[col], d)


def CI(ctx, config, base, d=2, **kw) -> str:
    r = row(ctx, config, **kw)
    lo, hi = lohi(base)
    return iv(r[base], r[lo], r[hi], d)


def CD(ctx, config, base, d=2, **kw) -> str:
    r = row(ctx, config, **kw)
    lo, hi = lohi(base)
    return sd(r[base], r[lo], r[hi], d)


def SG(ctx, config, d=2, **kw) -> str:
    r = row(ctx, config, **kw)
    return f"{f(r['signed_ip'], d)} / {f(r['signed_v3b'], d)}"


def n_side(ctx: str, base: str, side: str, var: str = "all46_all", run: int = 2) -> int:
    d = cand_df(ctx, var, run)
    lo, hi = lohi(base)
    if side == "above":
        return int((d[lo] > 0).sum())
    if side == "below":
        return int((d[hi] < 0).sum())
    if side == "inside":
        return int(((d[lo] <= 0) & (d[hi] >= 0)).sum())
    if side == "point_below":
        return int((d[base] < 0).sum())
    raise ValueError(side)


def list_side(ctx: str, base: str, side: str, d: int = 2, var: str = "all46_all", run: int = 2) -> str:
    df = cand_df(ctx, var, run)
    lo, hi = lohi(base)
    sub = df[df[lo] > 0] if side == "above" else df[df[hi] < 0]
    if len(sub) == 0:
        return "none"
    return "; ".join(f"`{r['config']}` {sd(r[base], r[lo], r[hi], d)}" for _, r in sub.iterrows())


def extreme(ctx: str, which: str, kind: str, d: int = 2) -> str:
    df = cand_df(ctx)
    df = df[df["config"].str.endswith("|w0.75") == (kind == "blended")]
    r = df.loc[df["score"].idxmin() if which == "min" else df["score"].idxmax()]
    return f"`{r['config']}` {iv(r['score'], r['score_lo'], r['score_hi'], d)}"


def n_above_gate(ctx: str) -> int:
    return int((cand_df(ctx)["score"] > row(ctx, "stock|stock")["score"]).sum())


def list_above_gate(ctx: str, d: int = 2) -> str:
    df = cand_df(ctx)
    sub = df[df["score"] > row(ctx, "stock|stock")["score"]]
    return "; ".join(f"`{r['config']}` {f(r['score'], d)}" for _, r in sub.iterrows()) or "none"


def n_candidates(ctx: str, var: str = "all46_all") -> int:
    return len(cand_df(ctx, var))


# ------------------------------------------------------------------------------------------------------------------------------ json
JS = {"V": S2 / "fit_verdict.json", "V1": R1 / "fit_verdict.json", "X": RO / "readouts_a42.json"}


def jget(alias: str, path: str):
    o = js(JS[alias])
    for k in path.split("/"):
        o = o[int(k)] if isinstance(o, list) else o[k]
    return o


def J(alias, path, d=2) -> str:
    v = jget(alias, path)
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, float):
        return f(v, d)
    return str(v)


def JI(alias, p, lo, hi, d=2) -> str:
    return iv(jget(alias, p), jget(alias, lo), jget(alias, hi), d)


def JD(alias, p, lo, hi, d=2) -> str:
    return sd(jget(alias, p), jget(alias, lo), jget(alias, hi), d)


def JS_(alias, path, d=2) -> str:
    return sg(jget(alias, path), d)


def E(alias, path) -> str:
    return sci(jget(alias, path))


def fold_counts(alias: str) -> str:
    cnt = Counter(jget(alias, "procedure_primary/chosen_per_fold").values())
    n = sum(cnt.values())
    if len(cnt) == 1:
        return f"`{next(iter(cnt))}` in all {n} folds"
    return ", ".join(f"`{k}` in {v}" for k, v in cnt.most_common())


# ------------------------------------------------------------------------------------------------------------------------------ procedures, heights, groups, E0i
def proc(masks, rung, set_, pop, run: int = 2) -> pd.Series:
    t = rcsv((R1 if run == 1 else S2) / "fit_procedures.csv")
    m = t[(t["masks"] == masks) & (t["rung"] == rung) & (t["set"] == set_) & (t["pop"] == pop)]
    if len(m) != 1:
        raise KeyError(f"fit_procedures.csv: {len(m)} rows for {masks}/{rung}/{set_}/{pop}")
    return m.iloc[0]


def PR(masks, rung, set_, pop, col, d=2, run: int = 2) -> str:
    v = proc(masks, rung, set_, pop, run)[col]
    return f(v, d) if isinstance(v, float) else str(v)


def height(fit, sensor, quantity, masks="gt", rung="B") -> pd.Series:
    t = rcsv(S2 / "fit_height_readout.csv")
    m = t[(t["masks"] == masks) & (t["rung"] == rung) & (t["sensor"] == sensor) & (t["fit"] == fit) & (t["quantity"] == quantity)]
    if len(m) != 1:
        raise KeyError(f"fit_height_readout.csv: {len(m)} rows")
    return m.iloc[0]


def HI(fit, sensor, quantity, d=2) -> str:
    r = height(fit, sensor, quantity)
    return iv(r["median"], r["median_lo"], r["median_hi"], d)


def grow(group, config, masks="gt", rung="B", set_="all_in_group", pop="all") -> pd.Series:
    t = rcsv(RO / "group_tables_plain.csv")
    m = t[(t["group"] == group) & (t["masks"] == masks) & (t["rung"] == rung) & (t["set"] == set_) & (t["pop"] == pop) & (t["config"] == config)]
    if len(m) != 1:
        raise KeyError(f"group_tables_plain.csv: {len(m)} rows for {group}/{config}")
    return m.iloc[0]


def GI(group, config, base="score", d=2, **kw) -> str:
    r = grow(group, config, **kw)
    lo, hi = lohi(base)
    return iv(r[base], r[lo], r[hi], d)


def GD(group, config, base="d_c1", d=2, **kw) -> str:
    r = grow(group, config, **kw)
    lo, hi = lohi(base)
    return sd(r[base], r[lo], r[hi], d)


def guard_row(config, masks="gt", rung="B", set_="all46", pop="all") -> pd.Series:
    t = rcsv(RO / "guard_tables.csv")
    m = t[(t["masks"] == masks) & (t["rung"] == rung) & (t["set"] == set_) & (t["pop"] == pop) & (t["config"] == config)]
    if len(m) != 1:
        raise KeyError(f"guard_tables.csv: {len(m)} rows for {config}")
    return m.iloc[0]


def e0i_rows(masks="gt", rung="B", set_="all46", pop="all") -> pd.DataFrame:
    t = rcsv(RO / "e0i_two_inputs.csv")
    return t[(t["masks"] == masks) & (t["rung"] == rung) & (t["set"] == set_) & (t["pop"] == pop)]


def e0i(arm, masks="gt", rung="B", set_="all46", pop="all") -> pd.Series:
    d = e0i_rows(masks, rung, set_, pop)
    m = d[d["arm"] == arm]
    if len(m) != 1:
        raise KeyError(f"e0i_two_inputs.csv: {len(m)} rows for {arm}")
    return m.iloc[0]


def E0(arm, which, d=2) -> str:
    """which: run2 / run1 (the score with its interval) or diff (run 2 minus run 1, signed)."""
    r = e0i(arm)
    if which == "diff":
        return sd(r["d_run2_minus_run1"], r["d_run2_minus_run1_lo"], r["d_run2_minus_run1_hi"], d)
    return iv(r[f"{which}_score"], r[f"{which}_score_lo"], r[f"{which}_score_hi"], d)


def percell(col: str, test: str) -> int:
    t = rcsv(RO / "e0i_per_cell.csv")
    if test == "lt0":
        return int((t[col] < 0).sum())
    if test == "gt0":
        return int((t[col] > 0).sum())
    if test == "eq0":
        return int((t[col] == 0).sum())
    raise ValueError(test)


# ------------------------------------------------------------------------------------------------------------------------------ sentences of the template
def lad(comp: str, d: int = 2) -> str:
    """The six cells of the ladder of one composition, GT masks, rung B, all 46 items, in words."""
    q1 = rcsv(CEIL / "q1_tables.csv") if comp != "V_sil" else rcsv(S2 / "vsil_tables.csv")
    q2 = rcsv(CEIL / "q2_tables.csv") if comp != "V_sil" else rcsv(S2 / "vsil_tables.csv")
    qa, qb = ("Q1", "Q2") if comp != "V_sil" else ("Q1v", "Q2v")

    def pick(df, q, cfg):
        m = df[(df["q"] == q) & (df["masks"] == "gt") & (df["rung"] == "B") & (df["set"] == "all46") & (df["pop"] == "all") & (df["config"] == cfg)]
        if len(m) != 1:
            raise KeyError((q, cfg, len(m)))
        r = m.iloc[0]
        return iv(r["score"], r["score_lo"], r["score_hi"], d)

    tr = pick(q1, qa, f"TRUE|{comp}")
    sm = pick(q2, qb, f"SAM|{comp}")
    tf = ", ".join(f"{fit} {CI('gtB', f'TRUEfit-{fit}|{comp}', 'score', d)}" for fit in ("E0i", "R7", "R8"))
    sf = ", ".join(f"{fit} {CI('gtB', f'{fit}|{comp}|MED', 'score', d)}" for fit in ("E0i", "R7", "R8"))
    return f"TRUE x ORACLE {tr}; SAM x ORACLE {sm}; TRUE x FIT: {tf}; SAM x FIT: {sf}"


def calplain(sensor: str, d: int = 2) -> str:
    col = f"median_{sensor}"
    parts = []
    for cfg in [c for c in cand_order() if not c.endswith("|w0.75")] + ["plane|stock", "blend|w0.75"]:
        parts.append(f"`{cfg}` {C('gtB', cfg, col, d)} / {C('gtB', cfg, col, d, calibrated=True)}")
    return "; ".join(parts)


def guard_all(d: int = 2) -> str:
    g = jget("X", "expectations/guard_all_pure_candidates")
    return "; ".join(f"`{k}` pure {f(v['unguarded'], d)} to {f(v['guarded'], d)}, blended {f(v['blended_unguarded'], d)} to {f(v['blended_guarded'], d)}" for k, v in g.items())


def e5_gains(d: int = 2) -> str:
    g = jget("X", "expectations/E5_guard_improves_v_mesh_by_more_than_2/gains")
    return "; ".join(f"`{k}` {sg(v, d)}" for k, v in g.items())


def DESC(ctx: str, label: str, d: int = 2) -> str:
    """The fixed descriptive paragraph of one context's table (the same rules for every context; nothing chosen by outcome): the references, the counts of candidates by the side of 0 their paired differences lie on (counts first,
    the lists after them), the ranges.  `label` is the table's number, e.g. 2.1a."""
    n = n_candidates(ctx)

    def side(base, ref):
        a, b, c = n_side(ctx, base, "above"), n_side(ctx, base, "below"), n_side(ctx, base, "inside")
        assert a + b + c == n
        out = (f"Against {ref} (Table {label}), the interval of the paired difference lies wholly above 0 for {a} of the {n} candidates, wholly below 0 for {b} of the {n} and includes 0 for {c} of the {n}; "
               f"a score below {ref} (point estimate) for {n_side(ctx, base, 'point_below')} of the {n}.")
        if a:
            out += f" Wholly above 0: {list_side(ctx, base, 'above', d)}."
        if b:
            out += f" Wholly below 0: {list_side(ctx, base, 'below', d)}."
        return out
    return (f"The owner's blend C1 scores {CI(ctx, 'blend|w0.75', 'score', d)}, plane closing C2 {CI(ctx, 'plane|stock', 'score', d)} and the shipped gate R0 {CI(ctx, 'stock|stock', 'score', d)}. "
            f"{side('d_c1', 'the blend')} {side('d_plane', 'plane closing')} "
            f"The nine pure candidates score between {extreme(ctx, 'min', 'pure', d)} and {extreme(ctx, 'max', 'pure', d)}; the nine blended candidates between {extreme(ctx, 'min', 'blended', d)} and {extreme(ctx, 'max', 'blended', d)}. "
            f"A score above the shipped gate (Table {label}): {n_above_gate(ctx)} of the {n} candidates ({list_above_gate(ctx, d)}).")


def gextreme(group: str, which: str, kind: str, d: int = 2) -> str:
    t = rcsv(RO / "group_tables_plain.csv")
    df = t[(t["group"] == group) & (t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all_in_group") & (t["pop"] == "all") & (t["kind"] == "candidate")]
    df = df[df["config"].str.endswith("|w0.75") == (kind == "blended")]
    r = df.loc[df["score"].idxmin() if which == "min" else df["score"].idxmax()]
    return f"`{r['config']}` {iv(r['score'], r['score_lo'], r['score_hi'], d)}"


def GPR(group: str, pop: str, col: str, d: int = 2) -> str:
    t = rcsv(RO / "group_procedures.csv")
    m = t[(t["group"] == group) & (t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all_in_group") & (t["pop"] == pop)]
    if len(m) != 1:
        raise KeyError((group, pop, len(m)))
    v = m.iloc[0][col]
    return f(v, d) if isinstance(v, float) else str(v)


def HJ(key: str, d: int = 2) -> str:
    o = jget("X", f"expectations/height_readout/{key}")
    return iv(o["median"], o["lo"], o["hi"], d)


def truefit(comp: str, d: int = 2) -> str:
    """TRUE x FIT of one composition in the primary context: the three fits in the order E0i, R7, R8 (score [95 %])."""
    return ", ".join(f"{fit} {CI('gtB', f'TRUEfit-{fit}|{comp}', 'score', d)}" for fit in ("E0i", "R7", "R8")) + " (E0i, R7, R8)"


def run12(d: int = 2) -> str:
    """The score of each of the 18 candidates in the candidates' run (run 2) and in the read-out run of run 1, GT masks, rung B, all 46 items."""
    return "; ".join(f"`{c}` {C('gtB', c, 'score', d)} / {C('gtB', c, 'score', d, run=1)}" for c in cand_order())


def run12_ref(d: int = 2) -> str:
    return "; ".join(f"`{c}` {C('gtB', c, 'score', d)} / {C('gtB', c, 'score', d, run=1)}" for c in ("plane|stock", "blend|w0.75", "stock|stock"))


# ------------------------------------------------------------------------------------------------------------------------------ the tables
MAIN_HEAD =["config", "kind", "median ip [95 %]", "median v3b [95 %]", "score [95 %]", "signed ip / v3b", "score minus plane closing [95 %]", "score minus blend [95 %]"]


def main_row(r, label=None, d: int = 2) -> list:
    return [cn(r["config"]), label if label is not None else r["kind"], iv(r["median_ip"], r["lo_ip"], r["hi_ip"], d), iv(r["median_v3b"], r["lo_v3b"], r["hi_v3b"], d),
            iv(r["score"], r["score_lo"], r["score_hi"], d), f"{f(r['signed_ip'], d)} / {f(r['signed_v3b'], d)}", sd(r["d_plane"], r["d_plane_lo"], r["d_plane_hi"], d), sd(r["d_c1"], r["d_c1_lo"], r["d_c1_hi"], d)]


def pick_rows(df: pd.DataFrame, configs: list[str]):
    rows, missing = [], []
    for c in configs:
        m = df[df["config"] == c]
        if len(m) > 1:
            raise KeyError(f"{len(m)} rows for {c}")
        if len(m) == 0:
            missing.append(c)
        else:
            rows.append(m.iloc[0])
    return rows, missing


def b_main(ctx: str, run: int = 2):
    d = rcsv(tabfile(ctx, "all46_all", run))
    rows, missing = pick_rows(d, rows26())
    head = list(MAIN_HEAD)
    if run == 1:
        head[0] = f"config ({RUN1_LABEL})"
    return md(head, [main_row(r) for r in rows]), missing


def b_variants(ctx: str):
    out, per = [], {}
    for var in VAR3:
        rows, mi = pick_rows(rcsv(tabfile(ctx, var)), rows26())
        per[var] = tuple(mi)
        for r in rows:
            out.append([VAR_LABEL[var], cn(r["config"]), iv(r["score"], r["score_lo"], r["score_hi"]), sd(r["d_c1"], r["d_c1_lo"], r["d_c1_hi"])])
    if len(set(per.values())) == 1:                       # the same rows are absent in every population and set
        missing = list(next(iter(per.values())))
    else:
        missing = [f"{VAR_LABEL[v]}: {c}" for v, mi in per.items() for c in mi]
    return md(["population / set", "config", "score [95 %]", "score minus blend [95 %]"], out), missing


def b_inputs():
    X = js(RO / "readouts_a42.json")["inputs"]
    run2 = (S2 / "fit_rows_run2.csv").read_bytes()
    lines = (S2 / "fit_rows_run1.csv").read_bytes().split(b"\n")
    cols = next(_csv.reader([lines[0].decode()]))
    ia = cols.index("arm")
    tf = [ln for ln in lines[1:] if ln and next(_csv.reader([ln.decode()]))[ia].startswith("TRUEfit-")]
    staged = run2 if run2.endswith(b"\n") else run2 + b"\n"
    staged += b"\n".join(tf) + b"\n"
    h_staged = hashlib.sha256(staged).hexdigest()
    assert h_staged == X["rows_sha256"], "the staged input is not the reconstruction from the two committed row files"
    n2, n1 = len(rcsv(S2 / "fit_rows_run2.csv")), len(rcsv(S2 / "fit_rows_run1.csv"))
    assert n2 + len(tf) == n1, "the row counts of the staged input and of run 1 differ"
    checks ={"run1": (S2 / "fit_rows_run1.csv", X["run1_rows_sha256"]), "cand": (S2 / "candidates.json", X["candidates_sha256"]), "scorer": (Path("pipeline/eval/s3f_score.py"), X["scorer_sha256"]),
              "module": (Path("pipeline/eval/s3f_score_readouts.py"), X["module_sha256"])}
    for k, (p, h) in checks.items():
        assert sha(p) == h, f"{p}: sha256 differs from the one recorded in readouts_a42.json"
    rows = [
        ["candidates' run: rows of run 2 followed unchanged by the TRUEfit lines of run 1 (staged copy outside the repository, reconstructed here from the two committed files)", str(n2 + len(tf)), h_staged],
        ["read-out run: `stage2/fit_rows_run1.csv` whole", str(n1), sha(S2 / "fit_rows_run1.csv")],
        ["`stage2/fit_rows_run2.csv`", str(n2), sha(S2 / "fit_rows_run2.csv")],
        ["`stage2/candidates.json` (the 18 frozen candidates)", "-", sha(S2 / "candidates.json")],
        ["`stage2/truefit_rows_run1.csv` (the height read-out)", str(len(rcsv(S2 / "truefit_rows_run1.csv"))), sha(S2 / "truefit_rows_run1.csv")],
        ["`pipeline/eval/s3f_score.py` (the frozen scorer, unchanged since commit bcf8b5ef)", "-", sha("pipeline/eval/s3f_score.py")],
        ["`pipeline/eval/s3f_score_readouts.py` (commit b2706e58)", "-", sha("pipeline/eval/s3f_score_readouts.py")],
    ]
    return md(["input", "rows", "sha256"], rows), []


def b_verdict():
    v = js(S2 / "fit_verdict.json")
    V, P = v["verdict"], v["procedure_primary"]
    ch = V["chain"]
    b = lambda x: str(x).lower()  # noqa: E731
    rows = [
        ["label of section 0.8", f"**{V['label']}**", "verdict/label"],
        ["candidates scored", str(v["n_candidates"]), "n_candidates"],
        ["procedure's pick on all items", f"`{cn(V['chosen_on_gt'])}`", "verdict/chosen_on_gt"],
        ["procedure's picks in the leave-one-category-out folds", fold_counts("V").replace("|", "/"), "procedure_primary/chosen_per_fold"],
        ["procedure score [95 %]", iv(P["score"], P["score_lo"], P["score_hi"]), "procedure_primary/score, score_lo, score_hi"],
        ["median error under iphone_v2 / lidar_v3b", f"{f(P['median']['ip'])} / {f(P['median']['v3b'])}", "procedure_primary/median"],
        ["signed medians under iphone_v2 / lidar_v3b (bias condition; limit 3 % under both)", f"{f(P['signed']['ip'])} / {f(P['signed']['v3b'])}", "procedure_primary/signed"],
        ["procedure score and the blend's score (C1)", f"{f(V['score'])} and {f(V['c1_score'])}", "verdict/score, verdict/c1_score"],
        ["paired difference procedure minus blend [95 %]", sd(V["diff"], V["diff_lo"], V["diff_hi"]), "verdict/diff, diff_lo, diff_hi"],
        ["improves (the interval excludes 0 on the improving side)", b(V["improves"]), "verdict/improves"],
        ["wrong_side (the interval excludes 0 on the other side)", b(V["wrong_side"]), "verdict/wrong_side"],
        ["bias_ok", b(V["bias_ok"]), "verdict/bias_ok"],
        ["chain's masks: chosen arm's score [95 %]; C1's score; difference [95 %] (limit 1 point)", f"{iv(ch['score'], ch['score_lo'], ch['score_hi'])}; {f(ch['ref_score'])}; {sd(ch['diff'], ch['diff_lo'], ch['diff_hi'])}",
         "verdict/chain/score, score_lo, score_hi, ref_score, diff, diff_lo, diff_hi"],
        ["chain_ok", b(V["chain_ok"]), "verdict/chain_ok"],
        ["improves_but_side_condition_failed", b(V["improves_but_side_condition_failed"]), "verdict/improves_but_side_condition_failed"],
        ["in-sample choice and its score (a read-out, not the verdict)", f"`{cn(P['insample_choice'])}`, {f(P['insample_score'])}", "procedure_primary/insample_choice, insample_score"],
    ]
    return md(["quantity", "value", "key in the file"], rows), []


def b_procedures(run: int = 2):
    t = rcsv((R1 if run == 1 else S2) / "fit_procedures.csv")
    rows = []
    for _, r in t.iterrows():
        rows.append([f"{r['masks']} / {r['rung']} / {r['set']} / {r['pop']}", str(int(r["n_scenes"])), str(int(r["folds"])), iv(r["score"], r["score_lo"], r["score_hi"]), f(r["ref_score"]),
                     sd(r["diff_c1"], r["diff_c1_lo"], r["diff_c1_hi"]), f"{f(r['signed_ip'])} / {f(r['signed_v3b'])}", f"`{cn(r['insample_choice'])}`"])
    return md(["context (masks / rung / set / population)", "items", "folds", "procedure score [95 %]", "blend score (C1)", "procedure minus blend [95 %]", "signed ip / v3b", "in-sample choice"], rows), []


def b_ladder():
    comps = ["V_close", "V_mesh", "V_sil"]
    cand = rcsv(S2 / "fit_table_gt_B_all46_all.csv")
    q1, q2, vs = rcsv(CEIL / "q1_tables.csv"), rcsv(CEIL / "q2_tables.csv"), rcsv(S2 / "vsil_tables.csv")
    flt = dict(masks="gt", rung="B", set="all46", pop="all")

    def pick(df, cfg, q=None):
        m = df
        if q is not None:                                      # the ceiling tables hold several contexts in one file; the candidates' table is one context
            for k, v in flt.items():
                m = m[m[k] == v]
            m = m[m["q"] == q]
        m = m[m["config"] == cfg]
        if len(m) != 1:
            raise KeyError((cfg, q, len(m)))
        return m.iloc[0]

    def fmt(comp, cell, fit, r):
        return [comp, cell, fit, cn(r["config"]), iv(r["median_ip"], r["lo_ip"], r["hi_ip"]), iv(r["median_v3b"], r["lo_v3b"], r["hi_v3b"]), iv(r["score"], r["score_lo"], r["score_hi"]), f"{f(r['signed_ip'])} / {f(r['signed_v3b'])}"]

    rows = [fmt("-", "reference: plane closing (C2)", "-", pick(cand, "plane|stock")), fmt("-", "reference: the owner's blend (C1)", "-", pick(cand, "blend|w0.75"))]
    for comp in comps:
        rows.append(fmt(comp, "TRUE x ORACLE", "none", pick(q1 if comp != "V_sil" else vs, f"TRUE|{comp}", "Q1" if comp != "V_sil" else "Q1v")))
        rows.append(fmt(comp, "SAM x ORACLE", "none", pick(q2 if comp != "V_sil" else vs, f"SAM|{comp}", "Q2" if comp != "V_sil" else "Q2v")))
        for fit in ("E0i", "R7", "R8"):
            rows.append(fmt(comp, "TRUE x FIT", fit, pick(cand, f"TRUEfit-{fit}|{comp}")))
        for fit in ("E0i", "R7", "R8"):
            rows.append(fmt(comp, "SAM x FIT (MED over views)", fit, pick(cand, f"{fit}|{comp}|MED")))
    return md(["composition", "ladder cell", "fit", "config", "median ip [95 %]", "median v3b [95 %]", "score [95 %]", "signed ip / v3b"], rows), []


def b_calibrated():
    d = rcsv(tabfile("gtB", "all46_all", 2, True))
    rows, missing = pick_rows(d, rows26())
    out = []
    for r in rows:
        base = main_row(r)
        out.append(base[:6] + [f(r["b_ip"], 3), f(r["b_v3b"], 3)] + base[6:])
    return md(MAIN_HEAD[:6] + ["b ip", "b v3b"] + MAIN_HEAD[6:], out), missing


def b_height():
    t = rcsv(S2 / "fit_height_readout.csv")
    rows = []
    for fit in ("R7", "R8", "E0i"):
        for sensor, sname in (("ip", "iphone_v2"), ("v3b", "lidar_v3b")):
            for q, unit in (("diff_mm", "mm"), ("diff_pct", "%")):
                m = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["sensor"] == sensor) & (t["fit"] == fit) & (t["quantity"] == q)]
                if len(m) != 1:
                    raise KeyError((fit, sensor, q, len(m)))
                r = m.iloc[0]
                rows.append([fit, sname, f"{q} ({unit})", str(int(r["n"])), iv(r["median"], r["median_lo"], r["median_hi"]), f(r["p10"]), f(r["p90"])])
    return md(["fit", "sensor", "quantity", "n", "median [95 %]", "p10", "p90"], rows), []


def b_group(group: str):
    t = rcsv(RO / "group_tables_plain.csv")
    d = t[(t["group"] == group) & (t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all_in_group") & (t["pop"] == "all")]
    rows, missing = pick_rows(d, rows26())
    return md(MAIN_HEAD, [main_row(r) for r in rows]), missing


def b_group_proc():
    t = rcsv(RO / "group_procedures.csv")
    d = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all_in_group") & (t["pop"] == "all")]
    rows = []
    for _, r in d.iterrows():
        rows.append([r["group"], str(int(r["n_scenes"])), str(int(r["folds"])), iv(r["score"], r["score_lo"], r["score_hi"]), f(r["ref_score"]), sd(r["diff_c1"], r["diff_c1_lo"], r["diff_c1_hi"]),
                     f"{f(r['signed_ip'])} / {f(r['signed_v3b'])}", f"`{cn(r['insample_choice'])}`"])
    return md(["group", "scenes", "folds", "procedure score [95 %]", "blend score (C1) of the group", "procedure minus blend [95 %]", "signed ip / v3b", "in-sample choice"], rows), []


def guard_configs() -> list[tuple[str, str]]:
    out = []
    for fit in ("R7", "R8"):
        for comp, agg in (("V_mesh", "MED"), ("V_mesh", "SIL"), ("V_close", "MED"), ("V_sil", "MED")):
            b = f"{fit}|{comp}|{agg}"
            out += [(b, "unguarded"), (f"{b}|guarded", GUARD_LABEL), (f"{b}|w0.75", "unguarded"), (f"{b}|guarded|w0.75", GUARD_LABEL)]
    return out


def b_guard():
    rows = []
    for cfg, label in guard_configs():
        rows.append(main_row(guard_row(cfg), label=label))
    head = list(MAIN_HEAD)
    head[1] = "guard"
    return md(head, rows), []


def b_guard_counts():
    t = rcsv(RO / "guard_counts_by_category.csv")
    return md(["fit", "category", "views replaced by E0i's value"], [[r["fit"], r["category"], str(int(r["views_replaced"]))] for _, r in t.iterrows()]), []


def b_e0i():
    d = e0i_rows()
    rows = []
    for _, r in d.iterrows():
        rows.append([cn(r["arm"]), iv(r["run2_score"], r["run2_score_lo"], r["run2_score_hi"]), iv(r["run1_score"], r["run1_score_lo"], r["run1_score_hi"]),
                     sd(r["d_run2_minus_run1"], r["d_run2_minus_run1_lo"], r["d_run2_minus_run1_hi"])])
    return md(["E0i arm", "run 2 (candidates' E0i, corrected single-wall input): score [95 %]", f"run 1 ({RUN1_LABEL}): score [95 %]", "run 2 minus run 1 [95 %]"], rows), []


def b_run1_verdict():
    v = js(R1 / "fit_verdict.json")
    V, P = v["verdict"], v["procedure_primary"]
    b = lambda x: str(x).lower()  # noqa: E731
    rows = [
        [f"label of the scorer on the rows of run 1 ({RUN1_LABEL}; a read-out, not a verdict)", f"**{V['label']}**", "verdict/label"],
        [f"pick on all items ({RUN1_LABEL})", f"`{cn(V['chosen_on_gt'])}`", "verdict/chosen_on_gt"],
        [f"picks in the leave-one-category-out folds ({RUN1_LABEL})", fold_counts("V1").replace("|", "/"), "procedure_primary/chosen_per_fold"],
        [f"procedure score [95 %] ({RUN1_LABEL})", iv(P["score"], P["score_lo"], P["score_hi"]), "procedure_primary/score, score_lo, score_hi"],
        [f"procedure score and the blend's score (C1) ({RUN1_LABEL})", f"{f(V['score'])} and {f(V['c1_score'])}", "verdict/score, verdict/c1_score"],
        [f"paired difference procedure minus blend [95 %] ({RUN1_LABEL})", sd(V["diff"], V["diff_lo"], V["diff_hi"]), "verdict/diff, diff_lo, diff_hi"],
        [f"signed medians under iphone_v2 / lidar_v3b ({RUN1_LABEL})", f"{f(P['signed']['ip'])} / {f(P['signed']['v3b'])}", "procedure_primary/signed"],
        [f"improves / wrong_side / bias_ok / chain_ok ({RUN1_LABEL})", f"{b(V['improves'])} / {b(V['wrong_side'])} / {b(V['bias_ok'])} / {b(V['chain_ok'])}", "verdict/improves, wrong_side, bias_ok, chain_ok"],
    ]
    return md(["quantity", "value", "key in the file"], rows), []


EXP = "expectations"


def b_exp_statements():
    X = lambda p: jget("X", f"{EXP}/{p}")  # noqa: E731
    rows = [
        ["E1", "A4.2 item 3: the verdict is NULL or WORSE: no candidate's procedure score beats the owner's blend with an interval that excludes 0", "the label is NULL or WORSE and `improves` is false", X("E1_verdict_null_or_worse/verdict")],
        ["E2", "A4.2 item 3: the pure arms that take the shape's own volume (R7 and R8 with V_mesh) score above 15 %", f"each of the four pure V_mesh arms of R7 and R8 (MED, SIL) scores above {f(X('E2_pure_v_mesh_above_15/threshold'), 1)}", X("E2_pure_v_mesh_above_15/verdict")],
        ["E3", "A4.2 item 3: the V_close compositions land within 1.5 points of the blend, on either side", f"each pure V_close arm (E0i, R7, R8; MED) is within {f(X('E3_pure_v_close_within_1_5_of_the_blend/limit'), 1)} of C1, inclusive", X("E3_pure_v_close_within_1_5_of_the_blend/verdict")],
        ["E4", "A4.2 item 3: the blended candidates land within 1 point of plane closing", f"each of the nine blended candidates is within {f(X('E4_blended_within_1_of_plane_closing/limit'), 1)} of C2, inclusive", X("E4_blended_within_1_of_plane_closing/verdict")],
        ["E5", "A4.2 item 3: the guarded read-out improves R7 and R8 with V_mesh by more than 2 points", f"each of the four pure V_mesh arms of R7 and R8 (MED, SIL) improves by more than {f(X('E5_guard_improves_v_mesh_by_more_than_2/threshold'), 1)} (unguarded minus guarded score)", X("E5_guard_improves_v_mesh_by_more_than_2/verdict")],
        ["E6", "A4.2 item 3: the guarded read-out leaves the V_close arms within 0.5 points", f"each pure V_close arm of R7 and R8 (MED) changes by at most {f(X('E6_guard_leaves_v_close_within_0_5/limit'), 1)}", X("E6_guard_leaves_v_close_within_0_5/verdict")],
        ["E7", "A4.2 item 3: in the five inflating categories every pure fitted arm is worse than plane closing", f"each of the nine pure candidates scores strictly above plane closing's score in the five categories ({f(X('E7_five_categories_every_pure_arm_worse_than_plane_closing/plane_closing'))})", X("E7_five_categories_every_pure_arm_worse_than_plane_closing/verdict")],
        ["T1", "section 0.10 (Q3): I expect R1 with the true shape to be below 5 % at rung B", f"`TRUEfit-R7/V_mesh` scores below {f(X('T1_true_x_fit_r7_v_mesh_below_5/threshold'), 1)}", X("T1_true_x_fit_r7_v_mesh_below_5/verdict")],
        ["A3 item 4", "the 8-parameter fit loses height with the true shape, more under lidar_v3b; the 7-parameter fit less (direction and order)", "R8 negative under both sensors, v3b below ip, R7 above R8 under each sensor", X("height_readout/direction_and_order")],
        ["A3 item 4", "the size of the loss: about 0.8 mm / 2 % (iphone_v2) and 2.4 mm / 6 % (lidar_v3b) for the 8-parameter fit", "the predicted value lies inside the interval of the measured median (mm and per cent separately)", X("height_readout/size_verdict")],
    ]
    return md(["id", "expectation (A4.2 item 3 and section 0.10, abbreviated from the planner's text)", "the code's reading (written before the event)", "verdict (the code's)"], rows), []


def b_exp_numbers():
    X = lambda p: jget("X", f"{EXP}/{p}")  # noqa: E731
    rows = []
    e1 = "E1_verdict_null_or_worse"
    rows.append(["E1", f"`{cn(X(e1 + '/picked'))}` (the pick)", "procedure score; paired difference to C1 [95 %]", f"{f(X(e1 + '/score'))}; {sd(X(e1 + '/diff'), X(e1 + '/diff_lo'), X(e1 + '/diff_hi'))}"])
    for k, v in X("E2_pure_v_mesh_above_15/scores").items():
        rows.append(["E2", f"`{cn(k)}`", "score", f(v)])
    for k, v in X("E3_pure_v_close_within_1_5_of_the_blend/differences_to_c1").items():
        rows.append(["E3", f"`{cn(k)}`", "score minus C1", sg(v)])
    for k, v in X("E4_blended_within_1_of_plane_closing/differences_to_c2").items():
        rows.append(["E4", f"`{cn(k)}`", "score minus C2", sg(v)])
    for k, v in X("E5_guard_improves_v_mesh_by_more_than_2/gains").items():
        rows.append(["E5", f"`{cn(k)}`", "gain of the guard (unguarded minus guarded score)", sg(v)])
    for k, v in X("E6_guard_leaves_v_close_within_0_5/differences").items():
        rows.append(["E6", f"`{cn(k)}`", "guarded minus unguarded score", sci(v)])
    for k, v in X("E7_five_categories_every_pure_arm_worse_than_plane_closing/scores").items():
        rows.append(["E7", f"`{cn(k)}`", "score in the five categories", f(v)])
    t1 = "T1_true_x_fit_r7_v_mesh_below_5"
    rows.append(["T1", "`TRUEfit-R7/V_mesh`", "score (the arm of the rule)", f(X(t1 + "/score"))])
    for k, v in X(t1 + "/all_true_x_fit_scores").items():
        rows.append(["T1", f"`{cn(k)}`", "TRUE x FIT score (listed with the rule's arm)", f(v)])
    for k, nm in (("R8_ip", "R8, iphone_v2"), ("R8_v3b", "R8, lidar_v3b")):
        s = X(f"height_readout/size/{k}")
        rows.append(["A3 item 4", nm, "predicted / measured height difference, mm; per cent", f"{f(s['predicted_mm'], 1)} / {f(s['measured_mm'])} mm; {f(s['predicted_pct'], 1)} / {f(s['measured_pct'])} %"])
    return md(["id", "arm", "quantity", "value"], rows), []


BUILDERS = {
    "inputs": lambda: b_inputs(), "verdict": lambda: b_verdict(), "procedures": lambda: b_procedures(),
    "main_gtB": lambda: b_main("gtB"), "main_gtNP": lambda: b_main("gtNP"), "main_samB": lambda: b_main("samB"),
    "var_gtB": lambda: b_variants("gtB"), "var_gtNP": lambda: b_variants("gtNP"), "var_samB": lambda: b_variants("samB"),
    "ladder": lambda: b_ladder(), "calibrated": lambda: b_calibrated(), "height": lambda: b_height(),
    "grp_infl": lambda: b_group("inflating5"), "grp_oth": lambda: b_group("others"), "grp_proc": lambda: b_group_proc(),
    "guard": lambda: b_guard(), "guard_counts": lambda: b_guard_counts(), "e0i": lambda: b_e0i(),
    "run1_main": lambda: b_main("gtB", run=1), "run1_verdict": lambda: b_run1_verdict(),
    "exp_statements": lambda: b_exp_statements(), "exp_numbers": lambda: b_exp_numbers(),
}
_B: dict = {}


def build(name: str):
    if name not in _B:
        _B[name] = BUILDERS[name]()
    return _B[name]


def T(name: str) -> str:
    return build(name)[0].rstrip("\n")


def MISS(name: str) -> str:
    m = build(name)[1]
    return "all 26 rows are present" if not m else "the rows " + ", ".join(f"`{x}`" for x in m) + " are absent from this matrix (not finite on every kept row) and are not filled in"


# ------------------------------------------------------------------------------------------------------------------------------ rendering
ENV = {k: v for k, v in globals().items() if k in (
    "C", "CI", "CD", "SG", "n_side", "list_side", "extreme", "n_above_gate", "list_above_gate", "n_candidates", "J", "JI", "JD", "JS_", "E", "fold_counts", "PR", "HI", "GI", "GD", "E0", "percell", "lad",
    "calplain", "guard_all", "e5_gains", "T", "MISS", "f", "sg", "iv", "sd", "cn", "DESC", "gextreme", "GPR", "HJ", "run12", "run12_ref", "truefit")}


def render(template: str) -> str:
    def sub(m):
        try:
            return str(eval(m.group(1).strip(), {"__builtins__": {"len": len, "str": str, "int": int}}, ENV))
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"placeholder {m.group(1).strip()!r}: {e!r}") from e

    return re.sub(r"\{\{(.+?)\}\}", sub, template, flags=re.S)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--text", type=Path, default=None, help="the template of the section; also writes OUTDIR/section_2_1.md")
    ap.add_argument("--append", type=Path, default=None, help="with --text: rebuild this document as its text in git HEAD plus the section (refuses if HEAD already holds section 2.1)")
    a = ap.parse_args(argv)
    a.outdir.mkdir(parents=True, exist_ok=True)
    for name in BUILDERS:
        text, missing = build(name)
        (a.outdir / f"{name}.md").write_text(text)
        print(f"{name:16s} {text.count(chr(10)) - 2:4d} rows" + (f"   absent rows: {missing}" if missing else ""))
    if a.text:
        out = render(a.text.read_text())
        (a.outdir / "section_2_1.md").write_text(out)
        print(f"section_2_1.md  {out.count(chr(10))} lines")
        if a.append:
            import subprocess
            head = subprocess.run(["git", "show", f"HEAD:{a.append}"], capture_output=True, text=True, check=True).stdout
            if "\n## 2.1 " in head:
                raise SystemExit(f"{a.append} in git HEAD already holds section 2.1: not rebuilt")
            if not head.endswith("\n") or head.endswith("\n\n"):
                raise SystemExit("the document in git HEAD does not end with exactly one line feed")
            a.append.write_text(head + "\n" + out)
            print(f"{a.append}: HEAD text plus section 2.1 ({(head + chr(10) + out).count(chr(10))} lines)")
    print("cells written as n/a:", NA_COUNT[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
