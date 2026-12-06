"""Compare the part files of the same scene computed in two environments (track MAIN/s3dfit, stage 1e; docs/S3D_FIT_METHODS.md 3.8 item 5), and print NO value of a part.

Inside one environment a part is a function of (family, seed) alone (`tools.s3dfit_part_compare`: text equality except the two wall-clock columns); across the cluster's environment and this machine's, small numerical
differences are expected.  For two part files of one scene this tool reports, per column (the wall-clock columns `time_s` and `task_s` are ignored): the largest absolute and the largest relative difference, the share of
cells that differ, and a few counts.  A report holds differences and counts only, never a cell of either file: no value, no string.

    PYTHONPATH=pipeline python3 -m tools.s3dfit_env_compare A.csv B.csv [--json out.json]
    PYTHONPATH=pipeline python3 -m tools.s3dfit_env_compare --local-dir results/s3dfit/synth/parts --cluster-dir results/s3dfit/synth/parts_cluster \
        --tasks results/s3dfit/synth/cluster_tasks_A.tsv [--provenance results/s3dfit/synth/parts_provenance.tsv] --json results/s3dfit/synth/determinism/env_compare.json

Definitions (per column, over the rows that both files have, matched by position; the two files of a scene have the same rows in the same order):
  * numeric column = every non-empty cell of both files parses as a number.  A cell differs when the two numbers are not equal (nan equals nan; nan against a number, or an empty cell against a number, counts as a
    difference of its own: `n_nan_mismatch`, no abs / rel).  abs = |a - b|; rel = |a - b| / max(|a|, |b|) (0 when both are 0).  `n_text_only` = cells with equal numbers and different text (the way a number is written).
  * text column = anything else; a cell differs when the two strings differ; no abs / rel.
  * share = cells that differ / cells compared.
In the directory mode a scene is compared when its file is in both directories, it is listed in the tasks file, and the file of the local directory is NOT the cluster's own copy (the provenance file says `cluster`, or the
two files are byte-identical): the local directory then holds the cluster's part for that scene and there is nothing to compare.  Exit 0 always when the files can be read, 2 when a file is missing.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

TIME_COLUMNS = ("time_s", "task_s")


def read_part(path: Path) -> tuple[list[str], list[list[str]]]:
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def _num(s: str):
    """float of a cell, None for an empty cell, raises ValueError for text."""
    s = s.strip()
    if s == "":
        return None
    return float(s)


def compare_parts(a: Path, b: Path) -> dict:
    """The report of two parts of one scene: counts and differences only."""
    ha, ra = read_part(a)
    hb, rb = read_part(b)
    n = min(len(ra), len(rb))
    ia = {c: i for i, c in enumerate(ha)}
    ib = {c: i for i, c in enumerate(hb)}
    common = [c for c in ha if c in ib and c not in TIME_COLUMNS]
    out = {"columns_a": len(ha), "columns_b": len(hb), "columns_compared": len(common), "only_in_a": sorted(set(ha) - set(hb)), "only_in_b": sorted(set(hb) - set(ha)),
           "rows_a": len(ra), "rows_b": len(rb), "rows_compared": n, "time_columns_ignored": [c for c in TIME_COLUMNS if c in ia or c in ib]}
    cols = {}
    tot_cells = tot_diff = 0
    for c in common:
        xa = [r[ia[c]] if ia[c] < len(r) else "" for r in ra[:n]]
        xb = [r[ib[c]] if ib[c] < len(r) else "" for r in rb[:n]]
        try:
            va = [_num(s) for s in xa]
            vb = [_num(s) for s in xb]
            numeric = True
        except ValueError:
            numeric = False
        st = {"kind": "numeric" if numeric else "text", "n_cells": n}
        n_diff = 0
        if numeric:
            max_abs = max_rel = 0.0
            n_nan_mm = n_text_only = 0
            for sa, sb, u, v in zip(xa, xb, va, vb):
                if u is None or v is None or math.isnan(u) or math.isnan(v):
                    if (u is None) != (v is None) or (u is not None and v is not None and math.isnan(u) != math.isnan(v)):
                        n_diff += 1
                        n_nan_mm += 1
                    elif sa != sb:
                        n_text_only += 1                                              # empty against empty, or nan against nan: the same value
                    continue
                if u == v:
                    if sa != sb:
                        n_text_only += 1
                    continue
                n_diff += 1
                d = abs(u - v)
                if math.isinf(u) or math.isinf(v):
                    d = float("inf")
                m = max(abs(u), abs(v))
                max_abs = max(max_abs, d)
                max_rel = max(max_rel, d / m if m > 0 else 0.0)
            st.update({"n_differ": n_diff, "share_differ": n_diff / n if n else 0.0, "max_abs": max_abs, "max_rel": max_rel, "n_nan_mismatch": n_nan_mm, "n_text_only": n_text_only})
        else:
            n_diff = sum(1 for sa, sb in zip(xa, xb) if sa != sb)
            st.update({"n_differ": n_diff, "share_differ": n_diff / n if n else 0.0})
        cols[c] = st
        tot_cells += n
        tot_diff += n_diff
    out["columns"] = cols
    out["n_cells"] = tot_cells
    out["n_cells_differ"] = tot_diff
    out["share_cells_differ"] = tot_diff / tot_cells if tot_cells else 0.0
    out["identical_apart_from_time_columns"] = bool(tot_diff == 0 and len(ra) == len(rb) and not out["only_in_a"] and not out["only_in_b"])
    return out


def pool(reports: dict[str, dict]) -> dict:
    """Per column over the compared scenes: the largest abs and rel difference, the pooled share of differing cells, the number of scenes in which the column differs; and the same over all cells."""
    cols: dict[str, dict] = {}
    tot_cells = tot_diff = 0
    for rep in reports.values():
        tot_cells += rep["n_cells"]
        tot_diff += rep["n_cells_differ"]
        for c, st in rep["columns"].items():
            p = cols.setdefault(c, {"kind": st["kind"], "n_cells": 0, "n_differ": 0, "n_scenes_differ": 0, "max_abs": 0.0, "max_rel": 0.0, "n_nan_mismatch": 0, "n_text_only": 0})
            p["n_cells"] += st["n_cells"]
            p["n_differ"] += st["n_differ"]
            p["n_scenes_differ"] += 1 if st["n_differ"] else 0
            if st["kind"] == "numeric":
                p["max_abs"] = max(p["max_abs"], st["max_abs"])
                p["max_rel"] = max(p["max_rel"], st["max_rel"])
                p["n_nan_mismatch"] += st["n_nan_mismatch"]
                p["n_text_only"] += st["n_text_only"]
            elif p["kind"] != st["kind"]:
                p["kind"] = "mixed"
    for p in cols.values():
        p["share_differ"] = p["n_differ"] / p["n_cells"] if p["n_cells"] else 0.0
    return {"n_scenes": len(reports), "n_cells": tot_cells, "n_cells_differ": tot_diff, "share_cells_differ": tot_diff / tot_cells if tot_cells else 0.0, "columns": cols}


def read_tasks(path: Path) -> list[str]:
    """The scenes (names `<family>_<seed>`) of a cluster task list (`family<TAB>seed` per line)."""
    return [f"{ln.split(chr(9))[0]}_{ln.split(chr(9))[1]}" for ln in path.read_text().splitlines() if ln.strip()]


def read_provenance_sources(path: Path | None) -> dict[str, str]:
    """scene -> source ('local' or 'cluster') of the file in the local part directory, from the provenance file (columns `scene` and `source` by name; the first line of each scene wins)."""
    src: dict[str, str] = {}
    if path is None or not path.exists():
        return src
    lines = path.read_text().splitlines()
    if not lines:
        return src
    head = lines[0].split("\t")
    i_scene, i_src = head.index("scene"), head.index("source")
    for ln in lines[1:]:
        f = ln.split("\t")
        if len(f) > max(i_scene, i_src) and f[i_scene] not in src:
            src[f[i_scene]] = f[i_src]
    return src


def compare_dirs(local_dir: Path, cluster_dir: Path, tasks: Path, provenance: Path | None = None) -> dict:
    scenes = read_tasks(tasks)
    src = read_provenance_sources(provenance)
    reports, skipped = {}, {}
    for sc in scenes:
        la, cb = local_dir / f"{sc}.csv", cluster_dir / f"{sc}.csv"
        if not la.exists() or not cb.exists():
            skipped[sc] = "no part in the local directory" if not la.exists() else "no cluster part"
            continue
        if src.get(sc) == "cluster" or la.read_bytes() == cb.read_bytes():
            skipped[sc] = "the local directory holds the cluster's own part"
            continue
        reports[sc] = compare_parts(la, cb)
    return {"scenes_compared": sorted(reports), "n_scenes_compared": len(reports), "skipped": {k: v for k, v in sorted(skipped.items())}, "pooled": pool(reports), "per_scene": {k: reports[k] for k in sorted(reports)},
            "definitions": "see the docstring of pipeline/tools/s3dfit_env_compare.py; no value of a part is in this file"}


def summary_line(rep: dict) -> str:
    return (f"rows {rep['rows_a']} / {rep['rows_b']}, columns compared {rep['columns_compared']}, cells {rep['n_cells']}, differing cells {rep['n_cells_differ']} (share {rep['share_cells_differ']:.3g}), "
            f"columns with a difference {sum(1 for st in rep['columns'].values() if st['n_differ'])}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path, nargs="?")
    ap.add_argument("b", type=Path, nargs="?")
    ap.add_argument("--local-dir", type=Path)
    ap.add_argument("--cluster-dir", type=Path)
    ap.add_argument("--tasks", type=Path)
    ap.add_argument("--provenance", type=Path)
    ap.add_argument("--json", type=Path)
    x = ap.parse_args(argv)
    if x.local_dir is not None:
        if x.cluster_dir is None or x.tasks is None:
            print("--local-dir needs --cluster-dir and --tasks", file=sys.stderr)
            return 2
        res = compare_dirs(x.local_dir, x.cluster_dir, x.tasks, x.provenance)
        if x.json:
            x.json.parent.mkdir(parents=True, exist_ok=True)
            tmp = x.json.with_name(f".{x.json.name}.tmp")
            tmp.write_text(json.dumps(res, indent=1) + "\n")
            tmp.replace(x.json)
        p = res["pooled"]
        print(f"{res['n_scenes_compared']} scenes compared, {len(res['skipped'])} skipped; cells {p['n_cells']}, differing {p['n_cells_differ']} (share {p['share_cells_differ']:.3g})")
        return 0
    if x.a is None or x.b is None or not x.a.exists() or not x.b.exists():
        print("a file is missing", file=sys.stderr)
        return 2
    rep = compare_parts(x.a, x.b)
    if x.json:
        x.json.parent.mkdir(parents=True, exist_ok=True)
        x.json.write_text(json.dumps(rep, indent=1) + "\n")
    print(summary_line(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
