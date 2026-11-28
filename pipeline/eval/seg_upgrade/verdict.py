"""Mechanical v6 read-off (results/seg_upgrade/PREREG.md section 5.2, with the controller's amendment of the dish-total condition) from compare.py outputs.

    python -m eval.seg_upgrade.verdict --a cmp_C1_vs_C0.json [--b cmp_CAND_vs_C1.json] [--cand C4] [--out verdict.json]

Test A (C1 - C0) passes iff: (a) own_item_rate_diff lo95 > 0, (b) paired_median_diff hi95 < 0, (c) extra_items_per_scene diff point <= +0.25, (d) dish-total median diff (C1 - C0) <= +1.0.
Test B (CAND - C1) passes iff: (a) own_item_rate_diff lo95 > 0, (b) mean_capped_diff hi95 < +2.0, (c) extra_items_per_scene diff point <= +0.25, (d) dish-total median diff <= +1.0.
Units: own_item_rate and its difference are FRACTIONS (0-1), as eval.sam3_lora.score emits them (0 is the threshold, so unit-free); APE metrics are percentage points;
extra items are items per scene. Strict (>, <) conditions fail at equality, "<=" conditions pass at equality; all comparisons use unrounded values; a missing / null / NaN value fails.
Guards (raise): A must be arm C1 / ref C0, B ref C1 / arm == --cand (--cand is required with --b and, without --b, must be absent or C1); every file's `sets` must equal --sets (default
v6h; output carries `sets` and `confirmatory` = sets is exactly ["v6h"]); git_commit, replay_commit, pipeline_version equal across both arms of a file and between A and B. Non-finite values fail.
Adoption: A and B pass -> CAND; A passes and (B fails or no B / CAND = C1) -> C1; A fails -> C0 (B is then reported but marked descriptive).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

EXTRA_MAX = 0.25
DISH_MAX = 1.0
NONINF = 2.0


def _get(j: dict, *path):
    for k in path:
        try:
            j = j[k]
        except (KeyError, IndexError, TypeError):
            return None
    return j


def _cond(name: str, value, op: str, thr: float) -> dict:
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and {
        ">": value > thr, "<": value < thr, "<=": value <= thr}[op]
    return {"name": name, "value": value, "op": op, "threshold": thr, "pass": bool(ok)}


def test_a(c: dict) -> dict:
    conds = [_cond("A(a) own_item_rate_diff lo95", _get(c, "own_item_rate_diff", 1), ">", 0.0),
             _cond("A(b) paired_median_diff hi95", _get(c, "paired_median_diff", 2), "<", 0.0),
             _cond("A(c) extra_items_per_scene diff", _get(c, "extra_items_per_scene", "diff", 0), "<=", EXTRA_MAX),
             _cond("A(d) dish_total_median diff", _get(c, "dish_total_median", "diff"), "<=", DISH_MAX)]
    return {"conditions": conds, "pass": all(x["pass"] for x in conds)}


def test_b(c: dict) -> dict:
    conds = [_cond("B(a) own_item_rate_diff lo95", _get(c, "own_item_rate_diff", 1), ">", 0.0),
             _cond("B(b) mean_capped_diff hi95", _get(c, "mean_capped_diff", 2), "<", NONINF),
             _cond("B(c) extra_items_per_scene diff", _get(c, "extra_items_per_scene", "diff", 0), "<=", EXTRA_MAX),
             _cond("B(d) dish_total_median diff", _get(c, "dish_total_median", "diff"), "<=", DISH_MAX)]
    return {"conditions": conds, "pass": all(x["pass"] for x in conds)}


PROV = ("git_commit", "replay_commit", "pipeline_version")


def _check_file(c: dict, arm: str | None, ref: str, sets: list[str], label: str) -> dict:
    """Identity, set and in-file provenance checks; returns the file's shared provenance."""
    if c.get("ref") != ref or (arm is not None and c.get("arm") != arm):
        raise ValueError(f"{label}: expected arm={arm!r} ref={ref!r}, got arm={c.get('arm')!r} ref={c.get('ref')!r} (a swapped file flips every sign)")
    if c.get("sets") != sets:
        raise ValueError(f"{label}: compare file was made on sets {c.get('sets')!r}, this verdict is for {sets!r}")
    meta = c.get("meta") or {}
    if set(meta) != {c["arm"], c["ref"]}:
        raise ValueError(f"{label}: meta must hold both arms, has {sorted(meta)}")
    prov = {}
    for k in PROV:
        vals = {json.dumps(m.get(k)) for m in meta.values()}
        if len(vals) != 1 or "null" in vals:
            raise ValueError(f"{label}: arms differ in or lack {k}: {sorted(vals)}")
        prov[k] = json.loads(next(iter(vals)))
    return prov


def verdict(a: dict, b: dict | None, cand: str | None, sets: list[str] | None = None) -> dict:
    sets = list(sets or ["v6h"])
    pa = _check_file(a, "C1", "C0", sets, "file A")
    if b is None:
        if cand not in (None, "C1"):
            raise ValueError(f"--cand {cand!r} needs the CAND-vs-C1 file (--b); without it the verdict would silently be C1")
    else:
        if not cand or cand == "C1":
            raise ValueError("--b given: --cand must name the candidate arm (not C1)")
        pb = _check_file(b, cand, "C1", sets, "file B")
        if pa != pb:
            raise ValueError(f"files A and B differ in provenance: {pa} vs {pb}")
    ta = test_a(a)
    out = {"sets": sets, "confirmatory": sets == ["v6h"], "provenance": pa,
           "test_A": {**ta, "arms": [a.get("arm"), a.get("ref")]}, "units": "own_item_rate: fraction; APE: percentage points; extra items: per scene"}
    if b is None:
        out["test_B"] = None
        out["adopt"] = "C1" if ta["pass"] else "C0"
        out["note"] = "no CAND-vs-C1 file: CAND is C1" if ta["pass"] else "Test A failed"
        return out
    tb = test_b(b)
    out["test_B"] = {**tb, "arms": [b.get("arm"), b.get("ref")], "descriptive": not ta["pass"]}
    out["adopt"] = cand if ta["pass"] and tb["pass"] else "C1" if ta["pass"] else "C0"
    if not ta["pass"]:
        out["note"] = "Test A failed: B is descriptive only, the main path stays on C0"
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", type=Path, required=True)
    ap.add_argument("--b", type=Path, default=None)
    ap.add_argument("--cand", default=None)
    ap.add_argument("--sets", default="v6h", help="sets the compare files must have been made on (default v6h; dev dry runs pass the dev set names, output is then not confirmatory)")
    ap.add_argument("--out", type=Path, default=None)
    x = ap.parse_args(argv)
    v = verdict(json.loads(x.a.read_text()), json.loads(x.b.read_text()) if x.b else None, x.cand, x.sets.split(","))
    if x.out:
        x.out.write_text(json.dumps(v, indent=1))
    print(json.dumps(v, indent=1))


if __name__ == "__main__":
    main()
