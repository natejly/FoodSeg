#!/usr/bin/env python3
"""Stage K7b, part 1: NAMES (amendment A4 item 6; docs/KCAL_STAGE.md section 8.2), version 2, after the look.

What it does.  MAIN's reference arms BASE, CAP, SEG, FROZEN1 and NAM8 name every one of the 51 DEV items (rows of `dev_items_for_par.csv`: the chain's own name and the true category;
no weight).  Each chain name is resolved against the table of version 2 (the candidate of stage K7a, a byte copy of the frozen table) by step (a) alone and by steps (a) + (c) of
`par_kcal_v2.resolve_trace`, and counted: the row of the TRUE category, a row of ANOTHER category, no row (table N1, next to MAIN's own levels from its `names_judged/levels.md`).
Table N2 lists every name that step (c) resolves (right or wrong) and every name the guard blocked.  The rule of item 2 of the freeze text (docs/KCAL_STAGE.md 8.4, written before
these numbers existed) is applied in `rule()` and its outcome written to b_names_rule.json: step (c) is part of version 2 unless, over the names that step (a) does not resolve,
all five arms together (one name per item and arm), it sends more names to the row of ANOTHER category than to the row of the true category.

Inputs (scratch exports, sha256 checked): the item file exported from MAIN (commit 214762bd), and from MAIN's branch worktree-state-of-work-and-fixes with plain `git show`:
results/mf3d/arms/name_pairs.tsv and results/mf3d/arms/names_judged/{levels.md, levels.json, pair_verdicts.tsv, pairs_sent.tsv, spend.json}: names, verdicts and spend only, no truth column.
Run (worktree root, through the wrapper):  run_py.sh script results/par_kcal/scripts/k7_names_b.py
Writes results/par_kcal/k7/{b_names_items.csv, b_names_pairs.csv, b_names_n1.csv, b_names_n2.csv, b_names_rule.json, b_names_tables.md} and the part `names` of gates_b.json.
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_rows as R
from eval import par_kcal_truth as T
from eval import par_kcal_v2 as V

ROOT = T.ROOT
RES = ROOT / "results" / "par_kcal"
OUT = RES / "k7"
SCR = Path("/home/nate/data/foodseg_par/kcal")
ITEMS = SCR / "k6" / "dev_items_for_par.csv"
NAMES = SCR / "k7" / "names"
CAND = RES / "v2_candidate"
ITEMS_SHA = "c890a6ddf4c220a65368280d2b366a7d5e33754e5deb0881632ba9639492aeb7"
TABLE_SHA = "352a3d3422a5275d206bfb19d50e1de149a4bdfe3b38b44140f9c1a120a63ee2"
ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
ALL_ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
TITLE = "version 2, after the look"
STEPS_A, STEPS_AC = ("a",), ("a", "c")
ITEM_COLS = ["arm", "scene", "object", "category", "chain_name", "chain_norm", "main_exact", "main_price", "a_step", "a_row_category", "a_class", "ac_step", "ac_row_category",
             "ac_class", "c_resolved", "guard_blocked", "blocked_row_category", "kind_name", "kind_row", "tie", "n_matching_rows"]
PAIR_COLS = ["true_category", "chain_name", "chain_norm"] + [f"n_{a}" for a in ARMS] + ["n_items", "in_name_pairs_tsv", "a_class", "a_row_category", "ac_class", "ac_row_category",
             "c_resolved", "guard_blocked", "blocked_row_category", "kind_name", "kind_row", "judge_J1", "judge_J2"]
N1_COLS = ["arm", "items", "a_true", "a_other", "a_none", "ac_true", "ac_other", "ac_none", "guard_blocked", "c_adds_true", "c_adds_other", "main_exact", "main_price", "main_both_judges_accept",
           "main_exact_text", "main_price_text", "main_both_text"]


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_tsv(p):
    return [tuple(ln.rstrip("\n").split("\t")) for ln in Path(p).read_text().splitlines() if ln.strip()]


def update_gates(part: str, d: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "gates_b.json"
    g = json.loads(p.read_text()) if p.exists() else {}
    g[part] = d
    p.write_text(H.jdump(g))


def classify(trace, true_cat):
    """(step or '', row category or '', 'true' / 'other' / 'none') of a resolve_trace result."""
    if trace["step"] is None:
        return "", "", "none"
    row = trace["candidate"]
    return trace["step"], row["category"], ("true" if P.norm_name(row["category"]) == P.norm_name(true_cat) else "other")


def parse_levels(md_text: str) -> dict:
    """MAIN's levels from levels.md: the counts of the line 'Items right per level (of 51)' (exact / price / J1 / J2 / both) and the percentage texts of its first table."""
    m = re.search(r"Items right per level \(of 51\):(.*?)\(exact / price / J1 / J2 / both\)", md_text, re.S)
    if not m:
        raise ValueError("levels.md: the line 'Items right per level' was not found")
    counts = {a: tuple(int(x) for x in rest) for a, *rest in re.findall(r"([A-Z0-9]+) (\d+) / (\d+) / (\d+) / (\d+) / (\d+)", m.group(1))}
    text = {}
    for ln in md_text.splitlines():
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) == 8 and cells[0] in ARMS and cells[1] == "51":
            text[cells[0]] = {"exact": cells[3], "price": cells[4], "j1": cells[5], "j2": cells[6], "both": cells[7]}
    return {"counts": counts, "text": text}


