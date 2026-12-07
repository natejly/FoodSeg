"""docs/FULL_PLATES_KCAL.md, stage 5: the table of the conversion factor of the chain's pricing, for the pre-registration of the next sealed test.

The module of the calorie read-out (eval/fullplates_kcal.py) is frozen at its gate commit and does not generate this table; this small tool does, from the committed derived tables only (kept_fit.csv.gz and, for
order step 2, kept_holdplates.csv.gz of results/fullplates/kcal/).  No arm, no calorie value and no model call is involved; numpy / pandas only; it does not import the module.

The conversion factor of a kept chain item is the volume the chain's pricing function takes (`mass_volume_ml`) over the volume the chain reports and the scorer scores (`v_stock`): 1 or 1.28 on the carve
path (the carved volume, times the envelope ratio of the kind `single`) and an item-specific number on the plane path (the raw envelope over the underside-corrected one).  Population: the kept items of the
loaded plates of the root with a price (`kcal` present) and a reported volume above 0, `kcal_pop` plate or not (the set of the proportionality check of the document); order step 1 = validation and the plates
of the first sealed set without an item of a HOLD family, order step 2 = all plates of the first sealed set.  Per root and per gate path: the number of items, their share of the population, and the median,
the 10th and the 90th percentile of the factor (numpy's linear interpolation).  No table by family is made.

    python -m tools.fullplates_kcal_convfactor        writes results/fullplates/kcal/convfactor5.json and the table between the convblock markers of docs/FULL_PLATES_KCAL.md
Run from `pipeline/` (or with PYTHONPATH=pipeline).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/kcal"
DOC = REPO / "docs/FULL_PLATES_KCAL.md"
PATHS = ("carve", "plane")
PCT = (10, 90)
STEPS = (("fit", ("val", "main", "v3b_nom"), "order step 1"),
         ("all", ("main", "v3b_nom"), "order step 2 (all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows)"))
ROOT_LABEL = {"val": "validation plates (iphone_v2)", "main": "first sealed set, iphone_v2", "v3b_nom": "first sealed set, lidar_v3b nominal"}
BLOCK_NAME = "kcal5_conv"
OPEN, CLOSE = f"<!-- convblock: {BLOCK_NAME} -->\n", f"<!-- end-convblock: {BLOCK_NAME} -->\n"
REGION_RE = re.compile(re.escape(OPEN) + r".*?" + re.escape(CLOSE), re.S)
NEEDED = ("root", "kcal", "v_stock", "mass_volume_ml", "gate_path")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def factor_stats(kept: pd.DataFrame) -> dict:
    """The record of one root at one order step from its kept items: the number with a price and a reported volume above 0 (the population), and per gate path the count, the share of the population and the
    median, the 10th and the 90th percentile (and the extremes) of mass_volume_ml / v_stock.  A gate path other than carve or plane is an error; an item without a price or with a reported volume that is not
    above 0 has no factor and is counted apart."""
    miss = [c for c in NEEDED if c not in kept.columns]
    if miss:
        raise KeyError(f"the kept items lack the columns {miss}")
    path = kept["gate_path"].astype(str)
    bad = sorted(set(path) - set(PATHS))
    if bad:
        raise ValueError(f"unknown gate path {bad}")
    kcal, vs, mv = (kept[c].to_numpy(float) for c in ("kcal", "v_stock", "mass_volume_ml"))
    priced = np.isfinite(kcal)
    use = priced & np.isfinite(vs) & (vs > 0) & np.isfinite(mv)
    phi = np.full(len(kept), np.nan)
    phi[use] = mv[use] / vs[use]
    n = int(use.sum())
    rec = {"n_kept": int(len(kept)), "n_priced": int(priced.sum()), "n_with_factor": n, "n_priced_without_factor": int((priced & ~use).sum()), "paths": {}}
    for p in PATHS:
        x = phi[use & (path.to_numpy() == p)]
        q = np.percentile(x, PCT) if len(x) else [float("nan")] * len(PCT)
        rec["paths"][p] = {"n": int(len(x)), "share": float(len(x) / n) if n else float("nan"), "median": float(np.median(x)) if len(x) else float("nan"), "p10": float(q[0]), "p90": float(q[1]),
                           "min": float(x.min()) if len(x) else float("nan"), "max": float(x.max()) if len(x) else float("nan")}
    return rec


def read_kept(out: Path = OUT, with_hold: bool = True) -> dict:
    """{"fit": kept items of order step 1, "all": kept items of all plates of the first sealed set and the validation items (the hold file only adds sealed plates)}; scene ids as text."""
    out = Path(out)
    fit = pd.read_csv(out / "kept_fit.csv.gz", dtype={"scene": str}, low_memory=False)
    res = {"fit": fit}
    if with_hold and (out / "kept_holdplates.csv.gz").exists():
        hold = pd.read_csv(out / "kept_holdplates.csv.gz", dtype={"scene": str}, low_memory=False)
        res["all"] = pd.concat([fit, hold], ignore_index=True)
    return res


def build(out: Path = OUT, with_hold: bool = True) -> dict:
    out = Path(out)
    kept = read_kept(out, with_hold)
    rows = []
    for step, roots, label in STEPS:
        if step not in kept:
            continue
        for root in roots:
            sub = kept[step][kept[step]["root"] == root]
            if not len(sub):
                raise ValueError(f"no kept item of root {root} at {step}")
            rows.append({"step": step, "step_label": label, "root": root, **factor_stats(sub)})
    inputs = {f: sha256_file(out / f) for f in ("kept_fit.csv.gz", "kept_holdplates.csv.gz") if (out / f).exists() and (f == "kept_fit.csv.gz" or with_hold)}
    return {"definition": "conversion factor = mass_volume_ml / v_stock over the kept items with a price (kcal present) and v_stock above 0; shares are of that population; percentiles by numpy's linear interpolation",
            "percentiles": list(PCT), "inputs_sha256": inputs, "rows": rows}


def fmt_factor(p: dict) -> str:
    return f"{p['median']:.3f} [{p['p10']:.3f}, {p['p90']:.3f}]" if p["n"] else "n.a."


def render(rec: dict) -> str:
    """The generated block: the caption and one table (no arm number in it)."""
    head = ["order step", "cell", "kept items with a price and a reported volume", "priced items with no reported volume above 0 (no factor)", "carve path: items (share)",
            "carve path: factor median [10th, 90th percentile]", "plane path: items (share)", "plane path: factor median [10th, 90th percentile]"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rec["rows"]:
        c, pl = r["paths"]["carve"], r["paths"]["plane"]
        lines.append("| " + " | ".join([r["step_label"].split(" (")[0], ROOT_LABEL[r["root"]], str(r["n_with_factor"]), str(r["n_priced_without_factor"]), f"{c['n']} ({100 * c['share']:.1f} %)", fmt_factor(c),
                                           f"{pl['n']} ({100 * pl['share']:.1f} %)", fmt_factor(pl)]) + " |")
    cap = ("Conversion factor of the chain's pricing: the volume the pricing function takes (`mass_volume_ml`) over the volume the chain reports (`v_stock`), per gate path, over the kept items of the loaded plates of the root "
           "that have a price (`kcal` present) and a reported volume above 0, `kcal_pop` plate or not; shares are of that population; percentiles by linear interpolation. Order step 2 is "
           "\"all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows\". No arm and no calorie value enters this table; no table by family.")
    return f"{OPEN}{cap}\n\n" + "\n".join(lines) + f"\n{CLOSE}"


def paste(doc: str, block: str) -> str:
    """Replace the one convblock region of the document by `block`; a document without the region, or with two, is an error."""
    found = REGION_RE.findall(doc)
    if len(found) != 1:
        raise ValueError(f"the document must have exactly one convblock region of {BLOCK_NAME}, it has {len(found)}")
    return REGION_RE.sub(lambda m: block, doc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--doc", type=Path, default=DOC)
    ap.add_argument("--no-doc", action="store_true", help="write the record only")
    a = ap.parse_args(argv)
    rec = build(a.out)
    (Path(a.out) / "convfactor5.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
    if not a.no_doc:
        text = Path(a.doc).read_text()
        Path(a.doc).write_text(paste(text, render(rec)))
    print(f"convfactor5.json written: {len(rec['rows'])} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
