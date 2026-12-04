"""Reference calories of the real session: the nutrition table's kcal per 100 g of a TRUE food name, looked up at ONE explicit matching level (track MAIN/realready; new file).

    python -m eval.realsession_kcal lookup "french fries" kiwi [--level L1b]
    python -m eval.realsession_kcal check --items data/real_session/session1/items.csv [--out kcal_check.txt] [--strict]

Why this exists.  `foodscan.nutrition.local_per100g` answers from data/nutrition_local.csv when the name is a row (exact, or the longest table name contained in it); for any other name it falls back to the
FNDDS table, and that fallback depends on the PROCESS-WIDE matching level (`foodscan.matching.LEVEL`, default L0; the pipeline prices at L1b = `foodscan.main.SETTINGS["matching"]`).  A caller that does not
set the level gets whatever an earlier call left behind.  The sealed `eval.frozen_score.real_table` computes a scan's reference kcal BEFORE anything has set the level (the level is set only as a side effect
of a later `cropname_core.match_level` -> `price_key`), so in a fresh process the FIRST scan's reference is priced at L0 and every later scan at L1b (found by PAR/testtriage, COORDINATION.md 2026-12-04
13:11 CST).  It changes nothing for the two existing scans (kiwi and sweet potato are exact table rows: 58.0 and 232.2 kcal either way) but it does for a name that is not an exact row: "french fries" is
273 kcal / 100 g at L0 (matched to "French toast, NFS") and 225 at L1b ("Potato, french fries, NFS"), "donut" is no row at all at L0.  To be applied after the sealed analyses (the sealed file is not edited):
fix the call order in `frozen_score.real_table`.

What this module does instead: every lookup SETS the level explicitly (default L1b, the pipeline's own), restores the previous level afterwards, and therefore gives the same answer for the same name whatever
was looked up before it and in whatever process.  The session's reference calories are the `kcal_per_100g` column of the items sheet, typed by the owner before scanning (docs/REAL_SESSION.md section 1);
`check` compares every typed value with this lookup and says which TABLE ROW a name resolves to, so that "a food matched to the wrong table row" (the limit stated in A1 point 3) is at least visible before
the session, not after it.  `eval.realsession_score`, `realsession_bands` and `realsession_sheet` do NOT call the nutrition lookup at all (kcal truth = weighed mass x the sheet's value), so they have no
such order dependence (tested: tests/test_realsession_kcal.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LEVEL = "L1b"          # = foodscan.main.SETTINGS["matching"] (frozen_run.stage_price sets exactly this level before it prices); asserted in the tests when foodscan.main can be imported
TOLERANCE_KCAL = 0.5   # a typed kcal_per_100g within this of the table value counts as the table value


def reference_per100g(name: str, level: str = LEVEL, data_dir: str | Path | None = None) -> dict | None:
    """`foodscan.nutrition.local_per100g(name)` with the matching level set to `level` for the duration of the call and restored afterwards (no state leaks in or out)."""
    from foodscan import matching, nutrition
    prev = matching.LEVEL["v"]
    try:
        matching.set_level(level)
        return nutrition.local_per100g(name) if data_dir is None else nutrition.local_per100g(name, data_dir)
    finally:
        matching.set_level(prev)


def exact_local_row(name: str, data_dir: str | Path | None = None) -> bool:
    """True when the normalised name is itself a row of data/nutrition_local.csv (no fuzzy matching involved)."""
    from foodscan import nutrition
    d = Path(data_dir) if data_dir is not None else Path(nutrition.DEFAULT_DATA_DIR)
    rows = nutrition.Nutrition._load_csv(d / "nutrition_local.csv")
    return nutrition._norm(name) in rows


def reference_kcal(name: str, mass_g: float, level: str = LEVEL, data_dir: str | Path | None = None) -> float | None:
    """The table's kcal for `mass_g` grams of `name` (level explicit), or None when the table has no answer."""
    r = reference_per100g(name, level, data_dir)
    return None if r is None else float(r["kcal"]) * mass_g / 100.0


def lookup_row(name: str, level: str = LEVEL, data_dir: str | Path | None = None) -> dict:
    r = reference_per100g(name, level, data_dir)
    return {"name": name, "level": level, "kcal_per_100g": None if r is None else float(r["kcal"]), "matched": None if r is None else r.get("matched"),
            "source": None if r is None else r.get("source"), "exact_local_row": exact_local_row(name, data_dir)}