def rule(items) -> dict:
    """The rule of item 2 of the freeze text.  `items` = the rows of b_names_items.csv as dicts.  Names that step (a) does not resolve (a_class none), all arms together; among them the
    names that step (c) sends to a row (after the guard): right = the row of the true category, wrong = a row of another category.  Step (c) is removed iff wrong > right."""
    rest = [r for r in items if r["a_class"] == "none"]
    right = [r for r in rest if r["c_resolved"] == 1 and r["ac_class"] == "true"]
    wrong = [r for r in rest if r["c_resolved"] == 1 and r["ac_class"] == "other"]
    pairs = lambda rows: len({(r["category"], r["chain_name"]) for r in rows})  # noqa: E731
    removed = len(wrong) > len(right)
    return {"rule": "step (c) is part of version 2 unless it sends more chain names to the row of ANOTHER category than to the row of the true category, counted over the names that "
                    "step (a) does not resolve, all arms together (one name per item and arm); then version 2 is frozen with steps (a), (b) and (d) only",
            "names_not_resolved_by_a_items": len(rest), "names_not_resolved_by_a_distinct_pairs": pairs(rest),
            "c_to_row_of_true_category_items": len(right), "c_to_row_of_another_category_items": len(wrong),
            "c_to_row_of_true_category_distinct_pairs": pairs(right), "c_to_row_of_another_category_distinct_pairs": pairs(wrong),
            "guard_blocked_items": sum(r["guard_blocked"] for r in rest), "step_c_removed": bool(removed),
            "steps_in_force": ["a", "b"] if removed else ["a", "b", "c"],
            "outcome": ("step (c) REMOVED: it sends more names to the row of another category than to the row of the true category" if removed
                        else "step (c) KEPT: it does not send more names to the row of another category than to the row of the true category")}


def pct(k, n) -> str:
    return f"{k} ({H.fmt(100.0 * k / n, 1)} %)" if n else "0"


