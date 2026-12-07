"""PAR/kcal K9a2: census BY NAME of the 102 held-out objects (docs/KCAL_STAGE.md amendment A5.1 item 5).

Question: how many of the 102 objects, and of their families, fall in each row status (R12: a row in version 1 and in version 2; R2: a row in version 2 only; R0: no row), and
therefore how many objects and families the cells of Q1 (SEEN FOOD, R12 + R2), Q2 (R12) and NEW FOOD (R0) can hold at most.  The row status is a function of the NAME (A5 item 3), so
it is decided here without any pool record.

Inputs, and nothing else of the project's data: results/par_kcal/heldout2/ids_102.json (ids, categories, families, split labels), the two frozen tables (version 1 results/par_kcal/frozen/
table.json, version 2 results/par_kcal/v2/table.json) and, through the frozen normaliser, the shipped pipeline's code.  The pool index, SPLIT_v2.json and heldout_ids.json are NOT opened:
no pool reader is called (the ledger `par_kcal_v2.requested_ids()` is checked to be empty) and an audit hook lists every file the process opens (written to the json; the script stops
when the pool index, anything under results/poolwide/ or the held-out id file is on that list).  FREEZE.json (version 1) is NOT validated through `par_kcal_heldout.validate_freeze`,
because that function hashes every listed file, the pool index among them; instead version 2's own `verify_v2` (13 files, no pool file) runs and the version-1 table is compared with the
hash that FREEZE.json lists for it.

How the status is decided (the scorer's own decision points, not a copy of them): the scorer prices a name with `par_kcal_price.price` (version 1: a row iff the frozen normaliser's key of
the name is a key of the table) and `par_kcal_v2.price_v2` (version 2: `par_kcal_v2.resolve_row`, steps in force a and b, no alias map), and takes `par_kcal_heldout2.status_of` of the two
results.  The pricers refuse a TEST category name unless the guard is lifted, and lifting it needs `validate_freeze`, which opens the pool; so this script calls the two decision points
themselves (`par_kcal_price.norm_name` with `table['rows']`, `par_kcal_v2.resolve_row`) and then `status_of`; the density source of the pricers' result is 'row' exactly when the decision
point finds a row.  tests/test_par_kcal_heldout2.py checks that the status of this script equals `status_of` of the pricers on made-up tables, and that it equals the status in the
objects.csv of the path test on the 243 allowed objects for every one of their 55 categories.

The NAME of an object is the pool's `name` field, which this script cannot read for the 102; it takes the category with '_' replaced by ' ' and lower-cased.  For all 243 objects of version
2's allow-list the pool's name equals that string (up to case; the frozen normaliser lower-cases), checked in tests/test_par_kcal_heldout2.py; if a pool name of the 102 differs from its
category, the status of that object can differ from this census.

Usage (from the checkout root, PYTHONPATH = root and root/pipeline):  python results/par_kcal/scripts/k9_census.py [--out-dir DIR]
Outputs census_names.csv and census_names.json (deterministic; no clock), first line / first field: NOTICE.
"""
import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

NOTICE = "from names alone; no weight, volume, kcal, density or flag was read"
_OPENED: list = []


def _audit(event, args):
    if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        try:
            _OPENED.append((os.fsdecode(args[0]), str(args[1]) if len(args) > 1 else ""))
        except (TypeError, ValueError):
            pass


sys.addaudithook(_audit)                                   # before any project import: every file opened from here on is listed

from eval import par_kcal_heldout as H          # noqa: E402
from eval import par_kcal_heldout2 as S2         # noqa: E402
from eval import par_kcal_price as P             # noqa: E402
from eval import par_kcal_v2 as V                # noqa: E402

CODE_SUFFIXES = (".py", ".pyc", ".so", ".pyd")
FORBIDDEN_PARTS = ("poolwide", "pool_v2_index", "SPLIT_v2", "heldout_ids")
CSV_COLS = ["category", "family", "name", "norm_key", "n_objects", "row_v1", "row_n_v1", "row_v2", "step_v2", "row_name_v2", "row_n_v2", "status"]


def name_of(category: str) -> str:
    """The name taken for a category (the pool's `name` of the 243 allowed objects is this string up to case)."""
    return str(category).replace("_", " ").strip().lower()


