"""PAR/kcal stage K9a3: the path test of the held-out scorer on the 243 objects this track may read, and the leave-one-object-out endpoint Q2x of amendment A5.2.
Written and proved on development objects; the real mode (`loo-score`) has NOT been run when this file is committed.

The scorer of commit 026e8da4 (pipeline/eval/par_kcal_heldout2.py), its runner and the id list are NOT edited; this module imports the scorer's functions (Ctx, load_ids, assemble_objects,
score_objects, compute_all, write_outputs, csv_text, read_csv_rows, check_commit, ...) and the cell, pairing, bootstrap and coverage functions of par_kcal_heldout instead of copying them.

(a) `dry243` (amendment A5.1 item 4).  The scorer's own code path on the 243 objects of version 2's universe in the place of the 102: the ids and origins are the columns `id` and `origin` of the
    frozen results/par_kcal/v2/resid_true_volume.csv (checked with par_kcal_v2.ids_sha256 against par_kcal_v2.ALLOWED_SHA256 and the expected counts per origin); the 102 ids of
    results/par_kcal/heldout2/ids_102.json are a FORBIDDEN list (a request that holds one is refused before the pool is opened); the pool is read only through par_kcal_v2.read_pool_v2 with an
    allow-list equal to the 243 ids, and the reader's ledger must equal them afterwards.  Every file of the output directory results/par_kcal/heldout2/dryrun243/ says
    "path test on development objects, not a result: both versions were fitted on these objects".  Gates (`gates --mode dry243`, written to gates.json with the evidence in evidence/):
    (a) mass and kcal of S, version 1 and version 2 of every object equal the batch commands of the two versions on the same names and volumes; (b) the standard-library recomputation
    results/par_kcal/scripts/k9_indep.py finds 0 mismatches and finds some in a copy with one value changed; (c) a second run is byte-identical; (d) the ledger holds exactly the 243 ids and none
    of the 102; (e) objects and families per row status, and every status that occurs has its cells (R0 has no rows in paired.csv by design: every function is S there).

Command line (from the checkout root, PYTHONPATH = root and root/pipeline; scripts/par_kcal_heldout2x.sh does all of this):
  python -m eval.par_kcal_heldout2x dry243 [--out DIR] [--boot B]
  python -m eval.par_kcal_heldout2x gates --mode dry243 [--dir DIR] [--second-dir DIR2] [--scratch DIR3]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from eval import par_kcal_heldout as H
from eval import par_kcal_heldout2 as S2
from eval import par_kcal_price as P
from eval import par_kcal_v2 as V

ROOT = S2.ROOT
RES = S2.RES
OUT_DIR = S2.OUT_DIR
OUT_DRY243 = OUT_DIR / "dryrun243"
OUT_LOO_DRY = OUT_DIR / "loo_dry243"
OUT_LOO = OUT_DIR / "loo"
MODULE_REL = "pipeline/eval/par_kcal_heldout2x.py"
RUNNER_REL = "scripts/par_kcal_heldout2x.sh"
INDEP_REL = "results/par_kcal/scripts/k9_indep.py"
INDEPX_REL = "results/par_kcal/scripts/k9x_indep.py"
COMMIT_PATHS_X = S2.COMMIT_PATHS + (MODULE_REL, RUNNER_REL, INDEPX_REL)           # the real run's commit check: the scorer's three paths, this module, its runner and its independent check
NOTICE_243 = "path test on development objects, not a result: both versions were fitted on these objects"
TOL = 1e-9                                                                          # tolerance of the batch and byte-level gates, scaled by max(1, |a|, |b|)
SUMS = S2.SUMS


# ============================================================================ helpers =============================================================================
def scaled_diff(a, b) -> float:
    """|a - b| / max(1, |a|, |b|): the scale of the tolerances of the path tests."""
    a, b = float(a), float(b)
    return abs(a - b) / max(1.0, abs(a), abs(b))


def parse_sums(path) -> dict:
    """{file name: sha256} of a SHA256SUMS.txt."""
    return {ln.split()[1]: ln.split()[0] for ln in Path(path).read_text().splitlines() if ln.strip()}


def ledger_gate(ledger, allowed, forbidden, reader: str) -> dict:
    """The reader's ledger (`par_kcal_v2.requested_ids()`) must hold exactly the allowed ids and none of the forbidden (the 102)."""
    ledger, allowed, forbidden = frozenset(ledger), frozenset(allowed), frozenset(forbidden)
    return {"pass": bool(ledger == allowed and not (ledger & forbidden)), "ids_allowed": len(allowed), "ids_requested_from_the_pool_reader": len(ledger),
            "ids_requested_that_are_not_allowed": len(ledger - allowed), "ids_allowed_but_not_requested": len(allowed - ledger),
            "ids_requested_that_are_among_the_102": len(ledger & forbidden), "ids_of_the_102_in_the_list": len(forbidden), "reader": reader}


