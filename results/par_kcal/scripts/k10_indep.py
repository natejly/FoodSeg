#!/usr/bin/env python3
"""PAR/kcal K10n: an independent recount of the names-only check of the vocabulary map v0 (results/par_kcal/scripts/k10_vocab_check.py).

Written from the specification of the check, not from the main script: its own reading of the files (csv.reader, positional columns), its own table with placeholders (the census
categories of status R0), its own loops, no call of `par_kcal_v2.resolve_trace`: step (a) is the equality of the normalised string with a row key, step (b) the alias map by the
normalised string, and the guard compares `par_kcal_v2.shipped_kind` of the name with that of the row's name, the frozen primitives `par_kcal_price.norm_name` and
`shipped_kind` being the only frozen functions used.  The true row is found through the row's `category` field (the normalised category of the item against the normalised category
of the row), where the main script goes through the row key.  It recomputes the 18 scopes (dev, val, both x five arms and all arms) over rows and over distinct (pred_name, category)
pairs, every line of cases.csv, every line of per_alias.csv, the rule's verdict and the v1 file, and compares them with the files of the check folder.  It opens the same files as
the main script and the same audit hook refuses everything else.  Report: stdout and --report (default check_v0/indep_check.txt); exit 0 only when no check differs.

Usage (from the checkout root, through the wrapper):  bash /home/nate/data/foodseg_par/kcal/run_py.sh script results/par_kcal/scripts/k10_indep.py [--check-dir DIR] [--v1-path PATH]
[--aliases PATH] [--report PATH]; with --aliases of a changed copy of the map it must report differences (negative control).
"""
import argparse
import csv
import io
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAIRS = {"dev": "/home/nate/data/foodseg_main/for_par/name_pairs/dev.csv", "val": "/home/nate/data/foodseg_main/for_par/name_pairs/val.csv"}
FOREIGN_ROOT = "/home/nate/data/foodseg_main/"
FORBIDDEN_FRAGMENTS = ("sealedfam", "sealed1_fit", "state-of-work-and-fixes", ".env.mac", "kcalpath/llm_cache")
HELDOUT2 = os.path.abspath(str(ROOT / "results" / "par_kcal" / "heldout2"))
CENSUS = ROOT / "results" / "par_kcal" / "heldout2" / "census_names.csv"
TABLE = ROOT / "results" / "par_kcal" / "v2" / "table.json"
V0 = ROOT / "results" / "par_kcal" / "vocab" / "aliases_v0.csv"
CHECK_DIR = ROOT / "results" / "par_kcal" / "vocab" / "check_v0"
V1 = ROOT / "results" / "par_kcal" / "vocab" / "aliases_v1.csv"
_OPENED: list = []


def _audit(event, args):
    if event != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    try:
        p = os.path.abspath(os.fsdecode(args[0]))
    except (TypeError, ValueError):
        return
    if p.startswith(FOREIGN_ROOT):
        if p not in PAIRS.values():
            raise PermissionError(f"refused: {p}")
        _OPENED.append(p)
    if any(f in p for f in FORBIDDEN_FRAGMENTS) or (p.startswith(HELDOUT2 + os.sep) and p != os.path.abspath(str(CENSUS))):
        raise PermissionError(f"refused: {p}")


sys.addaudithook(_audit)

from eval import par_kcal_price as P            # noqa: E402
from eval import par_kcal_v2 as V2              # noqa: E402

ARMS = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8"]
KEYS = ["rows", "no_true_row", "a_true", "a_other", "not_a", "nonko_right", "nonko_wrong", "nonko_norow", "nonko_guard", "ko_right", "ko_wrong", "ko_norow", "ko_guard",
        "ntr_a", "ntr_not_a", "ntr_nonko", "ntr_ko", "ntr_guard"]


def read_rows(path):
    text = Path(path).read_bytes().decode("utf-8")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    return rows[0], rows[1:]


def side(relation):
    return "ko" if relation == "kind-of" else "nonko"