def check_items(items_csv: str | Path, level: str = LEVEL, data_dir: str | Path | None = None) -> list[dict]:
    """One row per food item of the sheet: typed kcal_per_100g, the table value at `level`, the matched row, and a verdict
    OK | NOTE (not an exact table row: confirm the matched row is the food you meant) | WARNING (typed value differs from the table) | EMPTY (nothing typed: the kcal table skips the item)."""
    from eval import realsession_sheet as sheet
    issues = sheet.Issues()
    rows = sheet.read_rows(items_csv, sheet.ITEM_COLUMNS, issues, "items sheet")
    out = []
    for r in rows:
        if r.get("kind", "") != "food":
            continue
        name = r.get("food_name", "")
        look = lookup_row(name, level, data_dir) if name else {"kcal_per_100g": None, "matched": None, "exact_local_row": False, "source": None}
        typed = r.get("kcal_per_100g", "").strip()
        try:
            typed_v = float(typed) if typed else None
        except ValueError:
            typed_v = None
        if not typed:
            verdict = "EMPTY"
        elif typed_v is None:
            verdict = "WARNING: the typed value is not a number"
        elif look["kcal_per_100g"] is None:
            verdict = "WARNING: the table has no answer for this name"
        elif abs(typed_v - look["kcal_per_100g"]) > TOLERANCE_KCAL:
            verdict = f"WARNING: typed {typed_v:g}, table {look['kcal_per_100g']:g}"
        elif not look["exact_local_row"]:
            verdict = "NOTE: not an exact table row, matched by the FNDDS rule: confirm the row"
        else:
            verdict = "OK"
        out.append({"item_id": r.get("item_id", ""), "food_name": name, "typed_kcal_per_100g": typed_v, "table_kcal_per_100g": look["kcal_per_100g"], "matched_row": look["matched"],
                    "exact_local_row": look["exact_local_row"], "verdict": verdict})
    return out


def check_text(rows: list[dict], level: str = LEVEL) -> str:
    L = [f"Reference-calorie check (kcal per 100 g of the TRUE name; the nutrition table at matching level {level}; the pipeline prices at the same level)", "",
         "| item | food | typed | table | matched row | verdict |", "|---|---|---|---|---|---|"]
    f = lambda x: "-" if x is None else f"{x:g}"           # noqa: E731
    for r in rows:
        L.append(f"| {r['item_id']} | {r['food_name']} | {f(r['typed_kcal_per_100g'])} | {f(r['table_kcal_per_100g'])} | {r['matched_row'] or '-'} | {r['verdict']} |")
    bad = [r for r in rows if r["verdict"].startswith("WARNING")]
    note = [r for r in rows if r["verdict"].startswith("NOTE")]
    L += ["", f"{len(rows)} food items: {sum(1 for r in rows if r['verdict'] == 'OK')} OK, {len(note)} NOTE, {len(bad)} WARNING, {sum(1 for r in rows if r['verdict'] == 'EMPTY')} EMPTY.",
          "This compares the typed value with the table; it cannot tell whether the table row is the right food (A1 point 3): read the matched-row column."]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    lk = sub.add_parser("lookup")
    lk.add_argument("names", nargs="+")
    lk.add_argument("--level", default=LEVEL)
    ck = sub.add_parser("check")
    ck.add_argument("--items", type=Path, required=True)
    ck.add_argument("--level", default=LEVEL)
    ck.add_argument("--out", type=Path)
    ck.add_argument("--strict", action="store_true", help="exit 1 when a typed value differs from the table")
    a = ap.parse_args(argv)
    try:
        import foodscan.nutrition  # noqa: F401
    except Exception as e:                                                       # noqa: BLE001
        print(f"nutrition table not available here ({type(e).__name__}: {str(e)[:80]}): reference-calorie check not run")
        return 0
    if a.cmd == "lookup":
        for n in a.names:
            r = lookup_row(n, a.level)
            print(f"{n}: {r['kcal_per_100g']} kcal/100 g at {a.level}; matched '{r['matched']}'; exact local row: {r['exact_local_row']}; {r['source']}")
        return 0
    rows = check_items(a.items, a.level)
    text = check_text(rows, a.level)
    if a.out:
        a.out.write_text(text)
        a.out.with_suffix(".json").write_text(json.dumps(rows, indent=1))
    print(text)
    return 1 if a.strict and any(r["verdict"].startswith("WARNING") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