@dataclass
class CtxX(S2.Ctx):
    """The scorer's context plus the paths and constants of this module (a test points them at made-up files)."""
    resid_path: Path = V.V2_RESID_CSV
    table2_path: Path = V.V2_TABLE_JSON
    allowed_sha256: Optional[str] = V.ALLOWED_SHA256
    expected_counts: Optional[dict] = field(default_factory=lambda: dict(V.EXPECTED_COUNTS))
    out_dry243: Path = OUT_DRY243
    out_loo_dry: Path = OUT_LOO_DRY
    out_loo: Path = OUT_LOO
    commit_paths: tuple = COMMIT_PATHS_X
    runner: Callable = subprocess.run                                               # subprocess runner of the gates (a test injects a fake one)


def load_ids243(ctx) -> dict:
    """The 243 ids of version 2's universe and their origins: the columns `id` and `origin` of the frozen residual file of version 2 (nothing else of it is used here).  The sorted ids must
    hash to `ctx.allowed_sha256` and the origins must count as `ctx.expected_counts` (None switches a check off: a test with made-up ids)."""
    p = Path(ctx.resid_path)
    if not p.is_file():
        raise S2.Refused(f"{p} is missing")
    _, rows = V._read_csv(p)
    ids = [str(r["id"]) for r in rows]
    if len(set(ids)) != len(ids):
        raise S2.Refused(f"{p.name} lists a duplicate id")
    origin = {str(r["id"]): r["origin"] for r in rows}
    got = V.ids_sha256(ids)
    if ctx.allowed_sha256 is not None and got != ctx.allowed_sha256:
        raise S2.Refused(f"the ids of {p.name} have sha256 {got}, the allow-list of version 2 has {ctx.allowed_sha256}")
    cnt = Counter(origin.values())
    if ctx.expected_counts is not None and dict(cnt) != dict(ctx.expected_counts):
        raise S2.Refused(f"{p.name} counts {dict(cnt)} by origin, expected {dict(ctx.expected_counts)}")
    return {"ids": sorted(ids), "origin": origin, "group_of": {i: ("DEV" if o == "development" else o) for i, o in origin.items()}, "sha256_ids": got, "counts": dict(cnt),
            "file_sha256": H.sha256_file(p)}


def extra_inputs(ctx) -> tuple:
    """Files hashed into run.json besides those of the scorer: this module, its runner, the frozen residual file, both independent checks."""
    root = Path(ctx.root)
    return (Path(__file__), root / RUNNER_REL, Path(ctx.resid_path), root / INDEP_REL, root / INDEPX_REL)


def outputs_present(outdir, names) -> list:
    return [n for n in (*names, SUMS) if (Path(outdir) / n).exists()]


# ============================================================================ (a) the path test on the 243 ========================================================
def run_dry243(ctx, out: str = "") -> int:
    """`dry243`: the scorer's code path (S2.run_dry) on the 243 objects of version 2's universe; the 102 ids are forbidden.  Exit status 0 when the ledger gate passes."""
    fz, ginfo = ctx.guards()
    a243 = load_ids243(ctx)
    ids_doc = S2.load_ids(ctx)                                                       # the 102: sha256 against the code, none of them in heldout_ids.json
    ids102 = frozenset(ids_doc["ids"])
    if ids102 & set(a243["ids"]):
        raise S2.Refused("one of the 243 ids is among the 102 ids: the path test stops")
    pricers = ctx.pricers()
    objs, left = S2.assemble_objects(a243["ids"], a243["group_of"], ctx, forbidden=ids102)
    ledger = V.requested_ids()
    gd = ledger_gate(ledger, a243["ids"], ids102, "par_kcal_v2.read_pool_v2 with the 243 ids as allow-list, the 102 ids as forbidden list; its ledger requested_ids() is compared here")
    res = S2.compute_all(objs, left, pricers, fz, ctx.boot)
    extra = {"ids243": {"source": S2._rel(ctx, ctx.resid_path), "file_sha256": a243["file_sha256"], "sha256_of_sorted_ids": a243["sha256_ids"], "counts_by_origin": a243["counts"],
                        "role": "the allow-list of the pool reader (version 2's universe)"},
             "forbidden_list": {"file": S2._rel(ctx, ctx.ids_path), "count": len(ids102), "role": "the 102 ids: a request that holds one is refused before the pool is opened"},
             "gates_internal": {"g_d": gd}}
    info = S2._info(ctx, "dry243", ginfo, ids_doc, ledger, res, extra)
    info["inputs_sha256"] = S2.input_hashes(ctx, extra=extra_inputs(ctx))
    outdir = Path(out) if out else Path(ctx.out_dry243)
    sums = S2.write_outputs(outdir, res, NOTICE_243, info, once=False)
    print(f"dry run on the 243 development objects ({NOTICE_243}) written to {outdir}; ledger gate {gd['pass']}")
    for n, h in sums.items():
        print(f"{h}  {n}")
    return 0 if gd["pass"] else 1