def decide(name, table1, table2, norm=None, resolve=None) -> dict:
    """Row decision of the scorer for a name: version 1 by the key of the normaliser, version 2 by `resolve_row` (steps in force, no alias map); status by `status_of`."""
    norm = norm or P.norm_name
    resolve = resolve or V.resolve_row
    key = norm(name)
    r1 = table1["rows"].get(key)
    r2, step2 = resolve(name, table2, None)
    src = lambda row: "row" if row is not None else "shipped rule"        # noqa: E731
    return {"norm_key": key, "row_v1": int(r1 is not None), "row_n_v1": None if r1 is None else r1["n"], "row_v2": int(r2 is not None), "step_v2": step2 or "",
            "row_name_v2": "" if r2 is None else r2["name"], "row_n_v2": None if r2 is None else r2["n"],
            "status": S2.status_of({"density_source": src(r1)}, {"density_source": src(r2)})}


def census(ids_doc, table1, table2, norm=None, resolve=None) -> dict:
    """Per category and summary from the ids, categories and families of the id list and the two tables."""
    objs = ids_doc["objects"]
    ids = [str(o["id"]) for o in objs]
    assert len(ids) == len(set(ids)), "duplicate ids in the list"
    cats = {}
    for o in objs:
        c = cats.setdefault(o["category"], {"family": o["family"], "n": 0})
        assert c["family"] == o["family"], f"category {o['category']} has two families"
        c["n"] += 1
    rows = []
    for cat in sorted(cats):
        name = name_of(cat)
        d = decide(name, table1, table2, norm, resolve)
        rows.append({"category": cat, "family": cats[cat]["family"], "name": name, "n_objects": cats[cat]["n"], **d})
    statuses = ("R12", "R2", "R0", "R1")
    by = {s: {"objects": sum(r["n_objects"] for r in rows if r["status"] == s), "categories": sum(r["status"] == s for r in rows),
              "families": len({r["family"] for r in rows if r["status"] == s})} for s in statuses}
    fam = lambda *ss: len({r["family"] for r in rows if r["status"] in ss})                   # noqa: E731
    obj = lambda *ss: sum(r["n_objects"] for r in rows if r["status"] in ss)                  # noqa: E731
    per_family = []
    for f in sorted({r["family"] for r in rows}):
        sub = [r for r in rows if r["family"] == f]
        per_family.append({"family": f, "categories": [r["category"] for r in sub], "objects": sum(r["n_objects"] for r in sub),
                           "objects_by_status": {s: sum(r["n_objects"] for r in sub if r["status"] == s) for s in statuses if any(r["status"] == s for r in sub)}})
    summary = {"objects": len(ids), "categories": len(rows), "families": len({r["family"] for r in rows}), "by_status": by,
               "families_in_R12": fam("R12"), "families_in_R12_or_R2": fam("R12", "R2"), "families_in_R2": fam("R2"), "families_in_R0": fam("R0"),
               "families_with_more_than_one_status": sum(len(p["objects_by_status"]) > 1 for p in per_family),
               "cells_at_most": {"Q1_seen_R12_plus_R2": {"objects": obj("R12", "R2"), "families": fam("R12", "R2")}, "Q2_R12": {"objects": obj("R12"), "families": fam("R12")},
                                 "NEW_FOOD_R0": {"objects": obj("R0"), "families": fam("R0")}, "R2_alone": {"objects": obj("R2"), "families": fam("R2")}},
               "reading": "upper bounds from names alone: a cell of the scoring holds only the mass-ok objects (no cat_density flag) of its stratum, a number that is not known before the run; "
                          "a family counts in a cell when at least one of its objects does"}
    return {"rows": rows, "per_family": per_family, "summary": summary}


