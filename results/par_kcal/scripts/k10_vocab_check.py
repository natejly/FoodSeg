#!/usr/bin/env python3
"""PAR/kcal K10n: a names-only check of the vocabulary map v0 on MAIN's two files of name pairs, by a rule that was logged before any name pair was opened.

The map `results/par_kcal/vocab/aliases_v0.csv` (alias -> row name) was written blind from the row names.  This script measures, by names alone, what it does to the names the
pipeline gave (`pred_name`) and applies ONE rule mechanically (copied word for word into the README of the output folder from the planner's log
/home/nate/data/foodseg_par/coord/entry_57_kcal_vocab_rule.md): two blocks of the map are judged separately, the aliases whose `relation` is not `kind-of` and the `kind-of`
aliases.  Counted over the rows whose pipeline name step (a) does not resolve, all arms and both files together, a block stays unless it sends more rows to the row of ANOTHER
category (WRONG) than to the row of the item's true category (RIGHT).  A block that fails is removed: `aliases_v1.csv` is then v0 without that block (same columns, same order,
nothing added, nothing else removed).  Nothing is fitted, nothing is added to the map, no other observation is acted on.

Inputs.  /home/nate/data/foodseg_main/for_par/name_pairs/dev.csv and val.csv (the two files are named in full; the folder is never listed or globbed; the two files of names of a
sealed test set in that folder are never opened: an audit hook, installed before any project import, refuses every open() under /home/nate/data/foodseg_main/ except these two
paths, every path with a forbidden fragment, and every file of results/par_kcal/heldout2/ except census_names.csv); the map; the frozen version-2 table
results/par_kcal/v2/table.json (checked against its table.sha256.txt); results/par_kcal/heldout2/census_names.csv (the 20 categories without a row get a placeholder row under their
normalised key, IN MEMORY ONLY: the table file is not written); the rule file (copied into the README).  No volume, mass, density or kcal is read: the pair files hold none.

Per row of the two files with a non-empty `pred_name` (the five arms BASE, CAP, SEG, FROZEN1, NAM8 together):
  1. the true row: the row whose key is the frozen normaliser's key of `category`; when the table with placeholders has none, the row is counted under "no true row" and takes no
     part in RIGHT / WRONG;
  2. step (a) alone on `pred_name` (equality of the normalised strings with a row key): resolved to the true row, resolved to another row, or not resolved;
  3. when step (a) does not resolve: the frozen lookup of version 2 with the map v0, steps a and b (`par_kcal_v2.resolve_trace`, guard included): RIGHT (the true category's row),
     WRONG (another category's row) or no row (also when the guard refuses); which alias fired and its `relation` are recorded.
All of this is done through the frozen functions (`par_kcal_v2.resolve_trace`, `par_kcal_v2.read_alias_pairs`, `par_kcal_price.norm_name`), not copies of them.

Outputs (in --out-dir; deterministic, no clock, byte-identical on a second run): summary.json, summary.md, cases.csv (every row where an alias matched), per_alias.csv, README.md;
and --v1-path (results/par_kcal/vocab/aliases_v1.csv) only when the rule removes a block.

Usage (from the checkout root, through the wrapper):  bash /home/nate/data/foodseg_par/kcal/run_py.sh script results/par_kcal/scripts/k10_vocab_check.py [--out-dir DIR] [--v1-path PATH]
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAIRS_DIR = "/home/nate/data/foodseg_main/for_par/name_pairs"
PAIR_FILES = {"dev": PAIRS_DIR + "/dev.csv", "val": PAIRS_DIR + "/val.csv"}
FOREIGN_ROOT = "/home/nate/data/foodseg_main/"
FORBIDDEN_FRAGMENTS = ("sealedfam", "sealed1_fit", "state-of-work-and-fixes", ".env.mac", "kcalpath/llm_cache")
HELDOUT2_DIR = os.path.abspath(str(ROOT / "results" / "par_kcal" / "heldout2"))
CENSUS = ROOT / "results" / "par_kcal" / "heldout2" / "census_names.csv"
TABLE = ROOT / "results" / "par_kcal" / "v2" / "table.json"
TABLE_SHA = ROOT / "results" / "par_kcal" / "v2" / "table.sha256.txt"
ALIASES_V0 = ROOT / "results" / "par_kcal" / "vocab" / "aliases_v0.csv"
OUT_DIR = ROOT / "results" / "par_kcal" / "vocab" / "check_v0"
V1_PATH = ROOT / "results" / "par_kcal" / "vocab" / "aliases_v1.csv"
V1_LABEL_PATH = "results/par_kcal/vocab/aliases_v1.csv"
RULE_FILE = "/home/nate/data/foodseg_par/coord/entry_57_kcal_vocab_rule.md"

_OPENED_FOREIGN: list = []


def _audit(event, args):
    """Refuse the forbidden opens (see the module text) and list what was opened under /home/nate/data/foodseg_main/."""
    if event != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    try:
        p = os.path.abspath(os.fsdecode(args[0]))
    except (TypeError, ValueError):
        return
    if p.startswith(FOREIGN_ROOT):
        if p not in PAIR_FILES.values():
            raise PermissionError(f"refused: {p} is not one of the two allowed name-pair files")
        _OPENED_FOREIGN.append(p)
    for frag in FORBIDDEN_FRAGMENTS:
        if frag in p:
            raise PermissionError(f"refused: {p} holds the forbidden fragment {frag!r}")
    if p.startswith(HELDOUT2_DIR + os.sep) and p != os.path.abspath(str(CENSUS)):
        raise PermissionError(f"refused: {p} is in results/par_kcal/heldout2/ and is not census_names.csv")


sys.addaudithook(_audit)                              # before any project import: every open() from here on goes through the filter above

from eval import par_kcal_price as P            # noqa: E402
from eval import par_kcal_v2 as V2              # noqa: E402

SETS = ("dev", "val")
ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
COLUMNS = ["set", "arm", "scene", "gid", "found", "row_item", "pred_name", "true_name", "exact", "category", "family", "mesh", "recipe"]
README_ROWS = {"dev": 240, "val": 1905}               # row counts of the pairs README, section 4 (the files are not opened by any other count)
BLOCKS = ("nonko", "ko")
BLOCK_TEXT = {"nonko": "non-kind-of", "ko": "kind-of"}
BLOCK_SHORT = {"nonko": "NK", "ko": "K"}
RELATIONS = {"synonym", "regional", "spelling", "menu", "abbrev", "kind-of"}
ALIAS_COLUMNS = ["alias", "row_name", "relation", "note"]
KEYS = (["rows", "no_true_row", "a_true", "a_other", "not_a"]
        + [f"{b}_{k}" for b in BLOCKS for k in ("right", "wrong", "norow", "guard")]
        + ["ntr_a", "ntr_not_a", "ntr_nonko", "ntr_ko", "ntr_guard"])
SCENE_RE = re.compile(r"^s(\d{6})$")


def block_of(relation: str) -> str:
    return "ko" if relation == "kind-of" else "nonko"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def parse_csv(raw: bytes) -> tuple:
    rd = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
    rows = list(rd)
    return list(rd.fieldnames or []), rows


def pct(a, b) -> str:
    return f"{100.0 * a / b:.1f}%" if b else "n/a"


def esc(s) -> str:
    return str(s).replace("|", "\\|")


def md_table(heads, rows) -> str:
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" for _ in heads) + "|"]
    out += ["| " + " | ".join(esc(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


# ===================================================================== inputs ======================================================================
def load_pairs() -> tuple:
    """The rows (dicts) of dev.csv then val.csv, with a name, and the input facts."""
    allrows, facts = [], {}
    for sname in SETS:
        raw = Path(PAIR_FILES[sname]).read_bytes()
        fields, rows = parse_csv(raw)
        if fields != COLUMNS:
            raise RuntimeError(f"{sname}.csv: the header is not the 13 expected columns")
        if len(rows) != README_ROWS[sname]:
            raise RuntimeError(f"{sname}.csv: {len(rows)} rows, the pairs README says {README_ROWS[sname]}")
        bad_set = sum(1 for r in rows if r["set"] != sname)
        if bad_set:
            raise RuntimeError(f"{sname}.csv: {bad_set} rows with another `set` value")
        arms = Counter(r["arm"] for r in rows)
        if set(arms) != set(ARMS):
            raise RuntimeError(f"{sname}.csv: arms {sorted(arms)} are not the five expected")
        for r in rows:
            m = SCENE_RE.match(r["scene"])
            if not m or 996000 <= int(m.group(1)) <= 997999 or r["scene"].startswith("c2_"):
                raise RuntimeError(f"{sname}.csv: scene {r['scene']!r} is outside the allowed scene ids")
        named = [r for r in rows if r["pred_name"].strip() != ""]
        blank = sum(1 for r in rows if r["pred_name"] != "" and r["pred_name"].strip() == "")
        found_ok = all((r["found"] == "1") == (r["pred_name"] != "") for r in rows)
        facts[sname] = {"path": PAIR_FILES[sname], "sha256": sha256_bytes(raw), "rows": len(rows), "rows_with_name": len(named),
                        "rows_without_name": len(rows) - len(named), "whitespace_only_names": blank, "found_equals_has_name": found_ok,
                        "rows_per_arm": {a: arms[a] for a in ARMS}, "named_rows_per_arm": {a: sum(1 for r in named if r["arm"] == a) for a in ARMS},
                        "empty_category_rows": sum(1 for r in named if r["category"].strip() == "")}
        allrows += named
    return allrows, facts


def build_world() -> dict:
    """The frozen version-2 table's rows plus, in memory, one placeholder row per census category without a row (key = the frozen normaliser's key of the category)."""
    tb = TABLE.read_bytes()
    want = TABLE_SHA.read_text(encoding="utf-8").split()[0]
    if sha256_bytes(tb) != want:
        raise RuntimeError("table.json does not match table.sha256.txt")
    table = json.loads(tb.decode("utf-8"))
    rows = dict(table["rows"])
    n_table = len(rows)
    craw = CENSUS.read_bytes()
    text = craw.decode("utf-8")
    census = list(csv.DictReader(io.StringIO("".join(ln for ln in text.splitlines(True) if not ln.startswith("#")), newline="")))
    placeholders = []
    for r in census:
        key = P.norm_name(r["category"])
        if P.norm_name(r["name"]) != key or r["norm_key"] != key:
            raise RuntimeError(f"census category {r['category']!r}: the key of the category, of the name and the norm_key column differ")
        if key not in rows:
            rows[key] = {"category": r["category"], "name": r["name"], "placeholder": True}
            placeholders.append(r["category"])
    r0 = sorted(r["category"] for r in census if r["status"] == "R0")
    if sorted(placeholders) != r0:
        raise RuntimeError("the census categories without a row in the table are not exactly those of status R0")
    if len(rows) != n_table + len(placeholders) or len({r["category"] for r in rows.values()}) != len(rows):
        raise RuntimeError("two categories share a key, or a category is listed twice")
    return {"table": {"rows": rows, "version": "in-memory check table"}, "rows": rows, "n_table_rows": n_table, "n_census": len(census), "n_placeholders": len(placeholders),
            "table_sha256": sha256_bytes(tb), "census_sha256": sha256_bytes(craw)}


def load_aliases(path) -> dict:
    """The map: pairs by the frozen reader, relations and notes by the csv module; normalised aliases are unique."""
    raw = Path(path).read_bytes()
    fields, rows = parse_csv(raw)
    if fields != ALIAS_COLUMNS:
        raise RuntimeError(f"{path}: the header is not {ALIAS_COLUMNS}")
    pairs = V2.read_alias_pairs(path)
    if pairs != [(r["alias"], r["row_name"]) for r in rows]:
        raise RuntimeError("the frozen reader and the csv module disagree on the alias pairs")
    bad = sorted({r["relation"] for r in rows} - RELATIONS)
    if bad:
        raise RuntimeError(f"unknown relations {bad}")
    info = {}
    for r in rows:
        k = P.norm_name(r["alias"])
        if k in info:
            raise RuntimeError(f"two aliases share the normalised form {k!r}")
        info[k] = dict(r)
    return {"raw": raw, "sha256": sha256_bytes(raw), "rows": rows, "pairs": pairs, "info": info,
            "n_block": {b: sum(1 for r in rows if block_of(r["relation"]) == b) for b in BLOCKS}}


class Resolver:
    """The frozen lookup of version 2 on the table with placeholders, steps a and b, once per distinct name."""

    def __init__(self, world, aliases):
        if tuple(V2.STEPS_IN_FORCE) != ("a", "b"):
            raise RuntimeError("the steps in force of version 2 are not a and b")
        self.table, self.pairs, self.info, self.cache = world["table"], aliases["pairs"], aliases["info"], {}

    def __call__(self, name: str) -> dict:
        if name in self.cache:
            return self.cache[name]
        tr = V2.resolve_trace(name, self.table, self.pairs, steps=("a", "b"))
        ta = V2.resolve_trace(name, self.table, None, steps=("a",))
        if (tr["step"] == "a") != (ta["step"] == "a") or (tr["step"] == "a" and tr["candidate_key"] != ta["candidate_key"]):
            raise RuntimeError(f"step (a) alone and steps a and b disagree on {name!r}")
        out = {"a_key": None, "alias": None, "relation": "", "block": "", "target_key": None, "refused": False}
        if tr["step"] == "a":
            out["a_key"] = tr["candidate_key"]
        elif tr["step"] == "b" or (tr["blocked"] and tr["blocked_step"] == "b"):
            info = self.info[tr["key"]]
            if P.norm_name(info["row_name"]) != tr["candidate_key"]:
                raise RuntimeError(f"alias {info['alias']!r}: the row of the lookup is not its target")
            out.update(alias=info["alias"], relation=info["relation"], block=block_of(info["relation"]), target_key=tr["candidate_key"], refused=bool(tr["blocked"]))
        self.cache[name] = out
        return out


def classify(rows, world, resolver) -> list:
    wr = world["rows"]
    out = []
    for r in rows:
        true_key = P.norm_name(r["category"])
        true_row = wr.get(true_key)
        res = resolver(r["pred_name"])
        if true_row is None:
            bucket = "no_true_row"
        elif res["a_key"] is not None:
            bucket = "a_true" if res["a_key"] == true_key else "a_other"
        else:
            bucket = "not_a"
        result = ""
        if res["alias"] is not None:
            if res["refused"]:
                result = "GUARD_REFUSED"
            elif true_row is None:
                result = "NO_TRUE_ROW"
            else:
                result = "RIGHT" if res["target_key"] == true_key else "WRONG"
        out.append({"set": r["set"], "arm": r["arm"], "scene": r["scene"], "gid": r["gid"], "pred_name": r["pred_name"], "category": r["category"], "exact": r["exact"],
                    "true_key": true_key, "true_cat": (true_row["category"] if true_row else ""), "a_resolved": res["a_key"] is not None,
                    "a_cat": (wr[res["a_key"]]["category"] if res["a_key"] is not None else ""),
                    "alias": res["alias"] or "", "relation": res["relation"], "block": res["block"],
                    "target_cat": (wr[res["target_key"]]["category"] if res["target_key"] else ""), "bucket": bucket, "result": result})
    return out


# ===================================================================== counts ======================================================================
def tally(recs) -> dict:
    c = dict.fromkeys(KEYS, 0)
    for r in recs:
        c["rows"] += 1
        if r["bucket"] == "no_true_row":
            c["no_true_row"] += 1
            if r["a_resolved"]:
                c["ntr_a"] += 1
            else:
                c["ntr_not_a"] += 1
                if r["result"] == "NO_TRUE_ROW":
                    c["ntr_" + r["block"]] += 1
                elif r["result"] == "GUARD_REFUSED":
                    c["ntr_guard"] += 1
        elif r["bucket"] in ("a_true", "a_other"):
            c[r["bucket"]] += 1
        else:
            c["not_a"] += 1
            for b in BLOCKS:
                if r["block"] == b and r["result"] == "RIGHT":
                    c[b + "_right"] += 1
                elif r["block"] == b and r["result"] == "WRONG":
                    c[b + "_wrong"] += 1
                else:
                    c[b + "_norow"] += 1
                    if r["block"] == b and r["result"] == "GUARD_REFUSED":
                        c[b + "_guard"] += 1
    if c["rows"] != c["no_true_row"] + c["a_true"] + c["a_other"] + c["not_a"]:
        raise RuntimeError("tally: the row partition does not add up")
    for b in BLOCKS:
        if c[b + "_right"] + c[b + "_wrong"] + c[b + "_norow"] != c["not_a"]:
            raise RuntimeError(f"tally: block {b} does not partition the rows not resolved by (a)")
    if c["no_true_row"] != c["ntr_a"] + c["ntr_not_a"] or c["ntr_nonko"] + c["ntr_ko"] + c["ntr_guard"] > c["ntr_not_a"]:
        raise RuntimeError("tally: the no-true-row partition does not add up")
    return c


def uniq(recs) -> list:
    """One record per distinct (pred_name, category) pair; the class of a row is a function of the pair alone."""
    seen, out = set(), []
    for r in recs:
        k = (r["pred_name"], r["category"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def all_scopes(recs) -> dict:
    out = {}
    for sname, sub in (("dev", [r for r in recs if r["set"] == "dev"]), ("val", [r for r in recs if r["set"] == "val"]), ("both", recs)):
        out[sname] = {}
        for arm in ARMS + ("all",):
            sel = [r for r in sub if arm == "all" or r["arm"] == arm]
            out[sname][arm] = {"rows": tally(sel), "pairs": tally(uniq(sel))}
    return out


def verdicts(c) -> dict:
    out = {}
    for b in BLOCKS:
        right, wrong = c[b + "_right"], c[b + "_wrong"]
        out[b] = {"block": BLOCK_TEXT[b], "right": right, "wrong": wrong, "verdict": "fails" if wrong > right else "stays"}
    return out


def per_alias(aliases, recs) -> list:
    rows_c, pairs_c = defaultdict(Counter), defaultdict(Counter)
    for r in recs:
        if r["alias"]:
            rows_c[r["alias"]][r["result"]] += 1
    for r in uniq(recs):
        if r["alias"]:
            pairs_c[r["alias"]][r["result"]] += 1
    out = []
    for a in aliases["rows"]:
        c, p = rows_c[a["alias"]], pairs_c[a["alias"]]
        out.append({"alias": a["alias"], "relation": a["relation"], "target": a["row_name"], "block": BLOCK_TEXT[block_of(a["relation"])],
                    "right": c["RIGHT"], "wrong": c["WRONG"], "guard_refused": c["GUARD_REFUSED"], "no_true_row": c["NO_TRUE_ROW"],
                    "matched_rows": sum(c.values()), "right_pairs": p["RIGHT"], "wrong_pairs": p["WRONG"]})
    return out


def wrong_cases(recs) -> list:
    g = defaultdict(lambda: {"rows": 0, "sets": set(), "arms": set()})
    for r in recs:
        if r["result"] == "WRONG":
            k = (r["pred_name"], r["category"], r["alias"], r["relation"], r["target_cat"])
            g[k]["rows"] += 1
            g[k]["sets"].add(r["set"])
            g[k]["arms"].add(r["arm"])
    out = [{"pred_name": k[0], "category": k[1], "alias": k[2], "relation": k[3], "target": k[4], "rows": v["rows"], "sets": "+".join(sorted(v["sets"])),
            "arms": len(v["arms"])} for k, v in g.items()]
    return sorted(out, key=lambda x: (-x["rows"], x["pred_name"], x["category"], x["alias"]))


def make_v1(raw: bytes, failing: list) -> tuple:
    """v0 without the aliases of the failing blocks: the lines of v0, same bytes, same order; returns (bytes, removed alias list)."""
    lines = raw.splitlines(keepends=True)
    keep, removed = [lines[0]], []
    for ln in lines[1:]:
        recs = list(csv.reader([ln.decode("utf-8")]))
        if len(recs) != 1 or len(recs[0]) != len(ALIAS_COLUMNS):
            raise RuntimeError("an alias line of v0 is not one csv record of four fields")
        if block_of(recs[0][2]) in failing:
            removed.append(recs[0][0])
        else:
            keep.append(ln)
    return b"".join(keep), removed


# ===================================================================== writers =====================================================================
def scope_table(sc, unit, sname) -> str:
    heads = ["scope", "rows", "no true row", "(a) to true", "(a) to other", "not by (a)", "NK RIGHT", "NK WRONG", "NK none", "K RIGHT", "K WRONG", "K none"]
    rows = []
    for arm in ARMS + ("all",):
        c = sc[sname][arm][unit]
        rows.append([f"{sname} {'all arms' if arm == 'all' else arm}", c["rows"], c["no_true_row"], c["a_true"], c["a_other"], c["not_a"],
                     c["nonko_right"], c["nonko_wrong"], c["nonko_norow"], c["ko_right"], c["ko_wrong"], c["ko_norow"]])
    return md_table(heads, rows)


def result_sentence(verd, v1) -> str:
    """The one-sentence result, for the top of summary.md and for the README."""
    parts = "; ".join(f"{BLOCK_TEXT[b]} block RIGHT {verd[b]['right']}, WRONG {verd[b]['wrong']}" for b in BLOCKS)
    failing = [BLOCK_TEXT[b] for b in BLOCKS if verd[b]["verdict"] == "fails"]
    if not failing:
        return f"Both blocks stay ({parts}). No `aliases_v1.csv` is written."
    both = len(failing) == 2
    who = "Both blocks fail" if both else f"The {failing[0]} block fails"
    empty = ", which is the header line only (no alias is left)" if v1["aliases"] == 0 else ""
    return (f"{who} the rule ({parts}) and {'are' if both else 'is'} removed. `{V1_LABEL_PATH}` is written: v0 without {'them' if both else 'it'}{empty}: "
            f"{v1['aliases']} aliases ({v1['removed_aliases']} removed), sha256 `{v1['sha256']}`.")


def build_summary(facts, world, aliases, recs, sc, verd, v1, extra) -> dict:
    return {"label": "a names-only check of the vocabulary map v0 by the rule logged at 2026-12-06 20:59 CST; nothing fitted, nothing added to the map",
            "inputs": {"pairs": facts, "aliases_v0": {"path": "results/par_kcal/vocab/aliases_v0.csv", "sha256": aliases["sha256"], "aliases": len(aliases["rows"]),
                                                      "non_kind_of": aliases["n_block"]["nonko"], "kind_of": aliases["n_block"]["ko"]},
                       "table": {"path": "results/par_kcal/v2/table.json", "sha256": world["table_sha256"], "rows": world["n_table_rows"]},
                       "census": {"path": "results/par_kcal/heldout2/census_names.csv", "sha256": world["census_sha256"], "categories": world["n_census"],
                                  "placeholder_rows_in_memory": world["n_placeholders"]},
                       "rule_file": {"path": RULE_FILE, "sha256": extra["rule_sha256"]}},
            "opened_under_foodseg_main": sorted(set(_OPENED_FOREIGN)),
            "scopes": sc, "verdict": verd, "exact_equals_1": extra["exact1"], "v1": v1, "observations": extra["obs"]}


def build_summary_md(summary, aliases, sc, verd, v1, wrongs, pa, extra) -> str:
    both = sc["both"]["all"]["rows"]
    bothp = sc["both"]["all"]["pairs"]
    L = ["# K10n summary: names-only check of the vocabulary map v0", ""]
    L.append("**Result: " + result_sentence(verd, v1) + "**")
    L += ["", "Label: a names-only check of a blind vocabulary map by a rule that was logged before any name pair was opened (README). Nothing is fitted; nothing is added to the map.",
          "Data: every row with a pipeline name of `dev.csv` and `val.csv` of MAIN's name-pair export, the five arms together (BASE, CAP, SEG, FROZEN1, NAM8). Scope: the export is described "
          "as validation and development plates (its README); the two files have no dish-type column, so no plate/bowl split was made and none could be checked here.", "",
          "## 1. The rule's verdict", "",
          md_table(["block", "aliases in block", "RIGHT rows", "WRONG rows", "verdict"],
                   [[BLOCK_TEXT[b], aliases["n_block"][b], verd[b]["right"], verd[b]["wrong"], "FAILS: removed" if verd[b]["verdict"] == "fails" else "stays"] for b in BLOCKS]),
          "", "Counted over rows (not distinct names), both files, all five arms, among the rows whose name step (a) does not resolve and whose true category has a row. "
          "RIGHT: the fired alias sends the name to the row of the item's true category. WRONG: to the row of another category (also when the pipeline had named another food). "
          "A block fails when WRONG is greater than RIGHT.", "",
          "The same two numbers over distinct (pred_name, category) pairs (decides nothing): " + "; ".join(
              f"{BLOCK_TEXT[b]} RIGHT {bothp[b + '_right']}, WRONG {bothp[b + '_wrong']}" for b in BLOCKS) + ".", "",
          "## 2. Share of names resolved by step (a)", ""]
    share_rows = []
    for sname, label in (("dev", "dev.csv"), ("val", "val.csv"), ("both", "both files")):
        c = sc[sname]["all"]["rows"]
        has = c["rows"] - c["no_true_row"]
        share_rows.append([label, c["rows"], c["a_true"], pct(c["a_true"], c["rows"]), c["a_other"], pct(c["a_other"], c["rows"]), c["not_a"], pct(c["not_a"], c["rows"]),
                           c["no_true_row"], pct(c["a_true"], has)])
    L += [md_table(["scope (rows, all arms)", "rows with a name", "(a) to true row", "share", "(a) to another row", "share", "not by (a)", "share", "no true row",
                    "(a) to true, of rows with a true row"], share_rows), "",
          "Over distinct (pred_name, category) pairs, both files, all arms: " + f"{bothp['rows']} pairs, (a) to true row {bothp['a_true']} ({pct(bothp['a_true'], bothp['rows'])}), "
          f"(a) to another row {bothp['a_other']}, not by (a) {bothp['not_a']}, no true row {bothp['no_true_row']}.", "",
          "## 3. Counts by file and arm (rows)", "",
          "Columns: `rows` rows with a pipeline name; `no true row` the true category has no row (neither the frozen table nor a census placeholder); `(a) to true` / `(a) to other` "
          "step (a) resolves the name to the row of the true category / of another category; `not by (a)` step (a) does not resolve. Of those, per block (NK non-kind-of, K kind-of): "
          "RIGHT, WRONG, none (no alias of the block resolves the name, or the guard refuses). Each block's three columns add up to `not by (a)`. The rule's verdict is the line "
          "`both all arms` of section 3; the other lines are information.", ""]
    for sname in ("dev", "val", "both"):
        L += [scope_table(sc, "rows", sname), ""]
    L += ["## 4. Counts by file and arm (distinct (pred_name, category) pairs)", "", "Same columns; each pair counted once within its line.", ""]
    for sname in ("dev", "val", "both"):
        L += [scope_table(sc, "pairs", sname), ""]
    L += ["## 5. The WRONG cases", ""]
    total_w = sum(w["rows"] for w in wrongs)
    if not wrongs:
        L += ["No row went to WRONG.", ""]
    else:
        shown = wrongs[:80]
        L += [f"{len(wrongs)} distinct (name, true category, alias) cases, {total_w} rows (all of them are lines of `cases.csv` with result WRONG). "
              + ("All are listed." if len(wrongs) <= 80 else "The first 80 by row count are listed."), "",
              md_table(["pipeline name", "true category", "alias fired", "relation", "sent to the row of", "rows", "set", "arms"],
                       [[w["pred_name"], w["category"], w["alias"], w["relation"], w["target"], w["rows"], w["sets"], w["arms"]] for w in shown]), ""]
    fired = [a for a in pa if a["right"] + a["wrong"] > 0]
    L += ["## 6. Aliases that fired", "",
          f"{len(fired)} of {len(pa)} aliases resolved at least one row to a RIGHT or WRONG row (full list, with the guard refusals, in `per_alias.csv`). Aliases with WRONG > 0:", ""]
    bad = sorted((a for a in pa if a["wrong"] > 0), key=lambda a: (-a["wrong"], a["right"], a["alias"]))
    L += [md_table(["alias", "relation", "target row", "RIGHT", "WRONG"], [[a["alias"], a["relation"], a["target"], a["right"], a["wrong"]] for a in bad[:60]]) if bad else "None.", ""]
    if len(bad) > 60:
        L += [f"(first 60 of {len(bad)} listed)", ""]
    o = extra["obs"]
    L += ["## 7. Aside: rows whose true category has no row", ""]
    if both["no_true_row"] == 0:
        L += [f"None: the true category of each of the {both['rows']} rows with a name is a row of the frozen table or one of the census placeholders, so the bucket "
              "`no true row` is empty.", ""]
    else:
        L += [f"{both['no_true_row']} of {both['rows']} rows with a name ({pct(both['no_true_row'], both['rows'])}) have a true category that is neither a row of the frozen table nor a "
              f"census placeholder; they take no part in RIGHT / WRONG. Of them, step (a) resolves {both['ntr_a']} to some row, an alias of the map passes the guard for "
              f"{both['ntr_nonko']} (non-kind-of) and {both['ntr_ko']} (kind-of) rows, and the guard refuses {both['ntr_guard']}. By the letter of the rule's WRONG these alias "
              "resolutions would count as WRONG; the brief of this check keeps them out of the two numbers, so they decide nothing.", ""]
    if o["categories_without_row"]:
        L += ["True categories without a row (rows with a name, all arms, both files): " + ", ".join(f"{c} ({n})" for c, n in o["categories_without_row"]) + ".", ""]
    e1 = extra["exact1"]
    L += ["## 8. Sanity: rows the pairs file marks `exact` = 1", "",
          f"{e1['rows']} rows have `exact` = 1 (the pipeline's name equals the true name after the pairs file's own normalisation). Of them, step (a) of the frozen lookup resolves "
          f"{e1['a_true']} to the true row, {e1['a_other']} to another row; {e1['not_a']} are not resolved by (a) and {e1['no_true_row']} have no true row.", "",
          "## Observations, not acted on", "",
          f"- Aliases whose WRONG is greater than their RIGHT: {len(o['aliases_wrong_gt_right'])}"
          + (": " + "; ".join(f"`{a}` ({rel}, RIGHT {r}, WRONG {w})" for a, rel, r, w in o["aliases_wrong_gt_right"][:40]) if o["aliases_wrong_gt_right"] else "")
          + (f" (first 40 of {len(o['aliases_wrong_gt_right'])})" if len(o["aliases_wrong_gt_right"]) > 40 else "") + ". The rule judges blocks, not single aliases: no alias was judged on its own and none was changed.",
          ("- The aliases with the most WRONG rows: " + ", ".join(f"`{a}` {w}" for a, w in o["top_wrong_aliases"]) + f"; together {sum(w for _, w in o['top_wrong_aliases'])} of the "
           f"{o['wrong_rows_total']} WRONG rows ({pct(sum(w for _, w in o['top_wrong_aliases']), o['wrong_rows_total'])}). The rule counts a row WRONG whatever the reason (a name the "
           "pipeline gave to an item of another category, or an alias that is wrong); no reason was looked into.") if o["top_wrong_aliases"] else "- No row went to WRONG.",
          f"- Rows not resolved by step (a) and not resolved by the map either (no alias, or the guard refused), among rows with a true row: {o['rows_neither']} of {both['not_a']} "
          f"({pct(o['rows_neither'], both['not_a'])}); {o['names_neither']} distinct names. The names are not listed anywhere in these outputs, so that no alias can be written from them.",
          f"- Rows resolved by step (a) to the row of a category other than the item's own: {both['a_other']} ({pct(both['a_other'], both['rows'])}); the map is not involved.",
          f"- Guard refusals of an alias among rows with a true row: non-kind-of {both['nonko_guard']}, kind-of {both['ko_guard']} (counted in `none` of the blocks).", ""]
    return "\n".join(L)


def build_readme(rule_text, summary, aliases, sc, verd, v1) -> str:
    both = sc["both"]["all"]["rows"]
    f = summary["inputs"]["pairs"]
    L = ["# K10n: names-only check of the vocabulary map v0 on two files of name pairs", "",
         "Label: a names-only check of a blind vocabulary map by a rule that was logged before any name pair was opened. Nothing is fitted; nothing is added to the map; the pair files "
         "hold no volume, mass, density or kcal. Scope: the pair files are described as plates (95 validation plates, 21 older development plates); they have no dish-type column, so no "
         "plate/bowl split was made and none could be checked here.", "",
         "## The rule, word for word", "",
         f"Copied from `{RULE_FILE}` (sha256 `{summary['inputs']['rule_file']['sha256']}`); the planner logged it at 20:59 CST on 2026-12-06, before any name pair was opened by this session.", "",
         "```text", rule_text.strip("\n"), "```", "",
         "As applied here (brief K10n, section 1): the two blocks of `results/par_kcal/vocab/aliases_v0.csv` (sha256 `" + aliases["sha256"] + f"`) are the {aliases['n_block']['nonko']} aliases "
         f"whose `relation` is not `kind-of` and the {aliases['n_block']['ko']} `kind-of` aliases. Counted over the rows whose pipeline name step (a) does not resolve, all arms (and both "
         "files) together: a block stays unless it sends more rows to the row of ANOTHER category (WRONG) than to the row of the item's true category (RIGHT). A block that fails is "
         "removed (`aliases_v1.csv` = v0 without it: same columns, same order, nothing added, nothing else removed). The table is the frozen version-2 table (55 rows) plus, in memory, "
         f"a placeholder row for each of the {summary['inputs']['census']['placeholder_rows_in_memory']} census categories without a row; steps a and b of the frozen lookup "
         "(`par_kcal_v2.resolve_trace`, guard included).", "",
         "## Result", "", result_sentence(verd, v1), ""]
    for b in BLOCKS:
        L.append(f"- {BLOCK_TEXT[b]} block ({aliases['n_block'][b]} aliases): RIGHT {verd[b]['right']}, WRONG {verd[b]['wrong']}: " + ("FAILS, removed." if verd[b]["verdict"] == "fails" else "stays."))
    L += [f"- Rows with a pipeline name: {both['rows']} (dev {sc['dev']['all']['rows']['rows']}, val {sc['val']['all']['rows']['rows']}); step (a) resolves {both['a_true']} "
          f"({pct(both['a_true'], both['rows'])}) to the true row and {both['a_other']} to another row; {both['not_a']} are not resolved by (a) and have a true row; "
          f"{both['no_true_row']} have no true row."]
    if v1["written"] and v1["aliases"] == 0:
        L += ["- With no alias left, step (b) of the frozen lookup finds nothing: a name has a row by step (a) alone (a mechanical consequence of the rule; nothing was decided beyond it)."]
    L += ["", "Tables by file and arm, over rows and over distinct pairs, the WRONG cases, the counts per alias and the observations that were not acted on are in `summary.md`.", "",
          "## What was opened", "",
          "- By the script, from `/home/nate/data/foodseg_main/for_par/name_pairs/`: `val.csv` and `dev.csv`, named in full (sha256 `" + f["val"]["sha256"] + "` and `" + f["dev"]["sha256"] +
          "`; they agree with the table of section 3 of the pairs README). An audit hook refuses every other open under `/home/nate/data/foodseg_main/`; the list of what was opened there "
          "is `opened_under_foodseg_main` of `summary.json`.",
          "- By hand (the Read tool, not by the script): that folder's `README.md`, nothing else of it.",
          "- The two files of names of a sealed test set in that folder were not opened, listed, counted, searched or globbed; no other path under `/home/nate/data/foodseg_main/`, nothing "
          "of `results/par_kcal/heldout2/` except `census_names.csv`, nothing of the other session's worktree, no web, no paid API, no cluster.",
          "- Read for the data and the method, not edited: `results/par_kcal/vocab/aliases_v0.csv` and its README, `results/par_kcal/v2/table.json` (and its sha256 file), "
          "`results/par_kcal/heldout2/census_names.csv`, `pipeline/eval/par_kcal_v2.py` (the lookup), `pipeline/eval/par_kcal_price.py` (the normaliser's wrapper), the lines of "
          "`pipeline/eval/par_kcal_truth.py` that load the frozen normaliser, `pipeline/tests/test_par_kcal_vocab.py` and `results/par_kcal/scripts/k9_census.py` (how the check table is built "
          "in memory; conventions), `scripts/famm_seal_check.py`; outside git, the brief of this check, the planner's rule file above and the status file of the worker that made the map.", "",
          "## Files", "",
          "- `summary.json`, `summary.md`: the tables and the verdict.", "- `cases.csv`: every row where an alias matched (set, arm, scene, gid, pred_name, category, alias, relation, block, target row, true row, result).",
          "- `per_alias.csv`: every alias of v0 with its RIGHT and WRONG counts (and the guard refusals).",
          "- `README.md`: this file.", "- `indep_check.txt`: the report of `../../scripts/k10_indep.py`, an independent recount (its own reading of the files and its own loops) of every number and line of "
          "the files above and of the v1 file.", "- `../../scripts/k10_vocab_check.py`: the script that made the files above."]
    if v1["written"]:
        L += ["- `../aliases_v1.csv`: the map after the rule; `../../../../pipeline/tests/test_par_kcal_vocab_v1.py`: its tests."]
    L += ["", "## Reproduce", "",
          "From the checkout root: `bash /home/nate/data/foodseg_par/kcal/run_py.sh script results/par_kcal/scripts/k10_vocab_check.py` (optionally `--out-dir DIR --v1-path PATH`); a second run "
          "gives byte-identical files (no clock in them).", ""]
    return "\n".join(L)


def write_csv(path, header, rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    Path(path).write_bytes(buf.getvalue().encode("utf-8"))


# ===================================================================== main ========================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    ap.add_argument("--v1-path", default=str(V1_PATH))
    ap.add_argument("--aliases", default=str(ALIASES_V0))
    ap.add_argument("--rule-file", default=RULE_FILE)
    a = ap.parse_args(argv)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rule_raw = Path(a.rule_file).read_bytes()
    world = build_world()
    aliases = load_aliases(a.aliases)
    rows, facts = load_pairs()
    resolver = Resolver(world, aliases)
    recs = classify(rows, world, resolver)
    sc = all_scopes(recs)
    verd = verdicts(sc["both"]["all"]["rows"])
    pa = per_alias(aliases, recs)
    wrongs = wrong_cases(recs)
    both = sc["both"]["all"]["rows"]

    failing = [b for b in BLOCKS if verd[b]["verdict"] == "fails"]
    v1 = {"written": bool(failing), "removed_blocks": [BLOCK_TEXT[b] for b in failing], "path": V1_LABEL_PATH, "sha256": None, "aliases": None, "removed_aliases": 0}
    v1_path = Path(a.v1_path)
    if failing:
        data, removed = make_v1(aliases["raw"], failing)
        v1_path.parent.mkdir(parents=True, exist_ok=True)
        v1_path.write_bytes(data)
        v1.update(sha256=sha256_bytes(data), aliases=len(aliases["rows"]) - len(removed), removed_aliases=len(removed))
    elif v1_path.exists():
        raise RuntimeError(f"{v1_path} exists although no block fails; remove it by hand")

    neither_names = {r["pred_name"] for r in recs if r["bucket"] == "not_a" and not (r["result"] in ("RIGHT", "WRONG"))}
    cats_no_row = Counter(r["category"] for r in recs if r["bucket"] == "no_true_row")
    obs = {"aliases_wrong_gt_right": [(x["alias"], x["relation"], x["right"], x["wrong"]) for x in pa if x["wrong"] > x["right"]],
           "rows_neither": both["not_a"] - sum(both[b + k] for b in BLOCKS for k in ("_right", "_wrong")), "names_neither": len(neither_names),
           "categories_without_row": sorted(cats_no_row.items(), key=lambda kv: (-kv[1], kv[0])),
           "top_wrong_aliases": [(x["alias"], x["wrong"]) for x in sorted((x for x in pa if x["wrong"] > 0), key=lambda x: (-x["wrong"], x["alias"]))[:3]],
           "wrong_rows_total": both["nonko_wrong"] + both["ko_wrong"]}
    extra = {"rule_sha256": sha256_bytes(rule_raw), "exact1": tally([r for r in recs if r["exact"] == "1"]), "obs": obs}
    summary = build_summary(facts, world, aliases, recs, sc, verd, v1, extra)

    (out_dir / "summary.json").write_bytes((json.dumps(summary, indent=1) + "\n").encode("utf-8"))
    (out_dir / "summary.md").write_bytes((build_summary_md(summary, aliases, sc, verd, v1, wrongs, pa, extra) + "\n").encode("utf-8"))
    (out_dir / "README.md").write_bytes((build_readme(rule_raw.decode("utf-8"), summary, aliases, sc, verd, v1) + "\n").encode("utf-8"))
    write_csv(out_dir / "cases.csv", ["set", "arm", "scene", "gid", "pred_name", "category", "alias", "relation", "block", "target_row", "true_row", "result"],
              [[r["set"], r["arm"], r["scene"], r["gid"], r["pred_name"], r["category"], r["alias"], r["relation"], BLOCK_TEXT[r["block"]], r["target_cat"], r["true_cat"], r["result"]]
               for r in recs if r["result"]])
    write_csv(out_dir / "per_alias.csv", ["alias", "relation", "target", "right", "wrong", "block", "guard_refused", "no_true_row", "matched_rows", "right_pairs", "wrong_pairs"],
              [[x["alias"], x["relation"], x["target"], x["right"], x["wrong"], x["block"], x["guard_refused"], x["no_true_row"], x["matched_rows"], x["right_pairs"], x["wrong_pairs"]]
               for x in pa])
    opened = sorted(set(_OPENED_FOREIGN))
    if opened != sorted(PAIR_FILES.values()):
        raise RuntimeError(f"opened under foodseg_main: {opened}")
    print(f"rows {both['rows']}; verdicts " + "; ".join(f"{BLOCK_TEXT[b]} RIGHT {verd[b]['right']} WRONG {verd[b]['wrong']} {verd[b]['verdict']}" for b in BLOCKS)
          + f"; v1 written {v1['written']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