# ============================================================================ the gates ============================================================================
def _py(*args, runner=subprocess.run, isolated: bool = False, cwd=None) -> tuple:
    """(exit status, stdout + stderr) of a python subprocess (a module with -m or a script path)."""
    cmd = [sys.executable] + (["-I"] if isolated else []) + [str(a) for a in args]
    r = runner(cmd, cwd=str(cwd or ROOT), capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def parse_indep(text: str) -> dict:
    m = re.search(r"(\d+) checks, (\d+) mismatches", text or "")
    return {"checks": int(m.group(1)), "mismatches": int(m.group(2))} if m else {"checks": None, "mismatches": None}


def change_csv_value(path, column: str, fn: Callable, row: int = 0) -> tuple:
    """Changes the value of `column` in the first data row (from `row` on) where it is not empty, in place; '#' notice lines are kept.  Returns (row index, old text, new text)."""
    lines = Path(path).read_text().splitlines(keepends=True)
    data = [i for i, ln in enumerate(lines) if not ln.startswith("#")]
    hdr = next(csv.reader([lines[data[0]]]))
    k = hdr.index(column)
    for j in range(row, len(data) - 1):
        i = data[1 + j]
        cells = next(csv.reader([lines[i]]))
        if cells[k] != "":
            old, new = cells[k], fn(cells[k])
            cells[k] = new
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerow(cells)
            lines[i] = buf.getvalue()
            Path(path).write_text("".join(lines))
            return j, old, new
    raise ValueError(f"{path}: no non-empty value in column {column}")


def gate_indep(outdir, script, root, scratch, edits, runner=subprocess.run) -> tuple:
    """Gate (b): the independent recomputation finds 0 mismatches in `outdir` and some in a copy of it in which one value of objects.csv and one count of cells.csv are changed (`edits`: (file,
    column, function)).  Returns (gate dict, clean output, tampered output)."""
    rc, txt = _py(script, "--dir", outdir, "--root", root, runner=runner, isolated=True)
    clean = {"exit_status": rc, **parse_indep(txt)}
    tam_dir = Path(scratch) / "tamper"
    if tam_dir.exists():
        shutil.rmtree(tam_dir)
    shutil.copytree(outdir, tam_dir, ignore=shutil.ignore_patterns("evidence", "gates.json"))
    changes = []
    for fname, col, fn in edits:
        j, old, new = change_csv_value(tam_dir / fname, col, fn)
        changes.append({"file": fname, "column": col, "row": j, "old": old, "new": new})
    rc2, txt2 = _py(script, "--dir", tam_dir, "--root", root, runner=runner, isolated=True)
    tam = {"exit_status": rc2, **parse_indep(txt2)}
    ok = bool(rc == 0 and clean["mismatches"] == 0 and (clean["checks"] or 0) > 0 and rc2 != 0 and (tam["mismatches"] or 0) > 0)
    return {"pass": ok, "script": str(Path(script).name), "clean": clean, "tampered_copy": tam, "changes_in_the_copy": changes}, txt, txt2


def gate_second_run(outdir, second_dir, cmd: list, files, runner=subprocess.run) -> dict:
    """Gate (c): a second run (a subprocess of this module's own command `cmd`, run into `second_dir` unless that already holds a SHA256SUMS.txt) must give the same bytes in every file."""
    second_dir = Path(second_dir)
    ran = None
    if not (second_dir / SUMS).is_file():
        rc, txt = _py("-m", "eval.par_kcal_heldout2x", *cmd, "--out", second_dir, runner=runner)
        ran = {"exit_status": rc, "tail": txt.strip().splitlines()[-1:] or []}
    if not (second_dir / SUMS).is_file():
        return {"pass": False, "second_run": ran, "what": "the second run wrote no SHA256SUMS.txt"}
    first, second = parse_sums(Path(outdir) / SUMS), parse_sums(second_dir / SUMS)
    same_bytes = {n: (Path(outdir) / n).read_bytes() == (second_dir / n).read_bytes() for n in sorted(first) if (second_dir / n).is_file() and (Path(outdir) / n).is_file()}
    return {"pass": bool(first == second and set(first) == set(files) and len(same_bytes) == len(first) and all(same_bytes.values())), "files_compared": len(first),
            "differing": sorted(n for n in first if first[n] != second.get(n)), "second_run": ran,
            "what": "a second run into another directory: sha256 of every output file (run.json included: it carries no clock) and the bytes equal"}


def gate_verify(runner=subprocess.run) -> tuple:
    """`par_kcal_heldout verify` (version 1, 17 files) and `par_kcal_v2 verify` (version 2, 13 files)."""
    rc1, t1 = _py("-m", "eval.par_kcal_heldout", "verify", runner=runner)
    rc2, t2 = _py("-m", "eval.par_kcal_v2", "verify", runner=runner)
    ok = bool(rc1 == 0 and rc2 == 0 and "FREEZE.json valid" in t1 and "FREEZE_V2.json OK" in t2)
    return {"pass": ok, "par_kcal_heldout_verify": t1.strip()[:300], "par_kcal_v2_verify": t2.strip()[:300]}, t1, t2


def _col(name):
    return lambda b: b[name]


def _s_kcal(e):
    """kcal of the shipped rule from a batch row: the E0 / E1 value per 100 g times the shipped mass / 100 (the batch output has no column for it)."""
    def f(b):
        k, m = b[f"kcal100_{e}"], b["shipped_mass_g"]
        return "" if (k == "" or m == "") else repr(float(k) * float(m) / 100.0)
    return f


def compare_batch(rows, batch_rows, numeric, strings=()) -> dict:
    """Every object row against the row of a batch output with the same id.  `numeric`: (label, getter on the batch row, object column), compared at TOL scaled by max(1, |a|, |b|), an empty text
    on both sides is equal; `strings`: the same for exact text."""
    by_id = {r["id"]: r for r in rows}
    worst, n, ns, bad, seen = 0.0, 0, 0, [], set()
    for b in batch_rows:
        r = by_id.get(b["id"])
        if r is None:
            bad.append(f"batch row {b['id']} is not an object")
            continue
        seen.add(b["id"])
        for label, get, ok in numeric:
            x, y = get(b), r[ok]
            if x == "" or y == "":
                if x != y:
                    bad.append(f"{b['id']}.{label}: {x!r} vs {y!r}")
                continue
            n += 1
            d = scaled_diff(x, y)
            worst = max(worst, d)
            if d > TOL:
                bad.append(f"{b['id']}.{label}: {x} vs {y}")
        for label, get, ok in strings:
            ns += 1
            if get(b) != r[ok]:
                bad.append(f"{b['id']}.{label}: {get(b)!r} vs {r[ok]!r}")
    return {"pass": bool(not bad and len(batch_rows) == len(rows) and seen == set(by_id)), "objects": len(rows), "batch_rows": len(batch_rows), "values_compared": n, "text_values_compared": ns,
            "max_scaled_difference": worst, "tolerance": TOL, "mismatches": bad[:10], "columns": [t[0] for t in numeric] + [t[0] for t in strings]}


NUMERIC_V2 = (("mass_g vs mass_F2", _col("mass_g"), "mass_F2"), ("kcal_e0 vs kcal_e0_F2", _col("kcal_e0"), "kcal_e0_F2"), ("kcal_e1 vs kcal_e1_F2", _col("kcal_e1"), "kcal_e1_F2"),
              ("density_g_ml vs d_F2", _col("density_g_ml"), "d_F2"), ("shipped_mass_g vs mass_S", _col("shipped_mass_g"), "mass_S"),
              ("kcal100_e0 x shipped_mass_g / 100 vs kcal_e0_S", _s_kcal("e0"), "kcal_e0_S"), ("kcal100_e1 x shipped_mass_g / 100 vs kcal_e1_S", _s_kcal("e1"), "kcal_e1_S"))
STRINGS_V2 = (("density_source vs src_F2", _col("density_source"), "src_F2"), ("resolve_step vs step_F2", _col("resolve_step"), "step_F2"), ("row_n vs row_n_F2", _col("row_n"), "row_n_F2"))
NUMERIC_V1 = (("mass_g vs mass_F1", _col("mass_g"), "mass_F1"), ("kcal_e0 vs kcal_e0_F1", _col("kcal_e0"), "kcal_e0_F1"), ("kcal_e1 vs kcal_e1_F1", _col("kcal_e1"), "kcal_e1_F1"),
              ("density_g_ml vs d_F1", _col("density_g_ml"), "d_F1"), ("shipped_mass_g vs mass_S", _col("shipped_mass_g"), "mass_S"),
              ("kcal100_e0 x shipped_mass_g / 100 vs kcal_e0_S", _s_kcal("e0"), "kcal_e0_S"), ("kcal100_e1 x shipped_mass_g / 100 vs kcal_e1_S", _s_kcal("e1"), "kcal_e1_S"))
STRINGS_V1 = (("density_source vs src_F1", _col("density_source"), "src_F1"), ("row_n vs row_n_F1", _col("row_n"), "row_n_F1"))


def gate_batch(rows, scratch, evidence, runner=subprocess.run) -> dict:
    """Gate (a): the batch commands of version 2 and version 1 (`par_kcal_v2 price-csv --version 2|1`) on the names and volumes of the objects; S, F1 and F2 of every object against them."""
    scratch, evidence = Path(scratch), Path(evidence)
    scratch.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    inp = scratch / "batch_in.csv"
    with open(inp, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "name", "volume_ml"])
        for r in rows:
            w.writerow([r["id"], r["name"], r["volume_ml"]])
    out, res = {}, {}
    for v in (2, 1):
        o = scratch / f"batch_out_v{v}.csv"
        rc, txt = _py("-m", "eval.par_kcal_v2", "price-csv", "--version", v, "--in", inp, "--out", o, runner=runner)
        res[v] = {"exit_status": rc, "log": txt.strip()[-300:]}
        out[v] = S2.read_csv_rows(o) if rc == 0 and o.is_file() else []
        if o.is_file():
            shutil.copyfile(o, evidence / o.name)
    shutil.copyfile(inp, evidence / inp.name)
    g2 = compare_batch(rows, out[2], NUMERIC_V2, STRINGS_V2)
    g1 = compare_batch(rows, out[1], NUMERIC_V1, STRINGS_V1)
    return {"pass": bool(g2["pass"] and g1["pass"] and res[2]["exit_status"] == 0 and res[1]["exit_status"] == 0), "version_2": g2, "version_1": g1, "commands": res,
            "what": "S, F1 and F2 (mass, kcal E0 and E1, density, source, step, row count) of every object against the batch command of the two versions on the same name and volume"}


