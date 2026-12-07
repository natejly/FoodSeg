"""writeup_numcheck: every number of the prose of a writeup-kit document must be found in a file that the document names.

    python -m tools.writeup_numcheck --doc docs/writeup/METHODS.md [--json out.json] [--allow 0.5 12 ...] [--min-int-digits 2]
                                     [--skip-code]

Run from `pipeline/` (`export PYTHONPATH=pipeline:.` from the repository root works as well); the repository root is found with
`git rev-parse --show-toplevel`.  Exit status 1 when a number is found in no named file or a block with numbers names no file.

The convention (`docs/writeup/` kit, specification section 3: "every number of the prose outside generated blocks is found in a
named source file at the printed precision"):

* The sources of a block of text (a paragraph, one table row, one list item, a heading) are the files named in backticks IN THAT BLOCK
  plus every file named in a `Sources:` line (a line that starts with `Sources:` or `**Sources`) of the enclosing sections, and of the
  document before its first heading.  A file is named by a path from the repository root (`docs/VOL_DIAL.md`,
  `pipeline/foodscan/volume.py`), by a unique file name (`volume.py`; an ambiguous or untracked name in a `Sources:` line is an error, in the prose it
  is only a mention and gives no source: write the path), by a module
  path (`eval.frozen_score`, `foodscan.volume`) or by a directory (all text files below it).  Only tracked files count (`git ls-files`).
* A number is a decimal (`0.75`, `.75`), an integer with at least `--min-int-digits` digits (default 2; digit groups written `10 000`
  or `1,209` are one number), or an ISO date (`2026-12-04`, which must appear as a date).  Numbers glued to letters (`R0`, `C1`, `s996000`,
  `3D`, `20mL`) are identifiers and skipped; file names and paths in backticks are removed before the numbers are read.
* A number is found when the same token occurs in a named file ("as written"); when a named file holds a number that rounds to it at the
  printed precision ("by rounding"; `12.7` against `12.734`); or when it equals a named number times 1000, 100, 0.01 or 0.001 ("by unit scale";
  `12` mm against `0.012` m, `0.75` against `75`).  The report lists the last two groups so that a reader can look at them.
* **Anchoring** (default; `--no-anchor` switches it off).  A number found as written in a named file must also be *anchored*: some line of a
  named file holds the number together with an identifier of the same sentence (table row, list item or code line: a word inside backticks, or with
  an underscore or an inner capital), or with two other numbers of the sentence, or with one other number and one distinctive word (six letters or
  more; one other number is enough when the sentence has only two numbers), or with two distinctive words.  A number that is found but nowhere anchored is listed as
  `unanchored`: it is either a transcription error that happens to match some other number of the file, or a sentence that does not say what
  its source says.  Without anchoring a wrong number is found by chance in a large file most of the time (measured on the methods document: 11 of 60
  deliberate one-number mutations were caught by the plain check).  Numbers found only by rounding or unit scale are not anchored; they are listed.
* A fenced code block is ONE block and is checked against the files named in the block just above it (the paragraph that introduces it)
  and nothing else: name the file in that paragraph.
* Skipped: numbers that follow the words section, step, item, row, part, table, amendment, stage (cross-references); generated blocks (`<!-- block: NAME -->` ... `<!-- end: NAME -->`, checked by their generator and its test), a fenced code
  block when `--skip-code` is given, the numbering of headings, the `Sources:` lines themselves.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

TEXT_SUFFIXES = {".py", ".md", ".json", ".csv", ".tsv", ".txt", ".tex", ".sh", ".sbatch", ".yaml", ".yml", ".bib", ".jsonl", ".toml", ".cfg"}
MAX_FILE_BYTES = 40_000_000

_DATE = r"\d{4}-\d{2}-\d{2}"
_GROUP = r"\d{1,3}(?:(?:,\d{3})+|(?: \d{3})+)(?:\.\d+)?"
_DEC = r"\d*\.\d+"
_INT = r"\d+"
NUM_RE = re.compile(rf"(?<![\w.])(?:(?P<date>{_DATE})|(?P<group>{_GROUP})|(?P<dec>{_DEC})|(?P<int>{_INT}))(?![\w]|\.\d)")
NUM_PLAIN = re.compile(rf"(?<![\w.])(?:(?P<date>{_DATE})|(?P<dec>{_DEC})|(?P<int>{_INT}))(?![\w]|\.\d)")      # sources: 240,126 is two numbers as well as 240126
SRC_LINE = re.compile(r"^\s*(?:\*\*)?Sources?\b[^:\n]*:", re.I)
TICKS = re.compile(r"`([^`\n]+)`")
BLOCK_START = re.compile(r"^<!--\s*block:\s*([\w.\-]+)\s*-->")
BLOCK_END = re.compile(r"^<!--\s*end:\s*([\w.\-]+)\s*-->")


def repo_root(start: Path | None = None) -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, cwd=start or Path.cwd(), check=True)
    return Path(out.stdout.strip())


class FileIndex:
    """Tracked files of the repository, resolved by path, unique file name or module path."""

    def __init__(self, root: Path):
        self.root = root
        out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, cwd=root, check=True).stdout.decode()
        self.files = [f for f in out.split("\0") if f]
        self.set = set(self.files)
        self.by_name: dict[str, list[str]] = {}
        for f in self.files:
            self.by_name.setdefault(f.rsplit("/", 1)[-1], []).append(f)

    def resolve(self, span: str) -> tuple[list[str], str | None]:
        """(files, problem) of one backtick span; ([], None) when the span is not a file reference at all."""
        s = span.strip().strip(",;.")
        s = re.sub(r"^\.?/", "", s)
        s = re.sub(r"::?\d+(-\d+)?$", "", s)            # path:123 or path::name is still the path
        if not s or " " in s or "=" in s or "(" in s:
            return [], None
        if s in self.set:
            return [s], None
        dirp = s.rstrip("/") + "/"
        below = [f for f in self.files if f.startswith(dirp)]
        if s.endswith("/") and below:
            return below, None
        if "/" in s:
            if below:
                return below, None
            return [], f"path not tracked: {s}" if re.search(r"\.[A-Za-z]\w{0,5}$", s) else None
        if re.search(r"\.[A-Za-z]\w{0,5}$", s) and s.rsplit(".", 1)[-1].lower() in {x[1:] for x in TEXT_SUFFIXES}:
            hits = self.by_name.get(s, [])
            if len(hits) == 1:
                return hits, None
            if len(hits) > 1:
                return [], f"ambiguous file name {s}: write the path ({', '.join(hits[:3])}{' ...' if len(hits) > 3 else ''})"
            return [], f"file not tracked: {s}"
        if re.fullmatch(r"[a-z_][a-z0-9_]*(\.[a-z_][a-z0-9_]*)+", s):      # module path, eval.frozen_score
            for pre in ("pipeline/", ""):
                cand = pre + s.replace(".", "/") + ".py"
                if cand in self.set:
                    return [cand], None
        return [], None


def norm_token(t: str) -> str:
    t = t.replace(",", "").replace(" ", "")
    if t.startswith("."):
        t = "0" + t
    return t


@lru_cache(maxsize=None)
def _file_tokens(path: str, root: str) -> tuple[frozenset, "np.ndarray"]:
    """(set of number tokens as written, sorted array of their distinct values) of one tracked text file."""
    p = Path(root) / path
    if p.suffix not in TEXT_SUFFIXES or not p.is_file() or p.stat().st_size > MAX_FILE_BYTES:
        return frozenset(), np.zeros(0)
    text = p.read_text(errors="ignore")
    toks = set()
    for rx in (NUM_RE, NUM_PLAIN):
        for m in rx.finditer(text):
            toks.add(norm_token(m.group(0)))
    vals = set()
    for t in toks:
        if "-" in t:
            continue
        try:
            vals.add(float(t))
        except ValueError:
            pass
    return frozenset(toks), np.array(sorted(vals))


def numbers_of(text: str, min_int_digits: int = 2):
    """[(token, kind)] of the checkable numbers of a piece of text."""
    out = []
    for m in NUM_RE.finditer(text):
        kind = m.lastgroup
        t = norm_token(m.group(0))
        if kind == "int" and len(t) < min_int_digits:
            continue
        if kind != "date" and XREF.search(text[max(0, m.start() - 60):m.start()]):
            continue                                  # "section 4.1", "items 3 to 5", "step 2": a reference, not a datum
        out.append((t, kind))
    return out


STOP = frozenset("""about above after again against also because been before being below between both could does done each either every from have having
into just like many more most much must only other over same should since some such than that their them then there these they this those through under
until upon very were what when where which while with within without would your first second third later earlier""".split())
MAX_LINE_FILE_BYTES = 12_000_000


def words_of(text: str) -> frozenset:
    """Plain distinctive words (six letters or more, no stop word) of a sentence."""
    return frozenset(w.lower() for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{5,}", text)) - STOP


SHORT_STOP = frozenset("the and for not are was has had but can may one two all any its our out per via nor yet who how why".split())


def ident_words_of(text: str) -> frozenset:
    """Identifier-like words of a sentence: the words inside backticks (a span that is a path or a file name is a reference, not content, and gives
    none), and any word with an underscore, a digit or an inner capital."""
    out = set()
    for span in TICKS.findall(text):
        sp = span.strip()
        if (" " not in sp and "/" in sp) or re.fullmatch(r"[\w./-]*\.[A-Za-z]\w{0,5}", sp):
            continue
        out.update(w.lower() for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", span))
    out.update(w.lower() for w in re.findall(r"\b[A-Za-z]+(?:_[A-Za-z0-9]+)+\b|\b[a-z]+[A-Z][A-Za-z]*\b", text))
    return frozenset(out) - STOP - SHORT_STOP


XREF = re.compile(r"(?:section|sections|step|steps|item|items|row|rows|part|parts|figure|table|appendix|amendment|amendments|stage|stages|rung|question|questions)\s+(?:[A-Za-z]?\d[\d.]*(?:\s*(?:,|and|to|or)\s*)?)*$", re.I)

@lru_cache(maxsize=None)
def _file_lines(path: str, root: str):
    """(inverted index number token -> line numbers, per line frozenset of numeric values rounded to 9 digits, per line word set) of one file;
    None when the file is not text or too large (such a file can only support a weak match)."""
    p = Path(root) / path
    if p.suffix not in TEXT_SUFFIXES or not p.is_file() or p.stat().st_size > MAX_LINE_FILE_BYTES:
        return None
    inv: dict[str, list[int]] = {}
    vals, words = [], []
    for i, ln in enumerate(p.read_text(errors="ignore").splitlines()):
        vs = set()
        for m in [*NUM_RE.finditer(ln), *NUM_PLAIN.finditer(ln)]:
            t = norm_token(m.group(0))
            if i in inv.get(t, ()):
                continue
            inv.setdefault(t, []).append(i)
            if "-" not in t:
                try:
                    v = float(t)
                    vs.add(round(v, 9))
                    if "." in t and v == int(v):
                        inv.setdefault(str(int(v)), []).append(i)      # 210.0 in the source is also the integer 210
                except ValueError:
                    pass
        vals.append(frozenset(vs))
        words.append(frozenset(w.lower() for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", ln)))
    return inv, vals, words


def claim_units(text: str, in_code: bool) -> list[str]:
    """Sentences / rows / code lines of a block: the unit in which a number and its context must stand together."""
    if in_code:
        return [ln for ln in text.splitlines() if ln.strip()]
    if text.lstrip().startswith("|"):
        return [text]
    parts = re.split(r"(?<=[a-z0-9)\]*`%])\.\s+(?=[A-Z(\[`*])", text)
    return [x for x in parts if x.strip()]


def is_anchored(token: str, ctx_nums: list[str], ctx_words: frozenset, ctx_idents: frozenset, files: list[str], root: str) -> bool | None:
    """True: some line of a named file holds the token together with a context number or two context words.  False: the token is written in
    some named file but never in such a line.  None: no named file can be searched by line (large or non-text), the plain match decides."""
    searched = False
    ctx_vals = []
    for c in ctx_nums:
        try:
            ctx_vals.append(round(float(c), 9))
        except ValueError:
            pass
    for f in files:
        fl = _file_lines(f, root)
        if fl is None:
            continue
        searched = True
        inv, vals, words = fl
        for i in inv.get(token, ()):
            n_ctx = sum(1 for v in ctx_vals if v in vals[i])
            n_word = len(ctx_words & words[i])
            if (ctx_idents & words[i]) or n_ctx >= 2 or (n_ctx >= 1 and (n_word >= 1 or len(ctx_vals) == 1)) or n_word >= 2:
                return True
    return False if searched else None


def _has(vals: "np.ndarray", lo: float, hi: float) -> bool:
    """True when the sorted array holds a value in [lo, hi]."""
    i = int(np.searchsorted(vals, lo - 1e-12, side="left"))
    return i < len(vals) and vals[i] <= hi + 1e-12


def match(token: str, kind: str, srcs: list[tuple[frozenset, "np.ndarray"]]) -> str | None:
    """'written' | 'rounding' | 'unit' | None.  `rounding`: a source number that rounds to the printed one at the printed precision;
    `unit`: the same after a factor of 1000, 100, 0.01 or 0.001 (mm against m, a fraction against a percentage)."""
    if any(token in toks for toks, _ in srcs):
        return "written"
    if kind == "date":
        return None
    try:
        v = float(token)
    except ValueError:
        return None
    d = len(token.split(".")[1]) if "." in token else 0
    if d == 0 and any(_has(vals, v - 1e-9, v + 1e-9) for _, vals in srcs):
        return "written"                          # an integer against the same value written 210.0 or 2.1e2
    half = 0.5 * 10 ** -d
    if d > 0 and any(_has(vals, v - half, v + half) for _, vals in srcs):
        return "rounding"
    for fac in (1000.0, 100.0, 0.01, 0.001):
        w, tol = v * fac, half * fac
        if any(_has(vals, w - tol, w + tol) for _, vals in srcs):
            return "unit"
    return None


def split_blocks(lines: list[str]):
    """Blocks of the document: (line_no, text, section_index, in_code, is_heading, is_sources_line).  A fenced code block is ONE block."""
    sec = -1
    in_code = False
    in_gen = None
    buf: list[str] = []
    code: list[str] = []
    start = code_start = 0
    out = []

    def flush(i):
        nonlocal buf
        if buf:
            out.append((start + 1, "\n".join(buf), sec, False, False, False))
        buf = []

    for i, ln in enumerate(lines):
        if in_gen:
            if BLOCK_END.match(ln.strip()):
                in_gen = None
            continue
        if not in_code and BLOCK_START.match(ln.strip()):
            flush(i)
            in_gen = BLOCK_START.match(ln.strip()).group(1)
            continue
        if ln.strip().startswith("```"):
            if not in_code:
                flush(i)
                in_code, code, code_start = True, [], i
            else:
                out.append((code_start + 1, "\n".join(code), sec, True, False, False))
                in_code = False
            continue
        if in_code:
            code.append(ln)
            continue
        if re.match(r"^#{1,6}\s", ln):
            flush(i)
            sec += 1
            out.append((i + 1, ln, sec, False, True, False))
            continue
        if SRC_LINE.match(ln):
            flush(i)
            out.append((i + 1, ln, sec, False, False, True))
            continue
        if not ln.strip():
            flush(i)
            continue
        is_row = ln.lstrip().startswith("|")
        is_item = bool(re.match(r"^\s*(?:[*\-+]|\d+[.)])\s", ln)) and not ln.startswith("    ")
        if is_row or is_item:
            flush(i)
            out.append((i + 1, ln, sec, False, False, False))
            continue
        if not buf:
            start = i
        buf.append(ln)
    flush(len(lines))
    return out


def heading_levels(lines: list[str]) -> list[int]:
    """Heading level of each section index (document start is section -1)."""
    lv, in_code, in_gen = [], False, False
    for ln in lines:
        s = ln.strip()
        if in_gen:
            in_gen = not BLOCK_END.match(s)
            continue
        if BLOCK_START.match(s):
            in_gen = True
            continue
        if s.startswith("```"):
            in_code = not in_code
        if not in_code:
            m = re.match(r"^(#{1,6})\s", ln)
            if m:
                lv.append(len(m.group(1)))
    return lv


def check(doc: Path, root: Path | None = None, allow=(), min_int_digits: int = 2, skip_code: bool = False, anchor: bool = True, extra_sources=()) -> dict:
    root = root or repo_root(doc.parent if doc.is_absolute() else None)
    idx = FileIndex(root)
    text = doc.read_text()
    lines = text.splitlines()
    blocks = split_blocks(lines)
    levels = heading_levels(lines)
    problems: list[dict] = []

    # sources of each section: own Sources lines; effective = own + ancestors' + document-level
    own: dict[int, set[str]] = {-1: set()}
    for i in range(len(levels)):
        own[i] = set()
    for ln_no, t, sec, in_code, is_h, is_src in blocks:
        if is_src:
            for span in TICKS.findall(t):
                files, prob = idx.resolve(span)
                own.setdefault(sec, set()).update(files)
                if prob:
                    problems.append({"line": ln_no, "kind": "source", "detail": prob})

    own[-1] |= {str(x) for x in extra_sources}      # files named on the command line (--extra-source): document-level sources, for a quoted text whose source file is not tracked; the document is not edited

    def effective(sec: int) -> set[str]:
        out = set(own.get(-1, set()))
        if sec < 0:
            return out
        out |= own.get(sec, set())
        lvl = levels[sec]
        j = sec - 1
        while j >= 0:
            if levels[j] < lvl:
                out |= own.get(j, set())
                lvl = levels[j]
            j -= 1
        return out

    counts = {"checked": 0, "written": 0, "rounding": 0, "unit": 0, "anchored": 0}
    soft: list[dict] = []
    missing: list[dict] = []
    nosrc: list[dict] = []
    unanch: list[dict] = []
    prev_files: set[str] = set()          # files named in the block above (a fenced block is checked against these only)
    for ln_no, t, sec, in_code, is_h, is_src in blocks:
        if is_src:
            continue
        if in_code:
            if skip_code:
                continue
            files = set(prev_files)
            body = t
        else:
            body = t
            if is_h:
                body = re.sub(r"^#{1,6}\s+(?:\d+(?:\.\d+)*\.?\s+)?", "", body)
            named: set[str] = set()
            for span in TICKS.findall(body):
                fl, _ = idx.resolve(span)             # a span that names no unique tracked file is a mention, not a source (only `Sources:` lines are strict)
                named.update(fl)
            files = set(effective(sec)) | named
            prev_files = set() if is_h else named

            def drop(m):
                fl, prob = idx.resolve(m.group(1))
                return " " if (fl or prob) else m.group(0)
            body = TICKS.sub(drop, body)
        nums = [(tok, kind) for tok, kind in numbers_of(body, min_int_digits) if tok not in set(map(str, allow))]
        if not nums:
            continue
        if not files:
            nosrc.append({"line": ln_no, "text": t[:120].replace("\n", " "), "numbers": [n for n, _ in nums][:8]})
            continue
        srcs = [_file_tokens(f, str(root)) for f in sorted(files)]
        units = [(u, numbers_of(u, min_int_digits)) for u in claim_units(body, in_code)]
        for unit, unums in units:
            for j, (tok, kind) in enumerate(unums):
                if tok in set(map(str, allow)):
                    continue
                counts["checked"] += 1
                how = match(tok, kind, srcs)
                if how is None:
                    missing.append({"line": ln_no, "number": tok, "text": unit[:140].replace("\n", " ")})
                    continue
                counts[how] += 1
                if how != "written":
                    soft.append({"line": ln_no, "number": tok, "how": how})
                elif anchor and kind != "date":
                    others = [n for k2, (n, kd) in enumerate(unums) if k2 != j and n != tok]
                    ok = is_anchored(tok, others, words_of(unit), ident_words_of(unit), sorted(files), str(root))
                    if ok is False:
                        unanch.append({"line": ln_no, "number": tok, "text": unit[:160].replace("\n", " ")})
                    elif ok is True:
                        counts["anchored"] += 1
    return {"doc": str(doc), "numbers_checked": counts["checked"], "found_as_written": counts["written"], "found_by_rounding": counts["rounding"],
            "found_by_unit_scale": counts["unit"], "anchored": counts["anchored"], "unanchored": unanch, "not_found": missing, "blocks_with_numbers_and_no_source": nosrc, "source_problems": problems,
            "soft_matches": soft}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, required=True)
    ap.add_argument("--json", type=Path, default=None, help="write the full report here")
    ap.add_argument("--allow", nargs="*", default=[], help="numbers that are never checked (written as in the document)")
    ap.add_argument("--min-int-digits", type=int, default=2)
    ap.add_argument("--skip-code", action="store_true")
    ap.add_argument("--no-anchor", action="store_true", help="plain check only: a number must be found in a named file, anywhere")
    ap.add_argument("--quiet", action="store_true", help="print only the counts")
    ap.add_argument("--extra-source", nargs="*", default=[], help="files (absolute paths) added to the document-level sources: the source of a quoted text that is not tracked")
    a = ap.parse_args(argv)
    r = check(a.doc.resolve(), None, a.allow, a.min_int_digits, a.skip_code, anchor=not a.no_anchor, extra_sources=a.extra_source)
    if a.json:
        a.json.write_text(json.dumps(r, indent=1))
    head = {k: r[k] for k in ("doc", "numbers_checked", "found_as_written", "found_by_rounding", "found_by_unit_scale", "anchored")}
    head["unanchored"] = len(r["unanchored"])
    head.update(not_found=len(r["not_found"]), blocks_without_source=len(r["blocks_with_numbers_and_no_source"]), source_problems=len(r["source_problems"]))
    print(head)
    if not a.quiet:
        for k in ("not_found", "unanchored", "blocks_with_numbers_and_no_source", "source_problems"):
            for x in r[k][:60]:
                print(f"  {k}: {x}")
        if r["soft_matches"]:
            print(f"  by rounding / unit scale ({len(r['soft_matches'])}): " + ", ".join(f"{x['number']}@{x['line']}:{x['how'][0]}" for x in r["soft_matches"][:80]))
    bad = r["not_found"] or r["unanchored"] or r["blocks_with_numbers_and_no_source"] or r["source_problems"]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
