"""thinprior_doc: section 1 of docs/FULL_PLATES_THIN.md (the stage-4A worker's text, written after the freeze), generated from the committed files; `--check` regenerates it and compares.

    PYTHONPATH=pipeline:. python3 -m tools.thinprior_doc [--write | --check] [--doc docs/FULL_PLATES_THIN.md]

Every number and every name of the section comes from results/fullplates/thin/{names.csv, prior_answers.jsonl, prior_table.csv, prior_meta.json, mutants_prior.json, worker_log.txt} (read here) or from the
repository history (the commit that added prior_table.csv); nothing is typed by hand.  The text is a fixed template with those values put in.  Numbers of the table are printed with 3 significant digits (the
table itself holds 9).  --write appends the section to the document when the document is still exactly the planner's part (the declaration followed by the planner's amendments A1, A2 and A3; every file
pinned by its own length and sha256, PLANNER_PARTS) and refuses otherwise; --check verifies that the document still begins with those files byte for byte and that the rest equals the regenerated section byte for byte
(so every number of it is a number of the files; section 1 ends at the heading '## 2. ' of the stage-4B worker's text, which has its own generator and tests).  The worker log must not grow after the section is written.  The section holds no code fence (the prompt of 0.2 stays the only fenced block that the tests look for).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from eval import thinprior as T

HEADING = "## 1. The prior table (stage 4A; written after the freeze)"
SECTION0_BYTES = 14224 + 1214                                  # the declaration and amendment A1: what the text of section 1 cites ("its first 15438 bytes have sha256 f559658b...")
SECTION0_SHA256 = "f559658b6040e81813a8834feb8d4a536788d354184fbe8fb6acb6b17c61801f"
# The planner's part of the document ("section 0"): files of /home/nate/data/foodseg_main/fullplates/, each copied byte for byte, in this order; each is pinned by its length and its own sha256.
PLANNER_PARTS = (
    ("DECL_STAGE4.md", 14224, "2f288298df4f4683554ca50d44afa302a226de880ec09e73156b875325aa8a4c"),
    ("AMEND_STAGE4_A1.md", 1214, "c2e9404cee8a9844081a633e6a1e6cedb152d0ff614227a14dd333a6427b5663"),
    ("AMEND_STAGE4_A2.md", 1221, "328f0cc97edfb1dc423273758aff0cc8d429a9c83c64dd315623a9efae21455e"),
    ("AMEND_STAGE4_A3.md", 3888, "6061bec92dedf9a4e70cfbe6c9313b35dffaaa3c0960298a297db4a487af6619"),
)
PLANNER_BYTES = sum(n for _, n, _ in PLANNER_PARTS)
LOG = T.THIN / "worker_log.txt"
MUTANTS = T.THIN / "mutants_prior.json"
TC = "tortilla chips"
TC_RANGE = (1.2, 2.5)                                          # 0.8 (b), inclusive


def g(x, nd: int = 3) -> str:
    return "-" if x is None else format(x, f".{nd}g")


def yn(x) -> str:
    return {True: "true", False: "false", None: "-"}[x]


def md(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(out)


def freeze_commit(repo=T.REPO) -> str:
    """The commit that added prior_table.csv (the freeze), from the history; 'unknown' when git cannot say."""
    try:
        p = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", "results/fullplates/thin/prior_table.csv"], cwd=repo, capture_output=True, text=True, timeout=60)
        ids = [x for x in p.stdout.split() if x]
        return ids[-1][:12] if ids else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def expectation_a(rows: dict) -> tuple[bool, list[str]]:
    """0.8 (a), mechanically: with the true names S holds 'tortilla chips' and no other name, and 'bell pepper' is not in S.  Evaluated on the truth-name source as a whole."""
    s_truth = sorted(n for n, r in rows.items() if "truth" in r["sources"].split("|") and r["in_S"])
    return s_truth == [TC] and not rows.get("bell pepper", {}).get("in_S", False), s_truth


def expectation_b(rows: dict) -> tuple[bool, list]:
    """0.8 (b): the typical thickness both models give for tortilla chips is between 1.2 and 2.5 mm (inclusive)."""
    r = rows.get(TC)
    typ = [None, None] if r is None else [r["j1_thk_typ"], r["j2_thk_typ"]]
    return all(x is not None and TC_RANGE[0] <= x <= TC_RANGE[1] for x in typ), typ


CST = timezone(timedelta(hours=-6))                              # the clock of the worker log


def log_facts(lines: list[str]) -> dict:
    """The times of the events the amendment asks about, read from the worker log: the stamp (first 23 characters, 'YYYY-MM-DD HH:MM:SS CST') of the line holding each marker."""
    def stamp(marker: str) -> str:
        for ln in lines:
            if marker in ln:
                return ln[:23]
        raise ValueError(f"the worker log has no line with {marker!r}")
    return dict(amend=stamp("amendment A1 message received"), start=stamp("starting the real calls"), freeze=stamp("FREEZE committed"), look=stamp("FIRST LOOK"))


def cst(iso_utc: str) -> str:
    return datetime.fromisoformat(iso_utc).astimezone(CST).strftime("%Y-%m-%d %H:%M:%S CST")


def q(names) -> str:
    return ", ".join('"' + n + '"' for n in names) or "none"


def kv(d: dict, fmt: str = "{} {}") -> str:
    return ", ".join(fmt.format(k, v) for k, v in d.items())


def build_section(thin=T.THIN, repo=T.REPO) -> str:
    thin = Path(thin)
    rows = T.load_table(thin / "prior_table.csv")
    meta = json.loads((thin / "prior_meta.json").read_text())
    names = T.read_names(thin / "names.csv")
    answers = T.read_answers(thin / "prior_answers.jsonl")
    lst = list(rows.values())
    counts = T.table_counts(lst)
    if json.loads(json.dumps(counts)) != meta["counts"]:
        raise ValueError("the counts of the table are not the counts recorded in the meta")
    rebuilt = T.table_bytes(T.build_table(names, answers))
    identical = rebuilt == (thin / "prior_table.csv").read_bytes() and hashlib.sha256(rebuilt).hexdigest() == meta["table_sha256"]
    mut = json.loads((thin / "mutants_prior.json").read_text()) if (thin / "mutants_prior.json").exists() else None
    log_lines = (thin / "worker_log.txt").read_text().splitlines()
    lf = log_facts(log_lines)
    both_sheet = sorted((r for r in lst if r["j1_sheet"] and r["j2_sheet"] and not r["in_S_any"]), key=lambda r: r["name"])
    tcr = rows.get(TC)
    tc_facts = ("" if tcr is None else
                f' "{TC}" itself: {"in S" if tcr["in_S"] else "not in S, first failing condition " + tcr["reason"]}; J1 `sheet` {yn(tcr["j1_sheet"])}, `air_under` {yn(tcr["j1_air_under"])}, '
                f'confidence {g(tcr["j1_confidence"])}; J2 `sheet` {yn(tcr["j2_sheet"])}, `air_under` {yn(tcr["j2_air_under"])}, confidence {g(tcr["j2_confidence"])}.')
    cost, dates, jm = meta["cost"], meta["dates"], meta["judges"]
    by_src = counts["by_sources"]
    a_ok, s_truth = expectation_a(rows)
    b_ok, tc_typ = expectation_b(rows)
    any_truth = sorted(n for n, r in rows.items() if "truth" in r["sources"].split("|") and r["in_S_any"])
    in_s = sorted((r for r in lst if r["in_S"]), key=lambda r: r["name"])
    any_not_s = sorted((r for r in lst if r["in_S_any"] and not r["in_S"]), key=lambda r: r["name"])
    disagree = sorted((r for r in lst if r["j1_sheet"] != r["j2_sheet"] or r["j1_air_under"] != r["j2_air_under"]), key=lambda r: r["name"])
    ret1 = ", ".join(f"`{k}` ({v} answers)" for k, v in jm["J1"]["returned"].items())
    ret2 = ", ".join(f"`{k}` ({v} answers)" for k, v in jm["J2"]["returned"].items())
    by_model = ", ".join("{}: {} calls, {:.6f} USD".format(k, v["calls"], v["usd"]) for k, v in cost["by_model"].items())
    in_s_src = kv(counts["in_S_by_sources"], "{}: {}") or "none"
    mut_txt = (f"{mut['n_caught']} of {mut['n_mutants']} one-line mutants of the module are caught by those tests (`results/fullplates/thin/mutants_prior.json`, for module sha256 {mut['module_sha256']}). "
               if mut else "")
    bp_in_s = rows.get("bell pepper", {}).get("in_S", False)
    bp_txt = ("" if "bell pepper" in rows else " (it is not a name of the list)")
    tc_txt = "" if TC in rows else " (the name is not in the list)"
    n_truth_s = sum(1 for r in lst if "truth" in r["sources"].split("|") and r["in_S"])
    n_chain_s = sum(1 for r in lst if "chain" in r["sources"].split("|") and r["in_S"])
    truth_n = sum(1 for r in lst if "truth" in r["sources"].split("|"))
    chain_n = sum(1 for r in lst if "chain" in r["sources"].split("|"))
    L = []
    L.append(HEADING)
    L.append("")
    L.append("*The stage-4A worker's text, not the planner's. Section 0 above is the planner's declaration and amendment A1 and is unchanged (its first 15438 bytes have sha256 "
             + SECTION0_SHA256 + "). This section is generated from the committed files `results/fullplates/thin/names.csv`, `prior_answers.jsonl`, `prior_table.csv`, `prior_meta.json`, `mutants_prior.json` and "
             "`worker_log.txt` by `python3 -m tools.thinprior_doc`, and `python3 -m tools.thinprior_doc --check` regenerates it and compares it with this text, so every number and every name in it is taken from those "
             "files (numbers of the table are printed here with 3 significant digits, the table holds 9). No volume of any arm has been computed, opened or looked at in this stage.*")
    L.append("")
    L.append("### 1.1 What ran")
    L.append("")
    L.append(f"* Code: `pipeline/eval/thinprior.py` (sha256 {meta['module_sha256']} at the freeze), tests `pipeline/tests/test_thinprior.py`; {mut_txt}"
             f"The prompt of 0.2 is the constant `PROMPT` (sha256 {meta['prompt_sha256']}); a test compares it byte for byte with the text between the code fences of 0.2 of this document.")
    L.append(f"* Names: {counts['names']} distinct names, used as written: {by_src.get('truth', 0)} only in the truth rows, {by_src.get('chain', 0)} only in the chain's names, {by_src.get('truth|chain', 0)} in both "
             f"(`names.csv`, sha256 {meta['names_sha256']}; only the name columns of `rows_slim3.csv.gz` and of `tv_rows_{{val,s1_main,s1_v3b}}.csv` were read).")
    L.append(f"* Models: J1 requested `{jm['J1']['requested']}`, answered as {ret1}; J2 requested `{jm['J2']['requested']}`, answered as {ret2}. Reasoning effort `{meta['reasoning_effort']}`. "
             f"Temperature: {meta['temperature']}. Response format `{meta['response_format']}`, max_output_tokens {meta['max_output_tokens']}, store {str(meta['store']).lower()}. "
             "One request per name and model, whose only content is the prompt with the name.")
    L.append(f"* Parse: J1 {kv(counts['j1_parse'])}; J2 {kv(counts['j2_parse'])} (ok = the first answer parsed, repeat = the one repeat was needed and parsed, unparsable = both answers failed, so `sheet` false). "
             f"Stop reasons of the answers: {kv(meta['stop_reasons'])}.")
    L.append(f"* Cost: {cost['total_usd']:.6f} USD in {cost['real_calls']} real calls ({by_model}) against the stage cap of {cost['stage_cap_usd']:.2f} USD (the project stop was {cost['project_stop_usd']:.0f} USD). "
             f"First call {dates['first_call_utc']}, last call {dates['last_call_utc']} (UTC); the table was built {dates['table_built']}.")
    L.append(f"* Frozen: `prior_table.csv` sha256 {meta['table_sha256']} (committed with `prior_answers.jsonl`, sha256 {meta['answers_sha256']}, and `prior_meta.json` in commit {freeze_commit(repo)}). The table is a pure "
             f"function of `names.csv` and `prior_answers.jsonl`: `python3 -m eval.thinprior table --check` rebuilds it; rebuilt when this section was generated: "
             f"{'identical (same bytes, same sha256)' if identical else 'NOT identical'}.")
    L.append("")
    L.append("### 1.2 Amendment A1: what the worker had done when it arrived, and what it had looked at")
    L.append("")
    L.append("The worker's own log (`results/fullplates/thin/worker_log.txt`), verbatim, in the clock of the machine (CST); the calls themselves are timed by the stage's ledger (UTC, above):")
    L.append("")
    L += ["    " + ln for ln in log_lines]
    L.append("")
    before_after = "after" if lf["look"] > lf["freeze"] else "BEFORE"
    L.append(f"In plain words, from the log and the ledger. When amendment A1 arrived ({lf['amend']}) no real call had been made and no answer existed. The first real call of this stage is at {dates['first_call_utc']} UTC = "
             f"{cst(dates['first_call_utc'])} (from the ledger; the log line 'starting the real calls' is at {lf['start']}), after the declaration and the amendment were committed and after the module, its tests, the "
             f"mutants and the name list were committed. The freeze commit is logged at {lf['freeze']}; the worker first looked at the contents of an answer or of the table at {lf['look']}, {before_after} the freeze "
             "commit. Before it the worker had seen only aggregate counts printed by the commands (answered, repeats, cost, the number of names in S and in `in_S_any`), no name of S and no answer text.")
    L.append("")
    L.append("### 1.3 The class S (both models `sheet` and `air_under` true, the three numbers in both, typical thickness at most 8 mm, the two typical thicknesses less than a factor of 2 apart, both confidences at least 0.8)")
    L.append("")
    L.append(f"{counts['in_S']} of {counts['names']} names are in S ({in_s_src}). Columns: thickness = `thickness_mm` low/typical/high, L = `piece_max_dimension_mm`, H = `piece_max_height_mm`, conf = `confidence`; "
             "t, H, L in the last three columns are the geometric means of the two models' typical thickness, height and length (the numbers 0.3 uses).")
    L.append("")
    if in_s:
        hdr = ["name", "sources", "J1 thickness low/typ/high", "J1 L", "J1 H", "J1 conf", "J2 thickness low/typ/high", "J2 L", "J2 H", "J2 conf", "t mm", "H mm", "L mm"]
        L.append(md(hdr, [[r["name"], r["sources"], f"{g(r['j1_thk_low'])}/{g(r['j1_thk_typ'])}/{g(r['j1_thk_high'])}", g(r["j1_dim_mm"]), g(r["j1_height_mm"]), g(r["j1_confidence"]),
                           f"{g(r['j2_thk_low'])}/{g(r['j2_thk_typ'])}/{g(r['j2_thk_high'])}", g(r["j2_dim_mm"]), g(r["j2_height_mm"]), g(r["j2_confidence"]), g(r["t_mm"]), g(r["H_mm"]), g(r["L_mm"])] for r in in_s]))
        L.append("")
        L.append("The raw answers of these names (J1, then J2; the committed `prior_answers.jsonl` holds them with every repeat):")
        L.append("")
        for r in in_s:
            for j in T.JUDGES:
                recs = answers[(r["name"], j)]
                L.append(f"* {r['name']} / {j}: " + "; ".join(f"attempt {k}: `{' '.join(recs[k].split())}`" for k in sorted(recs)))
        L.append("")
    L.append("### 1.4 The class without the confidence condition (the read-out variant T_any of A1)")
    L.append("")
    L.append(f"{counts['in_S_any']} names are in `in_S_any` (the class as 0.2 wrote it), and of these {counts['in_S_any_not_S']} are not in S (the reason column names the first condition of the amended class that fails):")
    L.append("")
    if any_not_s:
        L.append(md(["name", "sources", "J1 confidence", "J2 confidence", "reason it is not in S", "t_any mm", "H_any mm", "L_any mm"],
                    [[r["name"], r["sources"], g(r["j1_confidence"]), g(r["j2_confidence"]), r["reason"], g(r["t_any_mm"]), g(r["H_any_mm"]), g(r["L_any_mm"])] for r in any_not_s]))
    else:
        L.append("No name is in `in_S_any` without being in S.")
    L.append("")
    L.append(f"Names where both models say `sheet` true but which are not in `in_S_any` ({len(both_sheet)}; the names that the read-out variants T_one and T_flat of 0.3 look at; the reason is the first failing condition of the class "
             "of 0.2):")
    L.append("")
    if both_sheet:
        L.append(md(["name", "sources", "J1 air_under", "J2 air_under", "J1 thickness typ/high", "J2 thickness typ/high", "J1 conf", "J2 conf", "reason"],
                    [[r["name"], r["sources"], yn(r["j1_air_under"]), yn(r["j2_air_under"]), f"{g(r['j1_thk_typ'])}/{g(r['j1_thk_high'])}", f"{g(r['j2_thk_typ'])}/{g(r['j2_thk_high'])}", g(r["j1_confidence"]),
                      g(r["j2_confidence"]), r["reason_any"]] for r in both_sheet]))
    else:
        L.append("There is no such name.")
    L.append("")
    L.append("### 1.5 The names where the two models disagree on `sheet` or on `air_under`")
    L.append("")
    L.append(f"`sheet` differs for {counts['sheet_disagree']} names and `air_under` for {counts['air_under_disagree']} (the sets overlap; `-` = no boolean answer: a name whose answers could not be parsed, or an `air_under` that is "
             f"missing). Both models say `sheet` true for {counts['both_sheet_true']} names; J1 says it for {counts['j1_sheet_true']}, J2 for {counts['j2_sheet_true']}; `air_under` true: J1 {counts['j1_air_under_true']}, "
             f"J2 {counts['j2_air_under_true']}.")
    L.append("")
    if disagree:
        L.append(md(["name", "sources", "J1 sheet", "J1 air_under", "J1 conf", "J2 sheet", "J2 air_under", "J2 conf"],
                    [[r["name"], r["sources"], yn(r["j1_sheet"]), yn(r["j1_air_under"]), g(r["j1_confidence"]), yn(r["j2_sheet"]), yn(r["j2_air_under"]), g(r["j2_confidence"])] for r in disagree]))
    L.append("")
    L.append("### 1.6 Counts per source")
    L.append("")
    srcs = sorted({r["sources"] for r in lst}, key=lambda s: ("truth" not in s, s))

    def row_of(s):
        sel = [r for r in lst if s is None or r["sources"] == s]
        return ["all" if s is None else s, len(sel), sum(r["in_S"] for r in sel), sum(r["in_S_any"] for r in sel), sum(1 for r in sel if r["j1_sheet"]), sum(1 for r in sel if r["j2_sheet"]),
                sum(1 for r in sel if r["j1_sheet"] and r["j2_sheet"])]
    L.append(md(["names occurring in", "names", "in S", "in S_any", "J1 sheet true", "J2 sheet true", "both sheet true"], [row_of(s) for s in srcs] + [row_of(None)]))
    L.append("")
    L.append(f"Truth names (those occurring in `rows_slim3.csv.gz`): {truth_n}, of which {n_truth_s} in S. Chain names (those occurring in the three `tv_rows` files): {chain_n}, of which {n_chain_s} in S.")
    L.append("")
    L.append("### 1.7 The expectations (a) and (b) of 0.8, judged mechanically from the table (not explained away)")
    L.append("")
    L.append(f"* **(a) {'HELD' if a_ok else 'FAILED'}.** (a) says that, with the true names, S holds \"{TC}\" and no other name of the FIT and validation families, and that \"bell pepper\" is not in S. Evaluated on the "
             f"truth-name source as a whole (the HOLD families' names are in it; the planner reads this against the HOLD list), the truth names in S are: {q(s_truth)}. "
             f"\"bell pepper\" is {'in' if bp_in_s else 'not in'} S{bp_txt}. The same on the class without the confidence condition: the truth names in `in_S_any` are {q(any_truth)}.{tc_facts}")
    L.append(f"* **(b) {'HELD' if b_ok else 'FAILED'}.** (b) says that the typical thickness the models give for \"{TC}\" is between {TC_RANGE[0]} and {TC_RANGE[1]} mm: J1 gives {g(tc_typ[0])} mm, J2 gives {g(tc_typ[1])} mm{tc_txt}.")
    L.append("")
    L.append("Nothing in this section changes the prompt, the class rule or a number of the table; they are frozen by the commit named in 1.1.")
    return "\n".join(L) + "\n"


def planner_problem(b: bytes) -> str | None:
    """None when b begins with the planner's files, each byte for byte (its length and sha256 are pinned in PLANNER_PARTS), one after the other; otherwise a sentence naming the first part that differs."""
    pos = 0
    for name, n, sha in PLANNER_PARTS:
        if hashlib.sha256(b[pos:pos + n]).hexdigest() != sha:
            return f"section 0: the planner's file {name} (bytes {pos} to {pos + n} of the document) is not the committed text any more"
        pos += n
    return None