def load(aliases_path):
    tbl = json.loads(TABLE.read_text(encoding="utf-8"))["rows"]
    rows = {k: (v["category"], v["name"]) for k, v in tbl.items()}                       # key -> (category, name)
    text = CENSUS.read_bytes().decode("utf-8")
    cen = list(csv.reader(io.StringIO("".join(ln for ln in text.splitlines(True) if not ln.startswith("#")), newline="")))
    ch = cen[0]
    ic, inm, ist = ch.index("category"), ch.index("name"), ch.index("status")
    n_ph = 0
    for r in cen[1:]:
        if r[ist] == "R0":
            rows[P.norm_name(r[ic])] = (r[ic], r[inm])
            n_ph += 1
    by_cat = {}
    for k, (cat, _) in rows.items():
        nc = P.norm_name(cat)
        assert nc not in by_cat, f"two rows share the normalised category {nc!r}"
        by_cat[nc] = k
    ah, ab = read_rows(aliases_path)
    assert ah == ["alias", "row_name", "relation", "note"]
    amap, order = {}, []
    for r in ab:
        k = P.norm_name(r[0])
        assert k not in amap
        amap[k] = (r[0], P.norm_name(r[1]), r[2])
        order.append(r)
    return rows, by_cat, amap, order, n_ph


def evaluate(rows, by_cat, amap):
    """The classified rows of dev.csv then val.csv, in file order."""
    recs = []
    for sname in ("dev", "val"):
        head, body = read_rows(PAIRS[sname])
        ix = {c: head.index(c) for c in ("arm", "scene", "gid", "pred_name", "category", "exact")}
        for r in body:
            name, cat = r[ix["pred_name"]], r[ix["category"]]
            if not name.strip():
                continue
            k = P.norm_name(name)
            tk = by_cat.get(P.norm_name(cat))
            rec = {"set": sname, "arm": r[ix["arm"]], "scene": r[ix["scene"]], "gid": r[ix["gid"]], "name": name, "cat": cat, "exact": r[ix["exact"]], "tk": tk,
                   "a": k in rows, "a_key": k if k in rows else None, "alias": None, "rel": "", "blk": "", "target": None, "refused": False}
            if not rec["a"]:
                hit = amap.get(k)
                if hit is not None and hit[1] in rows:
                    rec.update(alias=hit[0], rel=hit[2], blk=side(hit[2]), target=hit[1],
                               refused=V2.shipped_kind(name) != V2.shipped_kind(rows[hit[1]][1]))
            recs.append(rec)
    return recs


def result_of(rec):
    if rec["alias"] is None:
        return ""
    if rec["refused"]:
        return "GUARD_REFUSED"
    if rec["tk"] is None:
        return "NO_TRUE_ROW"
    return "RIGHT" if rec["target"] == rec["tk"] else "WRONG"


def count(recs):
    n = Counter()
    for r in recs:
        res = result_of(r)
        n["rows"] += 1
        if r["tk"] is None:
            n["no_true_row"] += 1
            if r["a"]:
                n["ntr_a"] += 1
            else:
                n["ntr_not_a"] += 1
                if res == "NO_TRUE_ROW":
                    n["ntr_" + r["blk"]] += 1
                if res == "GUARD_REFUSED":
                    n["ntr_guard"] += 1
            continue
        if r["a"]:
            n["a_true" if r["a_key"] == r["tk"] else "a_other"] += 1
            continue
        n["not_a"] += 1
        for b in ("nonko", "ko"):
            if r["blk"] == b and res in ("RIGHT", "WRONG"):
                n[b + "_" + res.lower()] += 1
            else:
                n[b + "_norow"] += 1
                if r["blk"] == b and res == "GUARD_REFUSED":
                    n[b + "_guard"] += 1
    return {k: n[k] for k in KEYS}