def status_table(rows, cells, paired, cov, pair_strata=None, strata=None) -> dict:
    """Gate (e): objects, categories, families and cells per row status.  Every status that occurs must have cells and coverage rows (and paired rows for the strata of `pair_strata`,
    default par_kcal_heldout2.PAIRS: R12 and R2); R0 has no paired rows in the scorer by design (every function is S there); R1 has no stratum at all and must not occur."""
    pair_strata = S2.PAIRS if pair_strata is None else pair_strata
    strata = S2.STRATA if strata is None else strata
    out, problems = {}, []
    for s in S2.STATUSES:
        sel = [r for r in rows if r["status"] == s]
        out[s] = {"objects": len(sel), "categories": len({r["category"] for r in sel}), "families": len({r["family"] for r in sel}), "mass_ok_objects": sum(1 for r in sel if r["mass_ok"] == "1"),
                  "cells_rows": sum(1 for c in cells if c["stratum"] == s), "coverage_rows": sum(1 for c in cov if c["stratum"] == s), "paired_rows": sum(1 for c in paired if c["stratum"] == s)}
        if sel and s in pair_strata and out[s]["paired_rows"] == 0:
            problems.append(f"{s}: no paired rows")
        if sel and s in strata and (out[s]["cells_rows"] == 0 or out[s]["coverage_rows"] == 0):
            problems.append(f"{s}: no cells or no coverage rows")
        if sel and s not in strata:
            problems.append(f"{s} occurs but has no stratum")
    return {"pass": not problems, "by_status": out, "problems": problems,
            "note": "a status that occurs has cells and coverage rows (and paired rows where the scorer pairs it); R0 has no rows in the scorer's paired.csv by design (every function is S there): not a failure; "
                    "a status that does not occur has no cells"}