def audit_summary(root: Path) -> dict:
    """The files the process opened (read opens only), the check that none of them is the pool index, anything under results/poolwide/, SPLIT_v2.json or heldout_ids.json, and the ledger."""
    root = str(root.resolve())
    reads = sorted({p for p, m in _OPENED if not any(ch in m for ch in "wax+")})
    rel = lambda p: p[len(root) + 1:] if p.startswith(root + os.sep) else p            # noqa: E731
    code = [p for p in reads if p.endswith(CODE_SUFFIXES)]
    other = [rel(p) for p in reads if not p.endswith(CODE_SUFFIXES)]
    inside = [p for p in other if not p.startswith("/")]
    hits = [p for p in reads if any(part in p for part in FORBIDDEN_PARTS)]
    return {"read_opens_distinct_files": len(reads), "code_files_among_them": len(code), "files_under_the_checkout_that_are_not_code": inside,
            "files_outside_the_checkout_that_are_not_code": [p for p in other if p.startswith("/")], "opened_a_pool_file_or_the_split_or_heldout_file": hits,
            "pool_reader_ledger_requested_ids": len(V.requested_ids()), "forbidden_name_parts": list(FORBIDDEN_PARTS)}


def run(root: Path, out_dir: Path) -> int:
    ids_path = root / "results/par_kcal/heldout2/ids_102.json"
    got = H.sha256_file(ids_path)
    if got != S2.IDS_SHA256:
        print(f"refused: {ids_path} has sha256 {got}, the scorer expects {S2.IDS_SHA256}", file=sys.stderr)
        return 2
    ids_doc = json.loads(ids_path.read_text())
    if len(ids_doc["objects"]) != S2.IDS_COUNT:
        print("refused: the id list does not hold 102 objects", file=sys.stderr)
        return 2
    v2 = V.verify_v2()                                                    # 13 files, none of them the pool index (raises FreezeError when a hashed file differs)
    fz1 = json.loads(Path(H.FREEZE_JSON).read_text())["files"]
    t1_rel, t2_rel = "results/par_kcal/frozen/table.json", "results/par_kcal/v2/table.json"
    t1_sha, t2_sha = H.sha256_file(root / t1_rel), H.sha256_file(root / t2_rel)
    if fz1.get(t1_rel) != t1_sha:
        print("refused: the version-1 table differs from the hash FREEZE.json lists", file=sys.stderr)
        return 2
    table1 = json.loads((root / t1_rel).read_text())
    table2 = P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA)                 # verifies the table against table.sha256.txt, as the scorer's pricers do
    res = census(ids_doc, table1, table2)
    audit = audit_summary(root)
    if audit["opened_a_pool_file_or_the_split_or_heldout_file"] or audit["pool_reader_ledger_requested_ids"]:
        print(f"refused: a forbidden file was opened or a pool reader was called: {audit}", file=sys.stderr)
        return 2
    doc = {"notice": NOTICE,
           "inputs": {"ids_file": {"path": "results/par_kcal/heldout2/ids_102.json", "sha256": got}, "table_version_1": {"path": t1_rel, "sha256": t1_sha, "equals_the_hash_in_FREEZE.json": True},
                      "table_version_2": {"path": t2_rel, "sha256": t2_sha, "version_2_verify": v2}},
           "name_rule": "name = category with '_' replaced by ' ', lower-cased (the pool's name of the 243 allowed objects, up to case; the 102 pool names were not read)",
           "row_decision": "version 1: par_kcal_price.norm_name(name) is a key of the version-1 table; version 2: par_kcal_v2.resolve_row (steps in force a, b; no alias map); status: par_kcal_heldout2.status_of",
           "summary": res["summary"], "per_family": res["per_family"], "per_category": res["rows"], "audit": audit}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "census_names.csv").write_bytes(S2.csv_text(res["rows"], CSV_COLS, NOTICE).encode("utf-8"))
    (out_dir / "census_names.json").write_bytes(H.jdump(doc).encode("utf-8"))
    s = res["summary"]
    print(f"census by name: {s['objects']} objects, {s['categories']} categories, {s['families']} families; by status {json.dumps(s['by_status'])}; families in R12 {s['families_in_R12']}, "
          f"in R12 + R2 {s['families_in_R12_or_R2']}; audit: {audit['read_opens_distinct_files']} files opened for reading, pool-file hits {len(audit['opened_a_pool_file_or_the_split_or_heldout_file'])}, "
          f"ledger {audit['pool_reader_ledger_requested_ids']}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[3]))
    ap.add_argument("--out-dir", default="")
    a = ap.parse_args(argv)
    root = Path(a.root)
    return run(root, Path(a.out_dir) if a.out_dir else root / "results/par_kcal/heldout2")


if __name__ == "__main__":
    sys.exit(main())