def distinct(recs):
    seen = {}
    for r in recs:
        seen.setdefault((r["name"], r["cat"]), r)
    return list(seen.values())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-dir", default=str(CHECK_DIR))
    ap.add_argument("--v1-path", default=str(V1))
    ap.add_argument("--aliases", default=str(V0))
    ap.add_argument("--report", default=None)
    a = ap.parse_args(argv)
    cdir = Path(a.check_dir)
    report = Path(a.report) if a.report else cdir / "indep_check.txt"

    rows, by_cat, amap, order, n_ph = load(a.aliases)
    recs = evaluate(rows, by_cat, amap)
    out, bad, n_checks = [], [], 0

    def check(label, got, want):
        nonlocal n_checks
        n_checks += 1
        if got != want:
            bad.append(f"{label}: recount {got!r}, check folder {want!r}")

    summary = json.loads((cdir / "summary.json").read_text(encoding="utf-8"))
    check("placeholder rows", n_ph, summary["inputs"]["census"]["placeholder_rows_in_memory"])
    check("table rows", len(rows) - n_ph, summary["inputs"]["table"]["rows"])
    # 1. the 18 scopes, rows and distinct pairs
    for sname in ("dev", "val", "both"):
        sub = [r for r in recs if sname == "both" or r["set"] == sname]
        for arm in ARMS + ["all"]:
            sel = [r for r in sub if arm == "all" or r["arm"] == arm]
            for unit, group in (("rows", sel), ("pairs", distinct(sel))):
                stored = summary["scopes"][sname][arm][unit]
                got = count(group)
                for k in KEYS:
                    check(f"scope {sname}/{arm}/{unit}/{k}", got[k], stored[k])
    # 2. cases.csv, line by line
    ch, cb = read_rows(cdir / "cases.csv")
    mine = []
    names = {"nonko": "non-kind-of", "ko": "kind-of"}
    for r in recs:
        res = result_of(r)
        if res:
            mine.append([r["set"], r["arm"], r["scene"], r["gid"], r["name"], r["cat"], r["alias"], r["rel"], names[r["blk"]], rows[r["target"]][0],
                         rows[r["tk"]][0] if r["tk"] else "", res])
    check("cases.csv header", ch, ["set", "arm", "scene", "gid", "pred_name", "category", "alias", "relation", "block", "target_row", "true_row", "result"])
    check("cases.csv number of lines", len(mine), len(cb))
    for i, (x, y) in enumerate(zip(mine, cb)):
        check(f"cases.csv line {i + 2}", x, y)
    # 3. per_alias.csv
    ph, pb = read_rows(cdir / "per_alias.csv")
    check("per_alias.csv header", ph, ["alias", "relation", "target", "right", "wrong", "block", "guard_refused", "no_true_row", "matched_rows", "right_pairs", "wrong_pairs"])
    check("per_alias.csv number of lines", len(pb), len(order))
    uq = distinct(recs)
    for r0, line in zip(order, pb):
        al = r0[0]
        c = Counter(result_of(r) for r in recs if r["alias"] == al)
        cp = Counter(result_of(r) for r in uq if r["alias"] == al)
        want = [al, r0[2], r0[1], str(c["RIGHT"]), str(c["WRONG"]), names[side(r0[2])], str(c["GUARD_REFUSED"]), str(c["NO_TRUE_ROW"]),
                str(c["RIGHT"] + c["WRONG"] + c["GUARD_REFUSED"] + c["NO_TRUE_ROW"]), str(cp["RIGHT"]), str(cp["WRONG"])]
        check(f"per_alias.csv alias {al}", want, line)
    # 4. the rule's verdict and the v1 file
    both = count(recs)
    failing = []
    for b in ("nonko", "ko"):
        fails = both[b + "_wrong"] > both[b + "_right"]
        check(f"verdict {b} right", both[b + "_right"], summary["verdict"][b]["right"])
        check(f"verdict {b} wrong", both[b + "_wrong"], summary["verdict"][b]["wrong"])
        check(f"verdict {b}", "fails" if fails else "stays", summary["verdict"][b]["verdict"])
        if fails:
            failing.append(b)
        out.append(f"block {names[b]}: RIGHT {both[b + '_right']}, WRONG {both[b + '_wrong']}: {'FAILS, removed' if fails else 'stays'}")
    v1p = Path(a.v1_path)
    raw = Path(a.aliases).read_bytes().splitlines(keepends=True)
    want_v1 = b"".join([raw[0]] + [ln for ln, rec in zip(raw[1:], order) if side(rec[2]) not in failing])
    check("v1 written", summary["v1"]["written"], bool(failing))
    if failing:
        check("v1 file exists", v1p.exists(), True)
        if v1p.exists():
            check("v1 bytes = v0 without the failing blocks", v1p.read_bytes() == want_v1, True)
    else:
        check("v1 file absent", v1p.exists(), False)
    check("opened under foodseg_main", sorted(set(_OPENED)), sorted(PAIRS.values()))
    check("opened list in summary.json", summary["opened_under_foodseg_main"], sorted(PAIRS.values()))

    lines = [f"independent recount of the names-only check of the vocabulary map: {len(recs)} rows with a name, {len(set((r['name'], r['cat']) for r in recs))} distinct pairs"]
    lines += out
    lines.append(f"checks: {n_checks}; differences: {len(bad)}")
    lines += bad[:20]
    text = "\n".join(lines) + "\n"
    report.write_bytes(text.encode("utf-8"))
    sys.stdout.write(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