def same_rows_gate(rows_a, rows_b, label: str, skip=("family",)) -> dict:
    """Every object of `rows_b` (a committed run) is in `rows_a` with equal text in every column of `rows_b` except those of `skip` (the family LABEL depends on the categories present in
    the universe: the partition of the objects into families does not)."""
    by = {r["id"]: r for r in rows_a}
    bad, n = [], 0
    for r in rows_b:
        a = by.get(r["id"])
        if a is None:
            bad.append(f"{r['id']} missing")
            continue
        for k, v in r.items():
            if k not in skip:
                n += 1
                if a.get(k) != v:
                    bad.append(f"{r['id']}.{k}: {a.get(k)!r} vs {v!r}")
    return {"pass": not bad, "objects_compared": len(rows_b), "values_compared": n, "columns_skipped": list(skip), "mismatches": bad[:10], "what": label}


def gates_dry243(a, ctx) -> int:
    d = Path(a.dir) if a.dir else Path(ctx.out_dry243)
    scratch = Path(a.scratch) if a.scratch else Path(tempfile.mkdtemp(prefix="k9x_gates_"))
    scratch.mkdir(parents=True, exist_ok=True)
    second = Path(a.second_dir) if a.second_dir else scratch / "second_dry243"
    ev = d / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    run = json.loads((d / "run.json").read_text())
    rows = S2.read_csv_rows(d / "objects.csv")
    cells, paired, cov = (S2.read_csv_rows(d / n) for n in ("cells.csv", "paired.csv", "coverage.csv"))
    g = {"notice": NOTICE_243, "mode": "dry243"}
    g["g_a"] = gate_batch(rows, scratch, ev, ctx.runner)
    g["g_b"], t_clean, t_tam = gate_indep(d, Path(ctx.root) / INDEP_REL, ctx.root, scratch, [("objects.csv", "mass_F2", lambda x: repr(float(x) * 1.01)), ("cells.csv", "n", lambda x: str(int(x) + 1))],
                                          ctx.runner)
    (ev / "indep.txt").write_text(t_clean)
    (ev / "indep_tamper.txt").write_text(t_tam)
    g["g_c"] = gate_second_run(d, second, ["dry243"], S2.OUTPUT_FILES, ctx.runner)
    if (second / SUMS).is_file():
        shutil.copyfile(second / SUMS, ev / "second_run_SHA256SUMS.txt")
    g["g_d"] = run["gates_internal"]["g_d"]
    g["g_e"] = status_table(rows, cells, paired, cov)
    g["verify"], t1, t2 = gate_verify(ctx.runner)
    (ev / "verify_v1.txt").write_text(t1)
    (ev / "verify_v2.txt").write_text(t2)
    c59 = Path(ctx.committed_dir).parent / "heldout2" / "dryrun" / "objects.csv" if ctx.committed_dir else None
    if c59 is not None and c59.is_file():
        g["extra_the_59_stand_ins"] = same_rows_gate(rows, S2.read_csv_rows(c59), "the rows of the 59 stand-ins of the committed dry run (dryrun/objects.csv) equal their rows in this run, column by column")
    keys = ("g_a", "g_b", "g_c", "g_d", "g_e", "verify") + (("extra_the_59_stand_ins",) if "extra_the_59_stand_ins" in g else ())
    g["all_pass"] = bool(all(g[k]["pass"] for k in keys))
    (d / "gates.json").write_bytes(H.jdump(g).encode("utf-8"))
    print(json.dumps({k: g[k]["pass"] for k in keys}), "all_pass", g["all_pass"])
    return 0 if g["all_pass"] else 1


# ============================================================================ command line ========================================================================
def main(argv=None, ctx=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dry243", help="the scorer's code path on the 243 objects of version 2's universe (path test, not a result)")
    d.add_argument("--out", default="")
    d.add_argument("--boot", type=int, default=S2.B_BOOT)
    g = sub.add_parser("gates", help="the gates of a dry mode")
    g.add_argument("--mode", choices=("dry243",), required=True)
    g.add_argument("--dir", default="")
    g.add_argument("--second-dir", default="")
    g.add_argument("--scratch", default="")
    a = ap.parse_args(argv)
    ctx = ctx or CtxX()
    try:
        if a.cmd == "dry243":
            ctx.boot = a.boot
            return run_dry243(ctx, a.out)
        return gates_dry243(a, ctx)
    except (S2.Refused, H.FreezeError, PermissionError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
