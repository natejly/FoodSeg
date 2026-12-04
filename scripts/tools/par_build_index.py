#!/usr/bin/env python3
"""Build docs/INDEX.md, the study index of the FoodSeg thesis repository (standard library only).

    python3 scripts/tools/par_build_index.py                  write docs/INDEX.md
    python3 scripts/tools/par_build_index.py --check          validate studies.json and the audit files, write nothing
    python3 scripts/tools/par_build_index.py --evidence ID..  show where each headline number stands in the study's documents ("all": every study)
    options: --date YYYY-MM-DD (header date, default today), --out PATH (default docs/INDEX.md)

Inputs
  results/par_claims/studies.json   the curated study list (edited by hand): a JSON list, one record per study
      id (lower case, [a-z][a-z0-9_]*), title, group, docs (repo-relative paths; a directory stands for its files),
      status, adopted_in_frozen1, scope, headline (at most 40 words), stale_header (true / false),
      last_change (YYYY-MM-DD), numbers_checked_in_doc ("yes": every number of the headline was found and read in the
      document; "none": the headline has no number; "no": not checked yet), and for a side branch also "branch"
      (git branch) and optionally "worktree" (directory under .claude/worktrees, default: the branch name); its docs
      are then looked up in that worktree.
  results/par_claims/<id>.json      one claim audit per study, written by the audit agents; this script only reads them:
      {"study", "docs", "status", "one_line", "claims": [{"id", "verdict", ...}]}
      verdicts: HOLDS, HOLDS_PLATES_DIFFER, OVERSTATED, WRONG, WITHDRAWN, SUPERSEDED, UNTRACEABLE.
      When the file exists, the "What it found" cell is its one_line and the Audit cell its verdict counts.

--check exits 1 on any ERROR: a missing field, a value outside its vocabulary, a document path that does not exist, a
headline over 40 words, a headline number (two digits or a decimal) that is in none of the study's documents, an audit
file whose study id is not in studies.json, an unreadable audit file or a verdict outside the list. WARN lines (an audit
whose status or documents differ from the list, a docs/*.md file no study lists) do not change the exit code.

The sealed run's documents are never opened by the number check (NO_OPEN).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAIMS = ROOT / "results" / "par_claims"
STUDIES = CLAIMS / "studies.json"
DEFAULT_OUT = ROOT / "docs" / "INDEX.md"

GROUPS = [
    "sealed run and frozen configuration",
    "capture, geometry, volume",
    "segmentation, naming, calories",
    "sensors, simulation, data, real scans",
    "side branches",
    "older and reference",
]
STATUSES = ["final", "interim", "superseded", "withdrawn", "null result", "closed"]
ADOPTED = ["yes", "part", "no"]
SCOPES = ["plates only", "plate stratum of a mixed document", "mixed"]
NUMBERS_CHECKED = ["yes", "no", "none"]
VERDICTS = [  # (verdict in the audit files, label in the Audit cell)
    ("HOLDS", "hold"),
    ("HOLDS_PLATES_DIFFER", "hold (plates differ)"),
    ("OVERSTATED", "overstated"),
    ("WRONG", "wrong"),
    ("WITHDRAWN", "withdrawn"),
    ("SUPERSEDED", "superseded"),
    ("UNTRACEABLE", "untraceable"),
]
REQUIRED = ["id", "title", "group", "docs", "status", "adopted_in_frozen1", "scope", "headline", "stale_header",
            "last_change", "numbers_checked_in_doc"]
MAX_WORDS = 40
# Sealed run in progress: the number check never reads these (the header and appendix A were read by hand).
NO_OPEN = {"docs/CONFIRM_PREREG.md"}

# A number as written in a headline: not inside an identifier (T2, P8a, FROZEN-1, MoGe-2), sign and % not part of it.
NUM = re.compile(r"(?<![\w.])(?<![A-Za-z]-)\d+(?:\.\d+)?(?!\w)")


# ----------------------------------------------------------------------------------------------------------------------
# numbers
# ----------------------------------------------------------------------------------------------------------------------
def norm_text(text: str) -> str:
    """Unicode minus / en dash to '-', thousands separators removed ('1,209' -> '1209')."""
    text = text.replace("\u2212", "-").replace("\u2013", "-")
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)


def checkable_numbers(headline: str) -> list[str]:
    """The numbers of a headline worth looking up: a decimal point or at least two digits (single digits are counts and
    names such as 'SAM 3' and cannot be told apart by a text search). Order of first appearance, no duplicates."""
    out: list[str] = []
    for m in NUM.finditer(norm_text(headline)):
        t = m.group(0)
        if ("." in t or len(t) >= 2) and t not in out:
            out.append(t)
    return out


def has_number(text: str, tok: str) -> bool:
    """tok as a whole number in text: '13.3' is not in '113.3', '13.30', '13.31' or '0.13.3'; the sign is ignored."""
    return re.search(r"(?<![\d.])" + re.escape(tok) + r"(?!\d|\.\d)", text) is not None


# ----------------------------------------------------------------------------------------------------------------------
# paths
# ----------------------------------------------------------------------------------------------------------------------
def worktree_dir(name: str) -> Path | None:
    """Directory of a sibling worktree: next to this checkout when it is itself one (.../.claude/worktrees/<this>),
    else under <this checkout>/.claude/worktrees (the main checkout)."""
    bases = ([ROOT.parent] if ROOT.parent.name == "worktrees" else []) + [ROOT / ".claude" / "worktrees"]
    for base in bases:
        if (base / name).is_dir():
            return base / name
    return None


def doc_file(study: dict, doc: str) -> Path | None:
    """Absolute path of one document of a study (None: the side-branch worktree was not found)."""
    if study.get("branch"):
        wt = worktree_dir(str(study.get("worktree") or study["branch"]))
        return None if wt is None else wt / doc
    return ROOT / doc


def doc_lines(study: dict) -> list[tuple[str, int, str]]:
    """(document label, line number, normalised text) of every readable document of the study (NO_OPEN excluded)."""
    out = []
    for d in study.get("docs", []):
        if d in NO_OPEN:
            continue
        p = doc_file(study, d)
        if p is None or not p.exists():
            continue
        files = sorted(p.rglob("*.md"))[:60] if p.is_dir() else [p]
        for f in files:
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            label = f.name if len(files) == 1 else str(f.relative_to(p))
            out += [(label, i, norm_text(t)) for i, t in enumerate(text.split("\n"), 1)]
    return out


def readable_docs(study: dict) -> bool:
    return any(d not in NO_OPEN for d in study.get("docs", []))


# ----------------------------------------------------------------------------------------------------------------------
# loading
# ----------------------------------------------------------------------------------------------------------------------
def load_studies() -> tuple[list[dict], list[str]]:
    try:
        data = json.loads(STUDIES.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [], [f"ERROR {STUDIES.relative_to(ROOT)}: {e}"]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        return [], [f"ERROR {STUDIES.relative_to(ROOT)}: must be a JSON list of records"]
    return data, []


def load_audits() -> dict[str, dict]:
    """id (file stem) -> {"data": audit dict} or {"error": text} for every results/par_claims/*.json but studies.json."""
    out: dict[str, dict] = {}
    for f in sorted(CLAIMS.glob("*.json")):
        if f.name == STUDIES.name:
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
                raise ValueError('need an object with a "claims" list')
            out[f.stem] = {"data": data}
        except (OSError, ValueError) as e:
            out[f.stem] = {"error": str(e)}
    return out


def verdict_counts(audit: dict) -> collections.Counter:
    return collections.Counter(c.get("verdict") if isinstance(c, dict) else None for c in audit["claims"])


def audit_summary(audit: dict) -> str:
    counts = verdict_counts(audit)
    n = len(audit["claims"])
    parts = [f"{counts[v]} {label}" for v, label in VERDICTS if counts.get(v)]
    other = n - sum(counts.get(v, 0) for v, _ in VERDICTS)
    if other:
        parts.append(f"{other} other")
    return f"{n} claim{'' if n == 1 else 's'}" + (": " + ", ".join(parts) if parts else "")


# ----------------------------------------------------------------------------------------------------------------------
# validation
# ----------------------------------------------------------------------------------------------------------------------
def structure_problems(r: dict) -> list[str]:
    """Problems that make a record unusable for the table (missing field, value outside its vocabulary)."""
    p = [f"missing field {k!r}" for k in REQUIRED if k not in r]
    if p:
        return p
    for key, allowed in (("group", GROUPS), ("status", STATUSES), ("adopted_in_frozen1", ADOPTED), ("scope", SCOPES),
                         ("numbers_checked_in_doc", NUMBERS_CHECKED)):
        if r[key] not in allowed:
            p.append(f"{key} {r[key]!r} not in {allowed}")
    if not (isinstance(r["id"], str) and re.fullmatch(r"[a-z][a-z0-9_]*", r["id"])):
        p.append(f"id {r['id']!r} must match [a-z][a-z0-9_]*")
    if not (isinstance(r["docs"], list) and r["docs"] and all(isinstance(d, str) for d in r["docs"])):
        p.append("docs must be a non-empty list of paths")
    if not isinstance(r["stale_header"], bool):
        p.append("stale_header must be true or false")
    try:
        datetime.date.fromisoformat(str(r["last_change"]))
    except ValueError:
        p.append(f"last_change {r['last_change']!r} is not YYYY-MM-DD")
    for k in ("title", "headline"):
        if not (isinstance(r[k], str) and r[k].strip()):
            p.append(f"{k} must be a non-empty string")
        elif "|" in r[k] or "\n" in r[k]:
            p.append(f"{k} must not contain '|' or a line break (it goes into a table cell)")
    if r["group"] == "side branches" and not r.get("branch"):
        p.append("a side-branch record needs \"branch\"")
    return p


def check(studies: list[dict], audits: dict[str, dict]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []
    seen: set[str] = set()
    covered: list[str] = []
    for i, r in enumerate(studies):
        sid = r.get("id", f"#{i}")
        bad = structure_problems(r)
        errors += [f"ERROR {sid}: {m}" for m in bad]
        if bad:
            continue
        if sid in seen:
            errors.append(f"ERROR {sid}: duplicate id")
        seen.add(sid)
        words = len(r["headline"].split())
        if words > MAX_WORDS:
            errors.append(f"ERROR {sid}: headline has {words} words (limit {MAX_WORDS})")
        if "](" in r["headline"]:
            errors.append(f"ERROR {sid}: headline contains '](' (would render as a link)")
        for d in r["docs"]:
            covered.append(d.rstrip("/"))
            if os.path.isabs(d) or ".." in Path(d).parts:
                errors.append(f"ERROR {sid}: document path {d!r} must be repo-relative")
                continue
            if r.get("branch"):
                if worktree_dir(str(r.get("worktree") or r["branch"])) is None:
                    errors.append(f"ERROR {sid}: worktree {r.get('worktree') or r['branch']!r} not found next to or under {ROOT}")
                    continue
            p = doc_file(r, d)
            if p is None or not p.exists():
                errors.append(f"ERROR {sid}: document {d} not found ({p})")
        nums = checkable_numbers(r["headline"])
        flag = r["numbers_checked_in_doc"]
        if flag == "none" and nums:
            errors.append(f"ERROR {sid}: numbers_checked_in_doc is 'none' but the headline has {nums}")
        if flag == "yes" and not nums:
            errors.append(f"ERROR {sid}: numbers_checked_in_doc is 'yes' but the headline has no checkable number (use 'none')")
        if flag == "yes" and nums and readable_docs(r):
            lines = doc_lines(r)
            missing = [t for t in nums if not any(has_number(t_, t) for _, _, t_ in lines)]
            if missing:
                errors.append(f"ERROR {sid}: headline numbers not found in {r['docs']}: {missing}")
    # audits
    ids = {r.get("id") for r in studies}
    by_id = {r.get("id"): r for r in studies if isinstance(r, dict)}
    for aid, a in audits.items():
        if aid not in ids:
            errors.append(f"ERROR results/par_claims/{aid}.json: study id {aid!r} is not in studies.json")
        if "error" in a:
            errors.append(f"ERROR results/par_claims/{aid}.json: unreadable ({a['error']})")
            continue
        d = a["data"]
        bad = [c.get("verdict") if isinstance(c, dict) else c for c in d["claims"]
               if not (isinstance(c, dict) and c.get("verdict") in {v for v, _ in VERDICTS})]
        if bad:
            errors.append(f"ERROR results/par_claims/{aid}.json: {len(bad)} claim(s) with a verdict outside the list: {sorted(set(map(str, bad)))}")
        if not (isinstance(d.get("one_line"), str) and d["one_line"].strip()):
            warns.append(f"WARN results/par_claims/{aid}.json: no one_line (the index keeps the studies.json headline)")
        if d.get("study") != aid:
            warns.append(f"WARN results/par_claims/{aid}.json: \"study\" is {d.get('study')!r}, the file name says {aid!r}")
        s = by_id.get(aid)
        if s:
            if d.get("status") and d["status"] != s.get("status"):
                warns.append(f"WARN {aid}: audit status {d['status']!r} differs from studies.json {s.get('status')!r}"
                             + ("" if d["status"] in STATUSES else " (and is not in the status list)"))
            # an audit may annotate a path ("docs/X.md (longer version on branch Y)"): compare the path part only
            if isinstance(d.get("docs"), list) and {Path(str(x).split(" ")[0]).as_posix() for x in d["docs"]} != set(s.get("docs", [])):
                warns.append(f"WARN {aid}: audit docs {d['docs']} differ from studies.json {s.get('docs')}")
    # coverage
    for rel in sorted(uncovered_docs(covered)):
        warns.append(f"WARN {rel}: not listed by any study")
    return errors, warns


def uncovered_docs(covered: list[str]) -> list[str]:
    """docs/*.md files (INDEX.md excepted) that no study lists, directly or through a directory."""
    out = []
    for f in sorted((ROOT / "docs").glob("*.md")):
        rel = f.relative_to(ROOT).as_posix()
        if rel == "docs/INDEX.md":
            continue
        if not any(rel == c or rel.startswith(c + "/") for c in covered):
            out.append(rel)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# evidence
# ----------------------------------------------------------------------------------------------------------------------
def snippet(text: str, toks: list[str], width: int = 250) -> str:
    text = text.strip()
    if len(text) <= width:
        return text
    m = re.search(r"(?<![\d.])" + re.escape(toks[0]), text)
    start = max(0, (m.start() if m else 0) - 90)
    return ("..." if start else "") + text[start:start + width] + ("..." if start + width < len(text) else "")


def evidence(r: dict) -> list[str]:
    """For each sentence of the headline, the document lines that carry its numbers (greedy cover, best line first)."""
    out = [f"== {r['id']}  docs: {', '.join(r['docs'])}  numbers_checked_in_doc: {r['numbers_checked_in_doc']}"]
    if not readable_docs(r):
        return out + ["   (sealed document, never opened by this tool)"]
    lines = doc_lines(r)
    for sent in re.split(r"(?<=[.;])\s+(?=[A-Z(])", r["headline"]):
        toks = checkable_numbers(sent)
        if not toks:
            continue
        out.append(f" - {sent}")
        where = {t: {i for i, (_, _, x) in enumerate(lines) if has_number(x, t)} for t in toks}
        open_ = [t for t in toks if where[t]]
        for t in toks:
            if not where[t]:
                out.append(f"     MISSING {t}")
        while open_:
            best = max({i for t in open_ for i in where[t]}, key=lambda i: (sum(i in where[t] for t in open_), -i))
            hit = [t for t in open_ if best in where[t]]
            label, no, text = lines[best]
            out.append(f"     {hit} {label}:{no}: {snippet(text, hit)}")
            open_ = [t for t in open_ if t not in hit]
    return out


# ----------------------------------------------------------------------------------------------------------------------
# rendering
# ----------------------------------------------------------------------------------------------------------------------
def cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def doc_links(r: dict, out_dir: Path) -> str:
    parts = []
    for d in r["docs"]:
        label = d[5:] if d.startswith("docs/") else d
        if r.get("branch"):
            parts.append(f"`{label}` (branch `{r['branch']}`)")
            continue
        p = ROOT / d
        href = os.path.relpath(p, out_dir).replace(os.sep, "/") + ("/" if p.is_dir() else "")
        parts.append(f"[{label}{'/' if p.is_dir() else ''}]({href})")
    return ", ".join(parts)


def render(studies: list[dict], audits: dict[str, dict], date: str, out: Path) -> str:
    rows = [r for r in studies if not structure_problems(r)]
    n_audit = sum(1 for r in rows if "data" in audits.get(r["id"], {}))
    n_claims = sum(len(audits[r["id"]]["data"]["claims"]) for r in rows if "data" in audits.get(r["id"], {}))
    L = [
        "# FoodSeg study index",
        "",
        "One line per study: what it found, its status, and whether its claims have been audited. "
        "Generated, do not edit by hand.",
        "",
        f"- Generated {date} by `scripts/tools/par_build_index.py` from `results/par_claims/studies.json` (the curated study list) "
        "and `results/par_claims/<study>.json` (one claim audit per study, written by the audit agents). "
        f"{len(rows)} studies, {n_audit} audited ({n_claims} claims).",
        "- Regenerate after an audit lands or the list changes: `python3 scripts/tools/par_build_index.py`, then "
        "`python3 scripts/tools/par_build_index.py --check` (list, document paths, headline numbers, orphan audit files).",
        "- Headline numbers are as stated in the document, found there again by `--check`; that shows the number is in the "
        "document, not that the claim is right. Only where the Audit column shows counts has a study been audited, and "
        "then the cell is the audit's own one-line summary. "
        + ", ".join(f"`{d}`" for d in sorted(NO_OPEN)) + " is never opened by the tool (sealed run in progress): "
        "its numbers were read by hand from its header and appendix A.",
        "- Scope rule: plates only (owner's rule since 2026-12-03; bowls are out of scope). `plates only` = the document restricts "
        "itself to plates; `plate stratum of a mixed document` = the headline quotes the plate numbers of a document that also "
        "covers bowls or other dishes, or pools them; `mixed` = plates and other dishes pooled or not split (also for documents "
        "without dish data).",
        "- In FROZEN-1: `yes` = the study's chosen setting is in the frozen configuration, or the document defines, audits or "
        "supplies the sealed run itself; `part` = one component of the study is in FROZEN-1 or in the sealed run's design (a "
        "sensitivity family, a sensor variant, a share of the sealed scenes), the rest is null, rejected or unused; `no` = nothing "
        "from it is.",
        "- Status: final, interim, superseded, withdrawn, null result, closed. `header stale` = the document still opens with a "
        "pre-result line (pre-registration, draft, in progress): read its results sections, not the header. A trailing "
        "`(audit: x)` is the audit file's own status word, shown where it differs from the list's.",
        "- Last change = date of the newest commit that changed the document(s) (side branches: on their branch); commits that "
        "only removed stray files are ignored, and a document not yet committed carries its own status date.",
        "",
    ]
    for g in GROUPS:
        grp = [r for r in rows if r["group"] == g]
        if not grp:
            continue
        L += [f"## {g[:1].upper() + g[1:]}", "",
              "| Study | Document(s) | What it found | Status | In FROZEN-1 | Scope | Audit | Last change |",
              "|---|---|---|---|---|---|---|---|"]
        for r in grp:
            a = audits.get(r["id"], {})
            found = r["headline"]
            status = r["status"] + (" (header stale)" if r["stale_header"] else "")
            audit = "not audited"
            if "data" in a:
                d = a["data"]
                if isinstance(d.get("one_line"), str) and d["one_line"].strip():
                    found = d["one_line"]
                if d.get("status") and d["status"] != r["status"]:
                    status += f" (audit: {d['status']})"
                href = os.path.relpath(CLAIMS / f"{r['id']}.json", out.parent).replace(os.sep, "/")
                audit = f"{audit_summary(d)} ([file]({href}))"
            elif "error" in a:
                audit = "audit file unreadable (run --check)"
            elif r["numbers_checked_in_doc"] == "no":
                found += " (numbers not checked yet)"
            L.append("| " + " | ".join(cell(x) for x in (
                f"**{r['title']}** (`{r['id']}`)", doc_links(r, out.parent), found, status, r["adopted_in_frozen1"],
                r["scope"], audit, r["last_change"])) + " |")
        L.append("")
    unlisted = uncovered_docs([d.rstrip("/") for r in rows for d in r["docs"]])
    if unlisted:
        L += ["## Not in the index", "", "Documents in `docs/` that no study lists: " + ", ".join(f"`{u}`" for u in unlisted), ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="validate studies.json and the audit files; write nothing")
    ap.add_argument("--evidence", nargs="+", metavar="ID", help="show the document lines behind each headline number (ID or all)")
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="date in the header (default today)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)

    studies, errs = load_studies()
    if errs:
        print("\n".join(errs))
        return 2
    audits = load_audits()

    if args.evidence:
        want = None if args.evidence == ["all"] else set(args.evidence)
        for r in studies:
            if (want is None or r.get("id") in want) and not structure_problems(r):
                print("\n".join(evidence(r)))
        return 0

    errors, warns = check(studies, audits)
    if args.check:
        if errors or warns:
            print("\n".join(errors + warns))
        orphans = [a for a in audits if a not in {r.get("id") for r in studies}]
        print(f"{len(studies)} studies in studies.json, {len(audits)} audit file(s), {len(orphans)} not in studies.json: "
              f"{len(errors)} error(s), {len(warns)} warning(s)")
        return 1 if errors else 0

    try:
        date = datetime.date.fromisoformat(args.date).isoformat()
    except ValueError:
        print(f"--date {args.date!r} is not YYYY-MM-DD")
        return 2
    out = args.out if args.out.is_absolute() else Path.cwd() / args.out
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(render(studies, audits, date, out) + "\n", encoding="utf-8")
    tmp.replace(out)  # atomic: a reader never sees a half-written index
    shown = [r for r in studies if not structure_problems(r)]
    print(f"wrote {out} ({len(shown)} studies, {sum(1 for r in shown if 'data' in audits.get(r['id'], {}))} audited)")
    if len(shown) < len(studies):
        print(f"{len(studies) - len(shown)} record(s) with missing fields or values outside their vocabulary were left out")
    if errors:
        print(f"{len(errors)} problem(s) in the inputs, run with --check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