def md_table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    R.hermetic(None)
    gates = {"what": "names, version 2, after the look"}
    # ------------------------------------------------------------------ inputs
    table = P.load_table(CAND / "table.json", CAND / "table.sha256.txt")
    with open(ITEMS, newline="") as f:
        all_rows = list(csv.DictReader(f))
    scored = [r for r in all_rows if r["role"] == "scored"]
    files = {"dev_items_for_par.csv": ITEMS, "name_pairs.tsv": NAMES / "name_pairs.tsv", "levels.md": NAMES / "levels.md", "levels.json": NAMES / "levels.json",
             "pair_verdicts.tsv": NAMES / "pair_verdicts.tsv", "pairs_sent.tsv": NAMES / "pairs_sent.tsv", "spend.json": NAMES / "spend.json"}
    gates["inputs"] = {"sha256": {k: sha256(p) for k, p in files.items()}, "items_sha256_equals_the_expected": sha256(ITEMS) == ITEMS_SHA, "table_sha256": sha256(CAND / "table.json"),
                       "table_sha256_equals_the_frozen_text": sha256(CAND / "table.json") == TABLE_SHA, "table_rows": len(table["rows"])}
    gates["inputs"]["pass"] = bool(gates["inputs"]["items_sha256_equals_the_expected"] and gates["inputs"]["table_sha256_equals_the_frozen_text"] and len(table["rows"]) == 55)
    levels = parse_levels((NAMES / "levels.md").read_text())
    verdicts = {(t, p): (j1, j2) for t, p, j1, j2 in read_tsv(NAMES / "pair_verdicts.tsv")[1:]}
    name_pairs = set(read_tsv(NAMES / "name_pairs.tsv"))
    # ------------------------------------------------------------------ items: every chain name under (a) alone and (a) + (c)
    items = []
    for arm in ARMS:
        for r in [r for r in scored if r["arm"] == arm]:
            cat, name = r["category"], r["pred_name"]
            ta, tc = V.resolve_trace(name, table, steps=STEPS_A), V.resolve_trace(name, table, steps=STEPS_AC)
            sa, ra, ca = classify(ta, cat)
            sc, rc, cc = classify(tc, cat)
            items.append({"arm": arm, "scene": r["scene"], "object": r["object"], "category": cat, "chain_name": name, "chain_norm": tc["key"], "main_exact": int(r["exact"]),
                          "main_price": int(r["price"]), "a_step": sa, "a_row_category": ra, "a_class": ca, "ac_step": sc, "ac_row_category": rc, "ac_class": cc,
                          "c_resolved": int(sc == "c"), "guard_blocked": int(tc["blocked"]), "blocked_row_category": tc["candidate"]["category"] if tc["blocked"] else "",
                          "kind_name": tc["kind"] or "", "kind_row": tc["row_kind"] or "", "tie": int(tc["tie"]), "n_matching_rows": tc["n_matching_rows"]})
    H.write_csv(OUT / "b_names_items.csv", items, ITEM_COLS)
    per_arm = {a: [r for r in items if r["arm"] == a] for a in ARMS}
    gates["items"] = {"per_arm": {a: len(v) for a, v in per_arm.items()}, "objects": len({r["object"] for r in items}), "distinct_true_categories": len({r["category"] for r in items}),
                      "true_name_equals_category_after_normalisation": all(P.norm_name(r["true_name"]) == P.norm_name(r["category"]) for r in scored),
                      "missed_items": sum(r["found"] != "1" for r in scored if r["arm"] in ARMS)}
    gates["items"]["pass"] = bool(all(n == 51 for n in gates["items"]["per_arm"].values()) and gates["items"]["objects"] == 51 and gates["items"]["distinct_true_categories"] == 22
                                  and gates["items"]["true_name_equals_category_after_normalisation"] and gates["items"]["missed_items"] == 0)
    # ------------------------------------------------------------------ gates against MAIN's files
    pairs_all = {(r["true_name"], r["pred_name"]) for r in scored}
    gates["name_pairs_tsv"] = {"pairs_in_file": len(name_pairs), "distinct_pairs_in_the_item_file_nine_arms": len(pairs_all), "equal": bool(name_pairs == pairs_all)}
    gates["name_pairs_tsv"]["pass"] = gates["name_pairs_tsv"]["equal"]
    ex = {a: (sum(r["main_exact"] for r in per_arm[a]), sum(r["main_price"] for r in per_arm[a])) for a in ARMS}
    gates["main_levels"] = {"from": "names_judged/levels.md", "counts_exact_price_j1_j2_both": {a: list(levels["counts"][a]) for a in ARMS},
                            "item_file_exact_price": {a: list(ex[a]) for a in ARMS},
                            "pass": bool(all(ex[a] == levels["counts"][a][:2] for a in ARMS) and set(levels["text"]) == set(ARMS))}
    # ------------------------------------------------------------------ table N1
    n1 = []
    for a in ARMS:
        v = per_arm[a]
        c = lambda k, cls: sum(r[k] == cls for r in v)  # noqa: E731
        lv, tx = levels["counts"][a], levels["text"][a]
        n1.append({"arm": a, "items": len(v), "a_true": c("a_class", "true"), "a_other": c("a_class", "other"), "a_none": c("a_class", "none"), "ac_true": c("ac_class", "true"),
                   "ac_other": c("ac_class", "other"), "ac_none": c("ac_class", "none"), "guard_blocked": sum(r["guard_blocked"] for r in v),
                   "c_adds_true": sum(r["c_resolved"] == 1 and r["ac_class"] == "true" for r in v), "c_adds_other": sum(r["c_resolved"] == 1 and r["ac_class"] == "other" for r in v),
                   "main_exact": lv[0], "main_price": lv[1], "main_both_judges_accept": lv[4], "main_exact_text": tx["exact"], "main_price_text": tx["price"], "main_both_text": tx["both"]})
    H.write_csv(OUT / "b_names_n1.csv", n1, N1_COLS)
    # ------------------------------------------------------------------ distinct pairs and table N2
    by_pair = defaultdict(list)
    for r in items:
        by_pair[(r["category"], r["chain_name"])].append(r)
    pairs = []
    for (cat, name), rr in sorted(by_pair.items()):
        f = rr[0]
        row = {"true_category": cat, "chain_name": name, "chain_norm": f["chain_norm"], "n_items": len(rr), "in_name_pairs_tsv": int((cat, name) in name_pairs),
               "a_class": f["a_class"], "a_row_category": f["a_row_category"], "ac_class": f["ac_class"], "ac_row_category": f["ac_row_category"], "c_resolved": f["c_resolved"],
               "guard_blocked": f["guard_blocked"], "blocked_row_category": f["blocked_row_category"], "kind_name": f["kind_name"], "kind_row": f["kind_row"],
               "judge_J1": (verdicts.get((cat, name)) or ("", ""))[0], "judge_J2": (verdicts.get((cat, name)) or ("", ""))[1]}
        for a in ARMS:
            row[f"n_{a}"] = sum(x["arm"] == a for x in rr)
        pairs.append(row)
    H.write_csv(OUT / "b_names_pairs.csv", pairs, PAIR_COLS)
    n2 = [p for p in pairs if p["c_resolved"] == 1 or p["guard_blocked"] == 1]
    H.write_csv(OUT / "b_names_n2.csv", n2, PAIR_COLS)
    rl = rule(items)
    gates["rule"] = {k: rl[k] for k in ("c_to_row_of_true_category_items", "c_to_row_of_another_category_items", "step_c_removed", "steps_in_force")}
    (OUT / "b_names_rule.json").write_text(H.jdump(rl))
    # ------------------------------------------------------------------ the tables
    L = [f"## Table N1 ({TITLE}): where the chain's names go in the table of version 2, the five reference arms, the 51 DEV items", "",
         "Each chain name is resolved against the 55 rows of the table of version 2 by step (a) alone (equality of the normalised strings) and by steps (a) + (c) (describing words, with the "
         "guard). `true row` = the row of the item's true category; `another row` = a row of a different category; `no row` = the shipped rule would price it. The last three columns are MAIN's "
         "own levels from its file `names_judged/levels.md` (items of 51, with MAIN's percentage and interval). Names only: no weight enters.", ""]
    rows = []
    for r in n1:
        n = r["items"]
        rows.append([r["arm"], n, pct(r["a_true"], n), pct(r["a_other"], n), pct(r["a_none"], n), pct(r["ac_true"], n), pct(r["ac_other"], n), pct(r["ac_none"], n), r["guard_blocked"],
                     f"{r['main_exact']} ({r['main_exact_text']})", f"{r['main_price']} ({r['main_price_text']})", f"{r['main_both_judges_accept']} ({r['main_both_text']})"])
    tot = {k: sum(r[k] for r in n1) for k in ("items", "a_true", "a_other", "a_none", "ac_true", "ac_other", "ac_none", "guard_blocked")}
    rows.append(["all five arms", tot["items"], pct(tot["a_true"], tot["items"]), pct(tot["a_other"], tot["items"]), pct(tot["a_none"], tot["items"]), pct(tot["ac_true"], tot["items"]),
                 pct(tot["ac_other"], tot["items"]), pct(tot["ac_none"], tot["items"]), tot["guard_blocked"], "", "", ""])
    L += md_table(["arm", "items", "(a): true row", "(a): another row", "(a): no row", "(a)+(c): true row", "(a)+(c): another row", "(a)+(c): no row", "guard blocked",
                   "MAIN: exact", "MAIN: price level", "MAIN: both judges accept"], rows)
    L += ["", f"Step (c) changes the answer for {sum(r['c_resolved'] for r in items)} of {tot['items']} names (arm and item counted separately): "
          f"{rl['c_to_row_of_true_category_items']} go to the row of the true category and {rl['c_to_row_of_another_category_items']} to a row of another category.", ""]
    L += [f"## Table N2 ({TITLE}): every name that step (c) resolves, and every name the guard blocked", "",
          "One line per distinct pair (true category, chain name); `items` = how many of the 255 items (five arms times 51) carry it, by arm in the order BASE / CAP / SEG / FROZEN1 / NAM8. "
          "`J1` and `J2` = MAIN's two judges on that pair (from `pair_verdicts.tsv`; empty = the pair is exact or was not judged).", ""]
    res_c = [p for p in pairs if p["c_resolved"] == 1]
    rows = [[f"`{p['chain_name']}`", f"`{p['chain_norm']}`", p["ac_row_category"], p["true_category"], "right" if p["ac_class"] == "true" else "wrong", p["n_items"],
             " / ".join(str(p[f"n_{a}"]) for a in ARMS), p["judge_J1"] or "", p["judge_J2"] or ""] for p in res_c]
    L += ["Names resolved by step (c):", ""]
    L += md_table(["name given", "normalised", "row (category)", "true category", "right or wrong", "items", "by arm", "J1", "J2"], rows) if rows else ["No name is resolved by step (c)."]
    L += ["", "Names the guard blocked (step (b) or (c) found a row, but the shipped rule gives the name another kind than the row's own name):", ""]
    bl = [p for p in pairs if p["guard_blocked"] == 1]
    rows = [[f"`{p['chain_name']}`", p["blocked_row_category"], p["kind_name"], p["kind_row"], p["true_category"], p["n_items"], " / ".join(str(p[f"n_{a}"]) for a in ARMS)] for p in bl]
    L += md_table(["name given", "row that matched", "kind of the name", "kind of the row's name", "true category", "items", "by arm"], rows) if rows else ["No name was blocked by the guard."]
    L += ["", "For the reading, the names that reach a row of ANOTHER category under step (a) alone (the chain named another food that has a row):", ""]
    oa = [p for p in pairs if p["a_class"] == "other"]
    rows = [[f"`{p['chain_name']}`", p["a_row_category"], p["true_category"], p["n_items"], " / ".join(str(p[f"n_{a}"]) for a in ARMS)] for p in oa]
    L += md_table(["name given", "row (category)", "true category", "items", "by arm"], rows) if rows else ["None."]
    L += ["", f"## Rule of item 2 of the freeze text ({TITLE}): the outcome", "",
          f"Names that step (a) does not resolve: {rl['names_not_resolved_by_a_items']} items ({rl['names_not_resolved_by_a_distinct_pairs']} distinct pairs). Of them step (c) sends "
          f"{rl['c_to_row_of_true_category_items']} items ({rl['c_to_row_of_true_category_distinct_pairs']} pairs) to the row of the true category and "
          f"{rl['c_to_row_of_another_category_items']} items ({rl['c_to_row_of_another_category_distinct_pairs']} pairs) to a row of another category; the guard blocked "
          f"{rl['guard_blocked_items']} items. Outcome: {rl['outcome']}. Steps in force: {', '.join(rl['steps_in_force'])}.", ""]
    (OUT / "b_names_tables.md").write_text("\n".join(L) + "\n")
    gates["pass"] = bool(all(gates[k]["pass"] for k in ("inputs", "items", "name_pairs_tsv", "main_levels")))
    update_gates("names", gates)
    print("names gates:", {k: gates[k]["pass"] for k in ("inputs", "items", "name_pairs_tsv", "main_levels")}, "all", gates["pass"])
    print("rule:", rl["outcome"], "| right", rl["c_to_row_of_true_category_items"], "wrong", rl["c_to_row_of_another_category_items"], "| distinct pairs right",
          rl["c_to_row_of_true_category_distinct_pairs"], "wrong", rl["c_to_row_of_another_category_distinct_pairs"], "| guard blocked items", rl["guard_blocked_items"])
    return 0 if gates["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