def write(doc: Path, thin=T.THIN, repo=T.REPO) -> None:
    b = doc.read_bytes()
    if len(b) != PLANNER_BYTES or planner_problem(b) is not None:
        raise SystemExit("REFUSED: the document is not exactly the planner's part (the declaration followed by the amendments; section 1 exists already, or section 0 was edited)")
    doc.write_bytes(b + ("\n" + build_section(thin, repo)).encode("utf-8"))


def section1_bytes(b: bytes) -> bytes:
    """Section 1 as it stands in the document: from the end of the planner's part up to the heading of section 2, the first line that begins with '## 2. ' (the stage-4B worker's sections follow
    it; they are pinned by their own generator and tests), or to the end when there is no such heading."""
    rest = b[PLANNER_BYTES:]
    i = rest.find(b"\n## 2. ")
    return rest if i < 0 else rest[:i]


def check(doc: Path, thin=T.THIN, repo=T.REPO) -> tuple[bool, str]:
    b = doc.read_bytes()
    why = planner_problem(b)
    if why is not None:
        return False, why
    want = ("\n" + build_section(thin, repo)).encode("utf-8")
    have = section1_bytes(b)
    if have != want:
        i = next((k for k, (x, y) in enumerate(zip(have, want)) if x != y), min(len(have), len(want)))
        return False, f"section 1 differs from the regenerated text at byte {i} of the section (document {len(have)} bytes, regenerated {len(want)} bytes)"
    pins = "; ".join(f"{name} {n} bytes sha256 {sha}" for name, n, sha in PLANNER_PARTS)
    return True, f"section 1 equals the text regenerated from the committed files ({len(want)} bytes); section 0 is intact (the planner's part, {PLANNER_BYTES} bytes: {pins})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--doc", type=Path, default=T.DOC)
    ap.add_argument("--thin", type=Path, default=T.THIN)
    ap.add_argument("--repo", type=Path, default=T.REPO, help="the repository whose history names the freeze commit")
    g_ = ap.add_mutually_exclusive_group()
    g_.add_argument("--write", action="store_true")
    g_.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        write(a.doc, a.thin, a.repo)
        print(f"section 1 appended to {a.doc}")
        return 0
    if a.check:
        ok, msg = check(a.doc, a.thin, a.repo)
        print(("OK: " if ok else "MISMATCH: ") + msg)
        return 0 if ok else 1
    sys.stdout.write(build_section(a.thin, a.repo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
