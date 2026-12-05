"""voldial_r2a_numcheck: check docs/VOL_DIAL_R2A.md against the committed files it names (round 2a of track MAIN/voldial).

    python -m tools.voldial_r2a_numcheck --doc docs/VOL_DIAL_R2A.md --claims results/voldial/round2a/numcheck_claims.json --out results/voldial/round2a/numcheck_doc.json

What is checked (stricter than tools.voldial_r2b_numcheck, which only asked that a number appear in ANY source file):

1. Every decimal number of the document (a number glued to letters, as in the setting names `mk0.25_vf0`, and the numbers of section references such as "section 0.7" are not decimals of a result) must be a cell of a file NAMED in the same
   paragraph, list item or table caption (or on a `Sources:` line of its section), within rounding: the document number must equal the cell rounded to the same number of decimals. A signed number ("+4.0", "-0.4") must have that sign;
   an unsigned number matches the cell's magnitude.  Numbers inside a setting name of a cell (`stock|hs0.25_ss0`) count as cells, so a grid level can be quoted; a number found only in a named `.md` file is reported as declared, not as a result.
2. An interval "x [lo, hi]" must be the point estimate and the two interval columns of ONE row of a named file (the pairs of columns `score`, `score_lo`, `score_hi`; `loco_score`, `loco_lo`, `loco_hi`; `median_ip`, `lo_ip`, `hi_ip`; `d_gate`,
   `d_gate_lo`, `d_gate_hi` and so on), so that an in-sample number cannot carry a leave-one-category-out interval.
3. Every row of a markdown table must be found as ONE row of a named file: all its decimals in the same row.
4. Integer claims (counts) are checked from a claims file (`--claims`): each names a file and what to compute (rows, distinct values, a count with a condition, a json path), the value, and the text that must appear in the document.
5. Warnings, not failures: a unit with a score, median or error but no population (all 46 items / 37 items of 20 mL and above), capture or mask source in its text, caption or section heading; a sentence that says better / worse
   without an interval that excludes 0 in the same sentence and without a negation.

Prints the claims it could not find (exit 1) and writes the full result as JSON with --out.  `--loose DIR...` ignores the named files and uses every file under the directories as one pool (the weaker check, for old drafts).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from bisect import bisect_left
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

NUM_RE = re.compile(r"(?<![\w.])([+\-])?(\d+\.\d+(?:[eE][+\-]?\d+)?)(?![\w])")
FILE_RE = re.compile(r"[\w./*+\-]+\.(?:csv|json|md|txt|tsv)\b")
TRIPLE_RE = re.compile(r"([+\-]?\d+\.\d+(?:[eE][+\-]?\d+)?)\s*\[\s*([+\-]?\d+\.\d+)\s*,\s*([+\-]?\d+\.\d+)\s*\]")
SIGNED_TRIPLE_RE = re.compile(r"([+\-]\d+\.\d+)\s*\[\s*([+\-]\d+\.\d+)\s*,\s*([+\-]\d+\.\d+)\s*\]")
PAIR_RE = re.compile(r"\[\s*([+\-]?\d+\.\d+)\s*,\s*([+\-]?\d+\.\d+)\s*\]")
SECTION_REF = re.compile(r"(?i)\b(?:sections?|§)\s*\d+(?:\.\d+)?(?:\s*(?:,|and|to|/)\s*\d+(?:\.\d+)?)*")
HEADING_NUM = re.compile(r"^(#+\s+)\d+(?:\.\d+)*\.?\s")
COMPARE_WORDS = re.compile(r"(?i)\b(better|worse|beats?|improv\w+|outperform\w*|loses|wins|gains?)\b")
NEGATION = re.compile(r"(?i)\b(not|no|never|none|neither|nor|cannot|without|includes? 0|include 0|inside the noise|inside its interval|only inside|touches? 0|or worse|nor better)\b")
RESULT_WORDS = re.compile(r"(?i)\b(score|scores|scored|median|medians|loco|in-sample|ape|error|errors)\b")
POP_RE = re.compile(r"(?i)\b(all (?:46 )?items|46 items|37 items|items of 20 ml|20 ml and above|ge20|46 dev|46 scenes|four real cells|real cells?|scan [AB])\b")
CAP_RE = re.compile(r"\b(T0|T2|T6|two-scan|real cells?|four real cells|scan [AB]|each capture|every capture|all three captures|captures)\b")
MASK_RE = re.compile(r"(?i)(ground-truth|\bGT\b|\bSAM\b|chain's|real cells?|stored)")
DEFAULT_TOL = 1e-9


# ----------------------------------------------------------------------------------------------------------- numbers
@dataclass(frozen=True)
class Tok:
    text: str            # as written, with sign
    sign: str            # '+', '-' or ''
    mant: str            # digits of the mantissa without sign
    exp: int
    d: int               # decimals of the mantissa
    start: int = 0
    end: int = 0

    @property
    def value(self) -> float:
        return float(self.mant)


def parse_tok(text: str, start: int = 0, end: int = 0) -> Tok:
    sign = text[0] if text and text[0] in "+-" else ""
    body = text[len(sign):]
    m = re.match(r"(\d+\.(\d+))(?:[eE]([+\-]?\d+))?$", body)
    if not m:
        raise ValueError(text)
    return Tok(text=text, sign=sign, mant=m.group(1), exp=int(m.group(3) or 0), d=len(m.group(2)), start=start, end=end)


def tokens(text: str) -> list[Tok]:
    return [parse_tok((m.group(1) or "") + m.group(2), m.start(), m.end()) for m in NUM_RE.finditer(text)]


def matches(tok: Tok, x: float) -> bool:
    """The document number equals the cell rounded to its number of decimals (a tie, such as 0.25 for one decimal, matches both neighbours); sign rules in the module doc."""
    y = x / (10.0 ** tok.exp)
    half = 0.5 * 10 ** (-tok.d) + DEFAULT_TOL
    v = tok.value
    if tok.sign == "":
        return abs(abs(y) - v) <= half
    target = -v if tok.sign == "-" else v
    return abs(y - target) <= half


def _keys(x: float, d: int) -> set[str]:
    out = set()
    for q in (round(abs(x), d), float(Decimal(repr(abs(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))):
        out.add(f"{q:.{d}f}")
    return out


def num_cell(s) -> float | None:
    if isinstance(s, (int, float)) and not isinstance(s, bool):
        return float(s) if s == s else None
    if isinstance(s, str):
        t = s.strip()
        if re.fullmatch(r"[+\-]?\d+(?:\.\d+)?(?:[eE][+\-]?\d+)?", t):
            return float(t)
    return None


def interval_triples(cols: list[str]) -> list[tuple[str, str, str]]:
    """(point, lo, hi) column triples by the naming of the round-2a tables."""
    S = set(cols)
    out: list[tuple[str, str, str]] = []
    for lo in cols:
        cand: list[tuple[str, str]] = []
        if lo.endswith("_lo"):
            base = lo[:-3]
            cand.append((base, base + "_hi"))
        if lo.startswith("lo_"):
            cand.append(("median_" + lo[3:], "hi_" + lo[3:]))
        if lo.endswith("lo") and lo[:-2].endswith("_"):
            pre = lo[:-2]
            cand.append((pre + "score", pre + "hi"))
            cand.append((pre + "median", pre + "hi"))
        if lo == "lo":
            cand.append(("score", "hi"))
        for p, hi in cand:
            if p in S and hi in S:
                out.append((p, lo, hi))
    return out


# ----------------------------------------------------------------------------------------------------------- sources
class Source:
    """One committed file as rows of cells.  csv: a row per record; json: a row per dict with numeric leaves; md / txt: a row per line (the decimals written in it)."""

    def __init__(self, path: Path):
        self.path = path
        self.kind = path.suffix.lstrip(".").lower()
        self.rows: list[dict[str, float]] = []
        self.strrows: list[dict[str, str]] = []
        self.embedded: list[float] = []
        self.emb_rows: list[list[float]] = []
        self._load()
        self.cells: list[float] = [v for r in self.rows for v in r.values()]
        self.triples = interval_triples(sorted({k for r in self.rows for k in r})) if self.kind == "csv" else []
        self._keys: dict[int, tuple[set[str], dict[str, list[int]], dict[str, set[str]]]] = {}
        self._emb: dict[int, set[str]] = {}

    def _load(self) -> None:
        k = self.kind
        if k in ("csv", "tsv"):
            with open(self.path, newline="", errors="ignore") as f:
                for rec in csv.DictReader(f, delimiter="," if k == "csv" else "\t"):
                    row, srow, emb = {}, {}, []
                    for c, v in rec.items():
                        if c is None or v is None:
                            continue
                        x = num_cell(v)
                        if x is not None:
                            row[c] = x
                        elif v:
                            srow[c] = v
                            emb += [float(m.group(0)) for m in re.finditer(r"(?<![\d.])\d+\.\d+", v)]
                    self.embedded += emb
                    self.rows.append(row)
                    self.strrows.append(srow)
                    self.emb_rows.append(emb)
        elif k == "json":
            data = json.loads(self.path.read_text(errors="ignore"))

            def walk(o):
                if isinstance(o, dict):
                    row = {}
                    for kk, v in o.items():
                        x = num_cell(v)
                        if x is not None:
                            row[str(kk)] = x
                    if row:
                        self.rows.append(row)
                    for kk, v in o.items():
                        if isinstance(v, str):
                            self.embedded += [float(m.group(0)) for m in re.finditer(r"(?<=[A-Za-z_])\d+\.\d+", v)]
                        walk(v)
                    for kk in o:
                        if re.search(r"\d+\.\d+", str(kk)):
                            self.embedded += [float(m.group(0)) for m in re.finditer(r"\d+\.\d+", str(kk))]
                elif isinstance(o, list):
                    nums = {str(i): num_cell(v) for i, v in enumerate(o) if num_cell(v) is not None}
                    if nums:
                        self.rows.append(nums)
                    for v in o:
                        walk(v)
            walk(data)
        else:
            for line in self.path.read_text(errors="ignore").splitlines():
                row = {str(i): t.value * (1 if t.sign != "-" else -1) * (10.0 ** t.exp) for i, t in enumerate(tokens(line))}
                self.rows.append(row)

    def _index(self, d: int):
        """Per number of decimals: the set of rounded magnitudes of every cell, row ids by magnitude, and the signs seen by magnitude."""
        if d not in self._keys:
            allk: set[str] = set()
            inv: dict[str, list[int]] = {}
            signs: dict[str, set[str]] = {}
            for i, r in enumerate(self.rows):
                for x in r.values():
                    for kk in _keys(x, d):
                        allk.add(kk)
                        inv.setdefault(kk, []).append(i)
                        signs.setdefault(kk, set()).add("-" if x < 0 else "+")
                if i < len(self.emb_rows):
                    for x in self.emb_rows[i]:
                        for kk in _keys(x, d):
                            inv.setdefault(kk, []).append(i)
            self._keys[d] = (allk, inv, signs)
        return self._keys[d]

    def has_cell(self, tok: Tok) -> bool:
        if tok.exp:
            return any(matches(tok, x) for x in self.cells)
        allk, _, signs = self._index(tok.d)
        key = f"{abs(tok.value):.{tok.d}f}"
        if key not in allk:
            return False
        if tok.sign == "" or tok.value == 0 or float(key) == 0:
            return True
        return tok.sign in signs[key]

    def has_embedded(self, tok: Tok) -> bool:
        if tok.sign == "-" or tok.exp:
            return False
        if tok.d not in self._emb:
            self._emb[tok.d] = {k for x in self.embedded for k in _keys(x, tok.d)}
        return f"{tok.value:.{tok.d}f}" in self._emb[tok.d]

    def row_candidates(self, toks: list[Tok]) -> list[int]:
        """Rows that hold every token (as a cell, signs respected)."""
        cand: set[int] | None = None
        for t in toks:
            if t.exp:
                ids = {i for i, r in enumerate(self.rows) if any(matches(t, x) for x in r.values())}
            else:
                _, inv, _ = self._index(t.d)
                ids = set(inv.get(f"{abs(t.value):.{t.d}f}", ()))
            cand = ids if cand is None else cand & ids
            if not cand:
                return []
        if cand is None:
            return []
        out = []
        for i in sorted(cand):
            vals = list(self.rows[i].values()) + (self.emb_rows[i] if i < len(self.emb_rows) else [])
            if all(any(matches(t, x) for x in vals) for t in toks):
                out.append(i)
        return out

    def has_triple(self, tx: Tok, tlo: Tok, thi: Tok) -> bool:
        if self.kind == "csv":
            for p, lo, hi in self.triples:
                for r in self.rows:
                    if p in r and lo in r and hi in r and matches(tx, r[p]) and matches(tlo, r[lo]) and matches(thi, r[hi]):
                        return True
            return False
        return bool(self.row_candidates([tx, tlo, thi]))

    def has_pair(self, tlo: Tok, thi: Tok) -> bool:
        if self.kind == "csv":
            for _, lo, hi in self.triples:
                for r in self.rows:
                    if lo in r and hi in r and matches(tlo, r[lo]) and matches(thi, r[hi]):
                        return True
            return False
        return bool(self.row_candidates([tlo, thi]))


# ----------------------------------------------------------------------------------------------------------- the document
@dataclass
class Unit:
    kind: str                 # para | item | row
    text: str
    line: int
    files: list[str]
    heading: str
    caption: str = ""
    fallback: bool = False    # the files come from the section's Sources: line, not from the unit itself


def strip_ticks(s: str) -> str:
    return s.replace("`", "")


def named_files(text: str) -> list[str]:
    out = []
    for m in FILE_RE.finditer(strip_ticks(text)):
        n = m.group(0).strip(".,;:()")
        if n.startswith("http"):
            continue
        out.append(n)
    return list(dict.fromkeys(out))


def mask_refs(text: str) -> str:
    """Blank what is a reference and not a result: section references and file names."""
    t = SECTION_REF.sub(lambda m: " " * len(m.group(0)), text)
    t = FILE_RE.sub(lambda m: " " * len(m.group(0)), t.replace("`", " "))
    return t


def parse_doc(text: str) -> list[Unit]:
    lines = text.splitlines()
    n = len(lines)
    # pass 1: section default files (Sources: lines) for every heading index
    heading_at = [-1] * n
    cur = -1
    for i, ln in enumerate(lines):
        if re.match(r"^#{1,6}\s", ln):
            cur = i
        heading_at[i] = cur
    defaults: dict[int, list[str]] = {}
    in_code = False
    for i, ln in enumerate(lines):
        if ln.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"(?i)^\s*sources?\s*:", ln):
            defaults.setdefault(heading_at[i], [])
            defaults[heading_at[i]] += named_files(ln)
    units: list[Unit] = []
    in_code = False
    i = 0
    last_text_block = ""
    while i < n:
        ln = lines[i]
        if ln.strip().startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if in_code or not ln.strip():
            i += 1
            continue
        h = heading_at[i]
        heading = lines[h] if h >= 0 else ""
        dflt = defaults.get(h, [])
        if re.match(r"^#{1,6}\s", ln):
            i += 1
            continue
        if ln.lstrip().startswith("|"):
            j = i
            block = []
            while j < n and lines[j].lstrip().startswith("|"):
                block.append((j, lines[j]))
                j += 1
            caption = last_text_block
            cap_files = named_files(caption) or dflt
            for k, (jj, row) in enumerate(block):
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if k == 0 or all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    continue
                units.append(Unit("row", row, jj + 1, cap_files, heading, caption + " || " + block[0][1]))
            i = j
            continue
        # paragraph or list item: gather the lines up to a blank line or the next list marker
        j = i
        buf = [ln]
        is_item = bool(re.match(r"^\s*([*\-]|\d+\.)\s+", ln))
        j += 1
        while j < n and lines[j].strip() and not re.match(r"^\s*([*\-]|\d+\.)\s+", lines[j]) and not lines[j].lstrip().startswith("|") and not re.match(r"^#{1,6}\s", lines[j]) and not lines[j].strip().startswith("```"):
            buf.append(lines[j])
            j += 1
        text_u = " ".join(b.strip() for b in buf)
        own = named_files(text_u)
        files = own or ([] if is_item and False else dflt)
        units.append(Unit("item" if is_item else "para", text_u, i + 1, files, heading, last_text_block if is_item else "", fallback=not own))
        if not is_item:
            last_text_block = text_u
        elif not last_text_block.endswith(":"):
            pass
        i = j
    # list items inherit the files of their lead-in paragraph when it ends with ':' and they name none
    prev_para = None
    for u in units:
        if u.kind == "para":
            prev_para = u
        elif u.kind == "item" and u.fallback and prev_para is not None and prev_para.text.rstrip().endswith(":") and prev_para.files and not prev_para.fallback:
            u.files = prev_para.files
            u.fallback = False
    return units


# ----------------------------------------------------------------------------------------------------------- the check
def resolve(name: str, root: Path, base: Path) -> list[Path] | str:
    """Files for a name in the document: repo-relative, relative to the results directory, or a unique suffix match under it; a name with * is a glob.  A string is an error."""
    if "*" in name:
        hits = sorted(set(list(base.glob(name)) + list(root.glob(name))))
        return hits or f"no file matches {name}"
    for b in (root, base):
        p = b / name
        if p.is_file():
            return [p]
    hits = [p for p in base.rglob("*") if p.is_file() and (str(p.relative_to(base)) == name or str(p.relative_to(base)).endswith("/" + name))]
    if len(hits) == 1:
        return hits
    return f"{name}: {'ambiguous (' + ', '.join(str(h.relative_to(base)) for h in hits) + ')' if hits else 'not found'}"


class Checker:
    def __init__(self, root: Path, base: Path, loose: list[Path] | None = None):
        self.root, self.base = root, base
        self.cache: dict[Path, Source] = {}
        self.unresolved: list[str] = []
        self.loose_pool: list[Source] | None = None
        if loose:
            self.loose_pool = [self.src(p) for d in loose for p in sorted(Path(d).rglob("*")) if p.is_file() and p.suffix in (".csv", ".json", ".md", ".txt")]

    def src(self, p: Path) -> Source:
        if p not in self.cache:
            self.cache[p] = Source(p)
        return self.cache[p]

    def sources_for(self, names: list[str]) -> list[Source]:
        if self.loose_pool is not None:
            return self.loose_pool
        out: list[Source] = []
        for n in names:
            r = resolve(n, self.root, self.base)
            if isinstance(r, str):
                if r not in self.unresolved:
                    self.unresolved.append(r)
                continue
            out += [self.src(p) for p in r]
        return out

    def check_doc(self, text: str, allow: list[str] | None = None) -> dict:
        allow = set(allow or [])
        units = parse_doc(text)
        res = {"numbers_checked": 0, "found_in_cell": 0, "found_in_setting_name": 0, "found_as_declared_md": 0, "not_found": [], "units_without_source": [], "triples": {"checked": 0, "found": 0, "not_found": []},
               "pairs": {"checked": 0, "found": 0, "not_found": []}, "table_rows": {"checked": 0, "found_as_one_row": 0, "not_found": []}, "allowed": [], "context_warnings": [], "wording_warnings": []}
        seen_ctx: set[tuple] = set()
        for u in units:
            body = mask_refs(HEADING_NUM.sub(r"\1", u.text))
            toks = tokens(body)
            if not toks:
                continue
            srcs = self.sources_for(u.files)
            where = f"line {u.line}: {u.text[:110]}"
            if not srcs:
                res["units_without_source"].append(where)
                continue
            # interval groups first
            consumed: set[int] = set()
            for m in TRIPLE_RE.finditer(body):
                a, b, c = (parse_tok(g) for g in m.groups())
                res["triples"]["checked"] += 1
                if any(s.has_triple(a, b, c) for s in srcs):
                    res["triples"]["found"] += 1
                else:
                    res["triples"]["not_found"].append(f"{m.group(0)}  [{where}]")
                for k, t in enumerate(toks):
                    if m.start() <= t.start < m.end():
                        consumed.add(k)
            spans = [(m.start(), m.end()) for m in TRIPLE_RE.finditer(body)]
            for m in PAIR_RE.finditer(body):
                if any(s0 <= m.start() and m.end() <= e0 for s0, e0 in spans):
                    continue
                a, b = (parse_tok(g) for g in m.groups())
                res["pairs"]["checked"] += 1
                if any(s.has_pair(a, b) for s in srcs):
                    res["pairs"]["found"] += 1
                else:
                    res["pairs"]["not_found"].append(f"{m.group(0)}  [{where}]")
                for k, t in enumerate(toks):
                    if m.start() <= t.start < m.end():
                        consumed.add(k)
            # table rows: all decimals in one row of a named file
            if u.kind == "row":
                res["table_rows"]["checked"] += 1
                if any(s.row_candidates(toks) for s in srcs if not (s.kind == "md" and self.loose_pool is None and len(srcs) > 1)):
                    res["table_rows"]["found_as_one_row"] += 1
                else:
                    res["table_rows"]["not_found"].append(f"{where}  files: {[s.path.name for s in srcs]}")
            for k, t in enumerate(toks):
                res["numbers_checked"] += 1
                if t.text in allow or t.text.lstrip("+-") in allow:
                    res["allowed"].append(t.text)
                    continue
                if any(s.has_cell(t) for s in srcs if s.kind != "md"):
                    res["found_in_cell"] += 1
                elif any(s.has_embedded(t) for s in srcs if s.kind != "md"):
                    res["found_in_setting_name"] += 1
                elif any(s.has_cell(t) for s in srcs if s.kind == "md"):
                    res["found_as_declared_md"] += 1
                else:
                    res["not_found"].append(f"{t.text}  [{where}]  files: {[s.path.name for s in srcs]}")
            # context warnings (population, capture, mask source) per unit / table
            ctx_key = (u.caption if u.kind == "row" else u.text, u.heading)
            if u.kind == "row" and ctx_key in seen_ctx:
                pass
            else:
                seen_ctx.add(ctx_key)
                scope = (u.text + " " + u.caption + " " + u.heading) if u.kind != "row" else (u.caption + " " + u.heading)
                if u.kind == "row":
                    probe = u.caption
                else:
                    probe = u.text
                if RESULT_WORDS.search(probe):
                    missing = [name for name, rx in (("population", POP_RE), ("capture", CAP_RE), ("mask source", MASK_RE)) if not rx.search(scope)]
                    if missing:
                        res["context_warnings"].append(f"{where}  missing: {', '.join(missing)}")
            # wording: better / worse without an interval that excludes 0
            if u.kind != "row":
                for sent in re.split(r"(?<=[.;])\s+(?=[A-Z(*`])", u.text):
                    if COMPARE_WORDS.search(sent) and not NEGATION.search(sent):
                        excl = False
                        for m in SIGNED_TRIPLE_RE.finditer(sent):        # only paired differences are written with explicit signs; a score interval is positive and says nothing about 0
                            lo, hi = float(m.group(2)), float(m.group(3))
                            if lo > 0 or hi < 0 or "*" in sent[m.end():m.end() + 3]:
                                excl = True
                        if not excl:
                            res["wording_warnings"].append(f"line {u.line}: {sent[:140]}")
        res["not_found_count"] = len(res["not_found"]) + len(res["triples"]["not_found"]) + len(res["pairs"]["not_found"]) + len(res["table_rows"]["not_found"])
        res["unresolved_files"] = list(self.unresolved)
        return res


# ----------------------------------------------------------------------------------------------------------- integer claims
def eval_claim(c: dict, root: Path, base: Path):
    """Compute one claim.  csv: `agg` in nrows | nunique | max | min | sum | count_le | count_lt | contains, over the rows that match `where` (column = text); json: the value at `path` (or its length with agg len);
    count_files: the number of files that match the glob in `file` (relative to the results directory or the repo root)."""
    agg = c.get("agg", "")
    if agg == "count_files":
        return len(set(list(base.glob(c["file"])) + list(root.glob(c["file"]))))
    r = resolve(c["file"], root, base)
    if isinstance(r, str):
        raise FileNotFoundError(r)
    p = r[0]
    if p.suffix == ".json":
        o = json.loads(p.read_text())
        for part in c["path"].split("/"):
            o = o[int(part)] if isinstance(o, list) else o[part]
        return len(o) if agg == "len" else o
    with open(p, newline="", errors="ignore") as f:
        rows = list(csv.DictReader(f))
    for k, v in (c.get("where") or {}).items():
        rows = [x for x in rows if x.get(k) == str(v)]
    if agg == "nrows":
        return len(rows)
    col = c["col"]
    if agg == "nunique":
        return len({x[col] for x in rows})
    if agg == "contains":
        return int(len(rows) > 0 and all(t in rows[0][col] for t in c["text"]))
    vals = [float(x[col]) for x in rows if num_cell(x[col]) is not None]
    if agg == "max":
        return max(vals)
    if agg == "min":
        return min(vals)
    if agg == "sum":
        return sum(vals)
    if agg == "count_le":
        return sum(1 for v in vals if v <= float(c["le"]))
    if agg == "count_lt":
        return sum(1 for v in vals if v < float(c["lt"]))
    if agg == "count_gt":
        return sum(1 for v in vals if v > float(c["gt"]))
    raise ValueError(agg)


def check_claims(claims: list[dict], doc: str, root: Path, base: Path) -> dict:
    out = {"checked": 0, "verified": 0, "failed": []}
    flat = re.sub(r"\s+", " ", strip_ticks(doc))
    for c in claims:
        out["checked"] += 1
        try:
            v = eval_claim(c, root, base)
        except Exception as e:  # noqa: BLE001
            out["failed"].append({"id": c.get("id"), "error": repr(e)})
            continue
        ok_val = abs(float(v) - float(c["value"])) < 1e-9
        ok_doc = all(re.sub(r"\s+", " ", strip_ticks(t)) in flat for t in ([c["doc"]] if isinstance(c.get("doc"), str) else c.get("doc", [])))
        if ok_val and ok_doc:
            out["verified"] += 1
        else:
            out["failed"].append({"id": c.get("id"), "file": c["file"], "claimed": c["value"], "computed": v, "doc_text_present": ok_doc})
    return out


# ----------------------------------------------------------------------------------------------------------- command line
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, required=True)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--base", type=Path, default=Path("results/voldial/round2a"))
    ap.add_argument("--claims", type=Path, default=None)
    ap.add_argument("--allow", nargs="*", default=[], help="document numbers that are declared values and not results (listed in the output)")
    ap.add_argument("--loose", nargs="*", default=None, help="directories; ignore the named files and pool every file under them")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--strict-context", action="store_true")
    a = ap.parse_args(argv)
    doc = a.doc.read_text()
    ck = Checker(a.root, a.base, [Path(x) for x in a.loose] if a.loose else None)
    res = ck.check_doc(doc, a.allow)
    res["doc"] = str(a.doc)
    if a.claims is not None:
        res["integer_claims"] = check_claims(json.loads(a.claims.read_text()), doc, a.root, a.base)
    res["ok"] = (res["not_found_count"] == 0 and not res["units_without_source"] and not res["unresolved_files"] and not (res.get("integer_claims") or {}).get("failed") and not (a.strict_context and res["context_warnings"]))
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))
    show = {k: v for k, v in res.items() if k not in ("not_found", "units_without_source", "context_warnings", "wording_warnings", "allowed")}
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: (vv if not isinstance(vv, list) else len(vv)) for kk, vv in v.items()}) for k, v in show.items()}, indent=1))
    for key in ("not_found", "units_without_source", "unresolved_files"):
        for x in res.get(key, []):
            print(f"{key}: {x}")
    for key in ("triples", "pairs", "table_rows"):
        for x in res[key]["not_found"]:
            print(f"{key} not found: {x}")
    for x in (res.get("integer_claims") or {}).get("failed", []):
        print(f"integer claim failed: {x}")
    for x in res["context_warnings"]:
        print(f"context warning: {x}")
    for x in res["wording_warnings"]:
        print(f"wording warning: {x}")
    raise SystemExit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
