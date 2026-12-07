"""Development check of the adapter (eval.c2_s18_adapt) against the committed rehearsal (results/s18/): `tables` builds the adapter's tables from the arm scorer's joined rows on development rows
(eval.c2_s18_armdev) and compares them with the builder's tables of the rehearsal (results/s18/dev_<step>/<root>/); `readouts` compares what eval.c2_s18 computed from the adapter's tables with the
committed gates and read-outs (results/s18/<step>/<root>/).  Every difference is listed with both values.  Steps: fit = the plates outside the HOLD families (val: all plates), all = every plate.
    python3 -m eval.c2_s18_adapt_check tables --armdev DIR --builder results/s18 --out TABLES --json FILE      (TABLES must not exist)
    python3 -m eval.c2_s18_adapt_check readouts --run-root DIR --committed results/s18 --json FILE"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import c2_s18_adapt as A

COMBOS = (("fit", "val"), ("fit", "main"), ("fit", "v3b_nom"), ("all", "main"), ("all", "v3b_nom"))
READOUTS = ("readout_counts", "readout_cpg", "readout_items", "readout_plates", "readout_tally", "readout_tally_detail", "readout_unpriced")


def _num(s: pd.Series):
    n = pd.to_numeric(s.where(s.astype(str).str.strip() != "", np.nan), errors="coerce")
    return n if (n.notna() | s.isna() | (s.astype(str).str.strip() == "")).all() else None


def compare_frames(a: pd.DataFrame, b: pd.DataFrame, keys, label: str, tol: float = 1e-9, ex: int = 6) -> dict:
    """a = the adapter's, b = the builder's / the committed one.  Rows are matched on `keys`; per column: cells equal as numbers (exactly / within tol relative) or as text, and the differences."""
    a = a.astype(str).set_index(list(keys))
    b = b.astype(str).set_index(list(keys))
    common = a.index.intersection(b.index)
    rec = {"label": label, "rows_adapter": len(a), "rows_other": len(b), "rows_only_in_adapter": [list(map(str, k)) if isinstance(k, tuple) else [str(k)] for k in a.index.difference(b.index)[:ex]],
           "n_only_in_adapter": int(len(a.index.difference(b.index))), "n_only_in_other": int(len(b.index.difference(a.index))),
           "columns_only_in_adapter": [c for c in a.columns if c not in b.columns], "columns_only_in_other": [c for c in b.columns if c not in a.columns], "columns": {}}
    for c in [c for c in a.columns if c in b.columns]:
        x, y = a.loc[common, c], b.loc[common, c]
        xn, yn = _num(x), _num(y)
        if xn is not None and yn is not None:
            same = (xn == yn) | (xn.isna() & yn.isna())
            close = same | ((xn - yn).abs() <= tol * np.maximum(1.0, yn.abs()))
            bad = ~close
            rec["columns"][c] = {"cells": int(len(x)), "exact": int(same.sum()), "within_tol": int(close.sum() - same.sum()), "different": int(bad.sum())}
        else:
            bad = x != y
            rec["columns"][c] = {"cells": int(len(x)), "exact": int((~bad).sum()), "within_tol": 0, "different": int(bad.sum())}
        if bad.any():
            rec["columns"][c]["examples"] = [{"key": [str(k) for k in (i if isinstance(i, tuple) else (i,))], "adapter": x.loc[i], "other": y.loc[i]} for i in list(bad[bad].index[:ex])]
    rec["identical"] = bool(not rec["n_only_in_adapter"] and not rec["n_only_in_other"] and not rec["columns_only_in_adapter"] and not rec["columns_only_in_other"] and all(v["different"] == 0 for v in rec["columns"].values()))
    return rec


def tables_check(armdev: Path, builder: Path, out: Path, log=print) -> dict:
    if out.exists():
        raise SystemExit(f"REFUSED: {out} exists")
    res = {"armdev_producer": json.loads((armdev / "producer.json").read_text()), "combos": {}}
    for step, root in COMBOS:
        raw = out / "raw" / root
        if not raw.exists():
            A.adapt(armdev / "joined", root, raw, log=log)
        it, pl = pd.read_csv(raw / "items.csv", dtype=str, keep_default_na=False), pd.read_csv(raw / "plates.csv", dtype=str, keep_default_na=False)
        bd = builder / f"dev_{step}" / root
        bi, bp = pd.read_csv(bd / "items.csv", dtype=str, keep_default_na=False), pd.read_csv(bd / "plates.csv", dtype=str, keep_default_na=False)
        for df in (it, bi):
            df["item"] = pd.to_numeric(df["item"]).astype(int).astype(str)
        scenes = set(bp["scene"])
        it, pl = it[it["scene"].isin(scenes)].reset_index(drop=True), pl[pl["scene"].isin(scenes)].reset_index(drop=True)
        d = out / step / root
        d.mkdir(parents=True)
        it.to_csv(d / "items.csv", index=False)
        pl.to_csv(d / "plates.csv", index=False)
        res["combos"][f"{step}/{root}"] = {"items": compare_frames(it, bi, ("scene", "item"), f"{step}/{root} items"), "plates": compare_frames(pl, bp, ("scene",), f"{step}/{root} plates")}
        for k, v in res["combos"][f"{step}/{root}"].items():
            bad = {c: x["different"] for c, x in v["columns"].items() if x["different"]}
            log(f"{step}/{root} {k}: rows {v['rows_adapter']} / {v['rows_other']}, only in adapter {v['n_only_in_adapter']}, only in builder {v['n_only_in_other']}, identical {v['identical']}, columns with differences {bad}; first examples {[ (c, x['examples'][0]) for c, x in list(v['columns'].items()) if x['different']][:5]}")
    return res


def readouts_check(run_root: Path, committed: Path, log=print) -> dict:
    res = {"combos": {}}
    for step, root in COMBOS:
        r, c = run_root / step / root, committed / step / root
        rec = {"readouts": {}}
        for name in READOUTS:
            a, b = pd.read_csv(r / "readouts" / f"{name}.csv", dtype=str, keep_default_na=False), pd.read_csv(c / f"{name}.csv", dtype=str, keep_default_na=False)
            if list(a.columns) != list(b.columns) or len(a) != len(b):
                rec["readouts"][name] = {"identical": False, "shape_adapter": list(a.shape), "shape_committed": list(b.shape)}
                continue
            neq = (a != b)
            cells = [{"row": int(i), "column": col, "adapter": a.at[i, col], "committed": b.at[i, col]} for i, col in zip(*np.nonzero(neq.to_numpy()))] if False else \
                [{"row": int(i), "column": a.columns[j], "adapter": a.iat[i, j], "committed": b.iat[i, j]} for i, j in zip(*np.nonzero(neq.to_numpy()))]
            rec["readouts"][name] = {"identical": not cells, "cells": int(a.size), "n_different": len(cells), "differences": cells[:12]}
        ga, gb = json.loads((r / "gates" / "gates.json").read_text()), json.loads((c / "gates.json").read_text())
        g = {"passed": [ga["passed"], gb["passed"]], "id_join": [ga["id_join"], gb["id_join"]], "kind_counts_n": {k: [ga["kind_counts"][k], gb["kind_counts"][k]] for k in ("n_found", "n_carve_found", "n_kind_differs", "n_ratio_mismatch")},
             "unpriced": [ga["unpriced"], gb["unpriced"]], "loo_suffix": [ga.get("loo_suffix"), gb.get("loo_suffix")], "loo_suffix_t2c1": [ga.get("loo_suffix_t2c1"), gb.get("loo_suffix_t2c1")],
             "files_sha256_equal": ga["files"] == gb["files"], "files_different": sorted(k for k in set(ga["files"]) | set(gb["files"]) if ga["files"].get(k) != gb["files"].get(k)),
             "wiring": {line: {"adapter_without_kind_condition": {k: ga["wiring"][line]["without_kind_condition"][k] for k in ("n_population", "n_fail", "max_rel_diff")},
                               "committed_as_written": {k: gb["wiring"][line]["as_written"][k] for k in ("n_population", "n_fail", "max_rel_diff")},
                               "adapter_gate_with_kind_condition": {k: ga["wiring"][line]["gate"][k] for k in ("n_population", "n_fail", "max_rel_diff")},
                               "adapter_left_out_by_kind": ga["wiring"][line]["left_out_by_kind"], "committed_kind_consistent": {k: gb["wiring"][line]["kind_consistent"][k] for k in ("n_population", "n_fail", "max_rel_diff")}} for line in ga["wiring"]}}
        rec["gates"] = g
        res["combos"][f"{step}/{root}"] = rec
        ndiff = {n: v.get("n_different", "shape") for n, v in rec["readouts"].items() if not v["identical"]}
        log(f"{step}/{root}: read-outs not identical {ndiff or 'none'}; priced/input files identical {g['files_sha256_equal']}; id join equal {g['id_join'][0] == g['id_join'][1]}; gate passed {g['passed']}")
    return res


def difference_summary(run_root: Path, committed: Path) -> dict:
    """Over every cell of every read-out file of every combination: how many cells differ as text and by how much as numbers (absolute; relative where the committed value is above 1e-6 in absolute value)."""
    out = {}
    for step, root in COMBOS:
        rec = {}
        for name in READOUTS:
            a = pd.read_csv(run_root / step / root / "readouts" / f"{name}.csv", dtype=str, keep_default_na=False)
            b = pd.read_csv(committed / step / root / f"{name}.csv", dtype=str, keep_default_na=False)
            d = {"cells": int(a.size), "shape_equal": bool(a.shape == b.shape and list(a.columns) == list(b.columns)), "text_differences": 0, "non_numeric_differences": 0, "max_abs": 0.0,
                 "max_rel_where_committed_above_1e-6": 0.0, "n_abs_above_1e-6": 0}
            if d["shape_equal"]:
                for j in range(a.shape[1]):
                    x, y = a.iloc[:, j], b.iloc[:, j]
                    for i in np.flatnonzero((x != y).to_numpy()):
                        d["text_differences"] += 1
                        try:
                            fx, fy = float(x.iloc[i]), float(y.iloc[i])
                        except ValueError:
                            d["non_numeric_differences"] += 1
                            continue
                        ad = abs(fx - fy)
                        d["max_abs"] = max(d["max_abs"], ad)
                        d["n_abs_above_1e-6"] += int(ad > 1e-6)
                        if abs(fy) > 1e-6:
                            d["max_rel_where_committed_above_1e-6"] = max(d["max_rel_where_committed_above_1e-6"], ad / abs(fy))
            rec[name] = d
        out[f"{step}/{root}"] = rec
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tables")
    t.add_argument("--armdev", type=Path, required=True)
    t.add_argument("--builder", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--json", type=Path, required=True)
    r = sub.add_parser("readouts")
    r.add_argument("--run-root", type=Path, required=True)
    r.add_argument("--committed", type=Path, required=True)
    r.add_argument("--json", type=Path, required=True)
    m = sub.add_parser("summary")
    m.add_argument("--run-root", type=Path, required=True)
    m.add_argument("--committed", type=Path, required=True)
    m.add_argument("--json", type=Path, required=True)
    a = ap.parse_args(argv)
    res = tables_check(a.armdev, a.builder, a.out) if a.cmd == "tables" else readouts_check(a.run_root, a.committed) if a.cmd == "readouts" else difference_summary(a.run_root, a.committed)
    a.json.parent.mkdir(parents=True, exist_ok=True)
    a.json.write_text(json.dumps(res, indent=1, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
