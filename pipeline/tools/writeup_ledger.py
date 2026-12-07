"""writeup_ledger: the claims ledger of docs/writeup/README.md, rendered from committed files.

    python3 pipeline/tools/writeup_ledger.py write   # rewrite the marked blocks of README.md, tables/ledger.csv and tables/ledger_sources.csv
    python3 pipeline/tools/writeup_ledger.py check   # re-render and compare with the files on disk; prints the problems or OK (exit 1 on a problem)
    python3 pipeline/tools/writeup_ledger.py list    # print id, label and rendered number of every row, to read against the sources

The rows (claim text, label, evidence, limit) are written by hand in `docs/writeup/tables/ledger_rows.yaml`; every NUMBER of a row is a
placeholder `{name}` that names a `refs` entry of the row, and the script copies it from a committed file:

* a table (`.csv`, `.tsv`): `where` = column values that must select exactly ONE row, `fmt` = a Python format string over the columns of
  that row (`"{median_error_pct:.1f} [{median_error_scene_lo:.1f}, {median_error_scene_hi:.1f}]"`);
* a result file (`.json`): optional dotted `path` (a list is entered with an index or a `key=value` filter), `fmt` over the keys of the
  node, `_value` = the node, `_len` = its length;
* a document or any other text file: `re` = a regular expression that must match exactly ONCE (or `count: true`: at least once, `{_count}`),
  `fmt` over its groups (`{0}` = the whole match, `{1}` ...).

The text of `claim`, `number` and `limit` may not contain a number that is not a placeholder (identifiers such as `H1` or `CONFIRM-1` are
fine): a number cannot be typed into the ledger.  Further checks (all in `check`): the label is one of LABELS; every file read is tracked by git;
every number a placeholder prints is also printed, in order and near each other, by a kit file (docs/writeup/*.md) that the row's evidence
names (a row must be traceable to a kit passage that already states it; `kit: false` marks a reference that the kit does not print, and is
refused by the test); every path and every `section N` / table id of the evidence exists; every id the README cites exists (a range "CLS01 to CLS14" cites every id between) and every
row is cited by the outline; every pointer of the README outside its generated blocks (`FILE.md` section N, Part N, table id T-V4a, figures P1 to P3, C5)
resolves to a heading, a table caption or a figure entry of the kit file it names (a range expands to every member; an id without a letter is met by its lettered members, P2 by P2a and P2b).  `write` refuses to run when a source file has uncommitted changes.

Generated blocks of README.md are marked `<!-- block: NAME -->` ... `<!-- end: NAME -->` (the convention of the repository): one block
`ledger_<group>` per group of rows, `ledger_counts` and `ledger_negative`.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROWS_REL = "docs/writeup/tables/ledger_rows.yaml"
README_REL = "docs/writeup/README.md"
CSV_REL = "docs/writeup/tables/ledger.csv"
SOURCES_REL = "docs/writeup/tables/ledger_sources.csv"
KIT_DIR = "docs/writeup/"

LABELS = (
    "sealed test",
    "sealed test (held-out, first use, not hash-sealed)",
    "development",
    "exploratory",
    "description",
    "PENDING",
    "under review",
)
ID_RE = re.compile(r"^CL[A-Z]\d\d$")
ID_IN_TEXT = re.compile(r"\bCL[A-Z]\d\d\b")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_\-]*\d[A-Za-z0-9_\-]*|\b\d{1,2}[A-Z]\b")      # R0, H1, CONFIRM-1, iphone_v2, lidar_v3b, 8B, 3D
PLACEHOLDER = re.compile(r"\{[^{}]*\}")
XREF = re.compile(r"\b(?:sections?|stages?|steps?|items?|rows?|parts?|tables?|amendments?)\s+\d+(?:\.\d+)*(?:(?:,\s*|\s+and\s+|\s+to\s+)\d+(?:\.\d+)*)*", re.I)
PHRASES = re.compile(r"\b(?:configuration 1|SAM 3D?|Qwen3-VL)\b")
NUM = re.compile(r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?!\w)")
TICKS = re.compile(r"`([^`\n]+)`")
BLOCK_START = re.compile(r"^<!--\s*block:\s*([\w.\-]+)\s*-->\s*$")
BLOCK_END = re.compile(r"^<!--\s*end:\s*([\w.\-]+)\s*-->\s*$")
N_RE = r"[+-]?\d+(?:\.\d+)?"                                          # macro <N> of a `re`
CI_RE = rf"{N_RE} \[{N_RE}, {N_RE}\]"                                 # macro <CI>: 12.3 [-4.5, +6.7]
SECTION_LIST = re.compile(r"\bsections? (?P<sec>\d+(?:\.\d+)*(?:(?:,\s*(?:and\s+)?|\s+and\s+|\s+to\s+)\d+(?:\.\d+)*)*)")
PART_REF = re.compile(r"\bParts? (?P<part>\d+)\b")
TABLE_REF = re.compile(r"\b(?P<tab>T-[A-Z]\d+[a-z]?(?:\s+to\s+T-[A-Z]\d+[a-z]?)?)\b")
FIGURE_LIST = re.compile(r"\bfigures? (?P<fig>[PC]\d+[a-z]?(?:\s*\([^()]*\))?(?:(?:,\s*(?:and\s+)?|\s+and\s+|\s+to\s+)[PC]\d+[a-z]?(?:\s*\([^()]*\))?)*)")
FILE_REF = re.compile(r"`(?P<file>[^`\s]+)`")
POINTER = re.compile("|".join(f"(?:{r.pattern})" for r in (FILE_REF, SECTION_LIST, PART_REF, TABLE_REF, FIGURE_LIST)))
WINDOW = 500                    # characters within which the numbers of one placeholder must stand in a kit file

ROW_KEYS = {"id", "group", "claim", "label", "number", "evidence", "limit", "refs", "negative", "pending", "review"}
REF_KEYS = {"file", "where", "path", "re", "fmt", "count", "kit"}
REQUIRED = ("id", "group", "claim", "label", "number", "evidence", "limit")


class LedgerError(Exception):
    pass


# --------------------------------------------------------------------------- git


def _git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", "-c", "core.abbrev=8", *args], cwd=root, capture_output=True, text=True)
    return out.stdout.strip()


def git_tracked(root: Path) -> set[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout.decode()
    return {f for f in out.split("\0") if f}


def git_commit_of(root: Path, rel: str) -> str:
    return _git(root, "log", "-1", "--format=%h", "--", rel) or "untracked"


def git_dirty(root: Path, rel: str) -> bool:
    return bool(_git(root, "status", "--porcelain", "--", rel))


# --------------------------------------------------------------------------- helpers


def parse_cell(v: str):
    """A table cell as a number when it is one, None when empty or nan, else the text."""
    s = v.strip()
    if s == "" or s.lower() in ("nan", "inf", "-inf", "none"):
        return None
    try:
        return float(s)
    except ValueError:
        return s


def one_line(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def cell(s: str) -> str:
    """A text for a markdown table cell."""
    return one_line(s).replace("|", "\\|")


def number_tokens(s: str) -> list[str]:
    return [t.lstrip("+") for t in NUM.findall(s)]


def tokens_in_text(toks: list[str], text: str, window: int = WINDOW) -> bool:
    """The numbers `toks` stand in `text` in this order, each within `window` characters of the first."""
    if not toks:
        return True

    def pat(t: str) -> re.Pattern:
        lead = r"(?<![\w.\-])" if not t.startswith("-") else r"(?<![\w.])"
        return re.compile(lead + re.escape(t) + r"(?!\d|\.\d)")

    pats = [pat(t) for t in toks]
    for m in pats[0].finditer(text):
        end = m.end()
        limit = m.start() + window
        ok = True
        for p in pats[1:]:
            m2 = p.search(text, end, limit)
            if not m2:
                ok = False
                break
            end = m2.end()
        if ok:
            return True
    return False


def headings_of(text: str) -> set[str]:
    """Section numbers of the markdown headings (`### 1.4 T-V4: ...` gives '1.4'; `## 2. Estimator studies` gives '2')."""
    out = set()
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(\d+(?:\.\d+)*)\.?(?:\s|$)", line)
        if m:
            out.add(m.group(1))
    return out


def expand_numbers(spec: str) -> list[str]:
    """'1.1 to 1.3, 1.5' -> 1.1 1.2 1.3 1.5 (a range between numbers of the same depth and parent lists every member)."""
    out: list[str] = []
    prev, rng = None, False
    for m in re.finditer(r"(\d+(?:\.\d+)*)|\bto\b", spec):
        if m.group(1) is None:
            rng = True
            continue
        n = m.group(1)
        if rng and prev is not None:
            a, b = prev.split("."), n.split(".")
            if len(a) == len(b) and a[:-1] == b[:-1] and int(a[-1]) < int(b[-1]):
                out += [".".join(a[:-1] + [str(k)]) for k in range(int(a[-1]) + 1, int(b[-1]))]
        out.append(n)
        prev, rng = n, False
    return out


def expand_ids(spec: str, pattern: str) -> list[str]:
    """'P1 to P3, C5' -> P1 P2 P3 C5; 'T-V4a to T-V4d' -> T-V4a T-V4b T-V4c T-V4d (`pattern`: prefix, number, optional letter)."""
    out: list[str] = []
    prev, rng = None, False
    for m in re.finditer(pattern + r"|\bto\b", spec):
        if m.group(0) == "to":
            rng = True
            continue
        pre, num, let = m.group("pre"), int(m.group("num")), m.group("let") or ""
        if rng and prev is not None and prev[0] == pre:
            if prev[2] == let == "" and prev[1] < num:
                out += [f"{pre}{k}" for k in range(prev[1] + 1, num)]
            elif prev[1] == num and prev[2] and let and prev[2] < let:
                out += [f"{pre}{num}{chr(c)}" for c in range(ord(prev[2]) + 1, ord(let))]
        out.append(f"{pre}{num}{let}")
        prev, rng = (pre, num, let), False
    return out


# --------------------------------------------------------------------------- the ledger


@dataclass
class Rendered:
    id: str
    group: str
    claim: str
    label: str
    number: str
    evidence: str
    limit: str
    negative: bool
    sources: list[str] = field(default_factory=list)
    review: str = ""

    @property
    def label_text(self) -> str:
        return f"under review ({self.review})" if self.label == "under review" else self.label


class Ledger:
    def __init__(self, root: Path = ROOT, rows_rel: str = ROWS_REL, readme_rel: str = README_REL, tracked: set[str] | None = None,
                 commit_of=None, dirty=None):
        self.root = Path(root)
        self.rows_rel = rows_rel
        self.readme_rel = readme_rel
        self.tracked = tracked if tracked is not None else git_tracked(self.root)
        self.commit_of = commit_of or (lambda rel: git_commit_of(self.root, rel))
        self.dirty = dirty or (lambda rel: git_dirty(self.root, rel))
        self._files: dict[str, object] = {}
        self._text: dict[str, str] = {}
        self.problems: list[str] = []

    # ----- loading
    def load(self) -> tuple[list[dict], list[dict]]:
        try:
            import yaml
        except ImportError as exc:                     # pragma: no cover
            raise LedgerError("PyYAML is needed to read " + self.rows_rel) from exc
        data = yaml.safe_load((self.root / self.rows_rel).read_text())
        if not isinstance(data, dict) or set(data) - {"groups", "rows", "defs"} or "rows" not in data or "groups" not in data:
            raise LedgerError("the rows file must hold the keys `groups` and `rows` (and `defs`, a free place for YAML anchors)")
        groups, rows = data["groups"], data["rows"]
        gids = []
        for g in groups:
            if set(g) != {"id", "title"}:
                raise LedgerError(f"group {g!r}: keys must be id and title")
            gids.append(g["id"])
        if len(set(gids)) != len(gids):
            raise LedgerError("duplicate group ids")
        seen = set()
        for r in rows:
            extra = set(r) - ROW_KEYS
            if extra:
                raise LedgerError(f"row {r.get('id')}: unknown keys {sorted(extra)}")
            miss = [k for k in REQUIRED if k not in r]
            if miss:
                raise LedgerError(f"row {r.get('id')}: missing keys {miss}")
            if not ID_RE.match(r["id"]):
                raise LedgerError(f"row id {r['id']!r} must look like CLS01 (CL, a group letter, two digits)")
            if r["id"] in seen:
                raise LedgerError(f"duplicate row id {r['id']}")
            seen.add(r["id"])
            if r["group"] not in gids:
                raise LedgerError(f"row {r['id']}: unknown group {r['group']!r}")
            if r["id"][2] != r["group"]:
                raise LedgerError(f"row {r['id']}: the third letter of the id must be the group id {r['group']!r}")
            if r["label"] not in LABELS:
                raise LedgerError(f"row {r['id']}: label {r['label']!r} is not one of {LABELS}")
        return groups, rows

    # ----- files
    def _check_path(self, rel: str, what: str) -> None:
        if rel.startswith("/") or ".." in Path(rel).parts:
            raise LedgerError(f"{what}: path {rel!r} must be relative to the repository root")
        if rel not in self.tracked:
            raise LedgerError(f"{what}: {rel} is not tracked by git (a source must be a committed file)")
        if not (self.root / rel).is_file():
            raise LedgerError(f"{what}: {rel} does not exist")

    def text(self, rel: str) -> str:
        if rel not in self._text:
            self._text[rel] = (self.root / rel).read_text(encoding="utf-8", errors="replace")
        return self._text[rel]

    def table(self, rel: str) -> list[dict]:
        if rel not in self._files:
            delim = "\t" if rel.endswith(".tsv") else ","
            with open(self.root / rel, newline="", encoding="utf-8") as fh:
                self._files[rel] = list(csv.DictReader(fh, delimiter=delim))
        return self._files[rel]  # type: ignore[return-value]

    def json(self, rel: str):
        if rel not in self._files:
            self._files[rel] = json.loads(self.text(rel))
        return self._files[rel]

    # ----- one placeholder
    def resolve(self, rid: str, name: str, ref: dict) -> tuple[str, str]:
        what = f"row {rid}, ref {name}"
        extra = set(ref) - REF_KEYS
        if extra:
            raise LedgerError(f"{what}: unknown keys {sorted(extra)}")
        if "file" not in ref:
            raise LedgerError(f"{what}: `file` is missing")
        rel = ref["file"]
        self._check_path(rel, what)
        fmt = ref.get("fmt", "{_value}")
        args: tuple = ()
        fields: dict = {}
        if rel.endswith((".csv", ".tsv")):
            where = ref.get("where")
            if not isinstance(where, dict):
                raise LedgerError(f"{what}: a table needs `where` (a mapping; {{}} for a one-row table)")
            rows = self.table(rel)
            if not rows:
                raise LedgerError(f"{what}: {rel} has no rows")
            header = list(rows[0].keys())
            for col in where:
                if col not in header:
                    raise LedgerError(f"{what}: column {col!r} is not in {rel} (columns: {header[:12]}...)")
            hit = [r for r in rows if all((r[c] or "").strip() == str(v).strip() for c, v in where.items())]
            if ref.get("count"):
                if not hit:
                    raise LedgerError(f"{what}: `where` {where} selects no row of {rel}")
                fields = {"_count": len(hit)}
            else:
                if len(hit) != 1:
                    raise LedgerError(f"{what}: `where` {where} selects {len(hit)} rows of {rel}, it must select exactly one")
                fields = {k: parse_cell(v or "") for k, v in hit[0].items()}
                fields.update({f"c{i}": parse_cell(v or "") for i, v in enumerate(hit[0].values())})      # c0, c1, ...: columns by position
        elif rel.endswith(".json"):
            node = self.json(rel)
            for tok in [t for t in str(ref.get("path", "")).split(".") if t]:
                node = self._step(node, tok, what)
            fields = {"_value": node}
            if isinstance(node, dict):
                fields.update(node)
            if isinstance(node, (dict, list)):
                fields["_len"] = len(node)
        else:
            pattern = ref.get("re")
            if not pattern:
                raise LedgerError(f"{what}: a text file needs `re`")
            pattern = pattern.replace("<CI>", CI_RE).replace("<N>", N_RE)
            try:
                ms = list(re.finditer(pattern, self.text(rel), re.M))
            except re.error as exc:
                raise LedgerError(f"{what}: bad regular expression ({exc})") from exc
            if ref.get("count"):
                if not ms:
                    raise LedgerError(f"{what}: `re` matches nothing in {rel}")
                fields = {"_count": len(ms)}
            else:
                if len(ms) != 1:
                    raise LedgerError(f"{what}: `re` matches {len(ms)} times in {rel}, it must match exactly once")
                args = (ms[0].group(0),) + ms[0].groups()
        try:
            out = fmt.format(*args, **fields)
        except (KeyError, IndexError) as exc:
            raise LedgerError(f"{what}: `fmt` uses {exc} which the source does not have") from exc
        except (ValueError, TypeError) as exc:
            raise LedgerError(f"{what}: `fmt` cannot be applied ({exc}); a missing value is reported as not recorded, never written") from exc
        if re.search(r"\bnan\b|\bNone\b|\binf\b", out):
            raise LedgerError(f"{what}: the value is not a number ({out!r})")
        return out, rel

    @staticmethod
    def _step(node, tok: str, what: str):
        try:
            if "=" in tok:
                key, val = tok.split("=", 1)
                hit = [x for x in node if isinstance(x, dict) and str(x.get(key)) == val]
                if len(hit) != 1:
                    raise LedgerError(f"{what}: filter {tok} selects {len(hit)} entries")
                return hit[0]
            if isinstance(node, list):
                return node[int(tok)]
            return node[tok]
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise LedgerError(f"{what}: path step {tok!r} does not exist") from exc

    # ----- one row
    @staticmethod
    def _typed_numbers(tpl: str) -> list[str]:
        rest = PLACEHOLDER.sub(" ", tpl)
        rest = XREF.sub(" ", rest)
        rest = PHRASES.sub(" ", rest)
        rest = IDENT.sub(" ", rest)
        return re.findall(r"\d+(?:\.\d+)?", rest)

    def kit_files_of(self, evidence: str) -> list[str]:
        out = []
        for span in TICKS.findall(evidence):
            s = span.strip()
            if s.startswith(KIT_DIR) and s.endswith(".md") and s in self.tracked:
                out.append(s)
        return out

    def render_row(self, r: dict) -> Rendered:
        rid = r["id"]
        refs = r.get("refs") or {}
        results: dict[str, str] = {}
        sources: list[str] = []
        kit_files = self.kit_files_of(r["evidence"])
        for name, ref in refs.items():
            out, rel = self.resolve(rid, name, ref)
            results[name] = out
            if rel not in sources:
                sources.append(rel)
            if ref.get("kit", True) is False and r["label"] != "PENDING":
                raise LedgerError(f"row {rid}, ref {name}: `kit: false` is allowed in PENDING rows only (a result row states only numbers the kit prints)")
            if ref.get("kit", True):
                toks = number_tokens(out)
                if toks:
                    if not kit_files:
                        raise LedgerError(f"row {rid}: the evidence names no kit file (docs/writeup/*.md) that states the number of ref {name}")
                    if not any(tokens_in_text(toks, self.text(k)) for k in kit_files):
                        raise LedgerError(f"row {rid}, ref {name}: the numbers {toks} are not printed together by the kit file(s) named in the evidence {kit_files}")
        texts = {}
        for key in ("claim", "number", "limit"):
            tpl = r[key]
            bad = self._typed_numbers(tpl)
            if bad:
                raise LedgerError(f"row {rid}: `{key}` contains typed numbers {bad}; a number must be a placeholder of a ref")
            try:
                texts[key] = tpl.format(**results)
            except (KeyError, IndexError, ValueError) as exc:
                raise LedgerError(f"row {rid}: `{key}` has a placeholder without a ref ({exc})") from exc
        used = set()
        for key in ("claim", "number", "limit"):
            used |= set(re.findall(r"\{(\w+)\}", r[key]))
        unused = set(refs) - used
        if unused:
            raise LedgerError(f"row {rid}: refs {sorted(unused)} are never used")
        label = r["label"]
        pend = r.get("pending") or []
        if label == "PENDING":
            if not pend:
                raise LedgerError(f"row {rid}: a PENDING row names the file its number will come from (`pending`)")
            if not one_line(texts["number"]).startswith("PENDING"):
                raise LedgerError(f"row {rid}: the number cell of a PENDING row starts with PENDING")
            for p in pend:
                if p not in texts["number"]:
                    raise LedgerError(f"row {rid}: the number cell does not name the pending file {p}")
        elif pend:
            raise LedgerError(f"row {rid}: `pending` is for PENDING rows only")
        review = one_line(r.get("review") or "")
        if label == "under review" and not review:
            raise LedgerError(f"row {rid}: an `under review` row names the finding (`review`)")
        if label != "under review" and review:
            raise LedgerError(f"row {rid}: `review` is for `under review` rows only")
        if label not in ("PENDING", "description", "under review") and not refs:
            raise LedgerError(f"row {rid}: a result row has at least one number (a ref)")
        self._check_evidence(rid, r["evidence"])
        return Rendered(rid, r["group"], one_line(texts["claim"]), label, one_line(texts["number"]), one_line(r["evidence"]),
                        one_line(texts["limit"]), bool(r.get("negative", False)), sources, review)

    # ----- evidence
    def _check_evidence(self, rid: str, evidence: str) -> None:
        spans = TICKS.findall(evidence)
        if not spans:
            raise LedgerError(f"row {rid}: the evidence names no file (in backticks)")
        for span in spans:
            s = span.strip()
            if "/" in s and re.search(r"\.\w{1,5}$", s) and " " not in s:
                if s not in self.tracked:
                    raise LedgerError(f"row {rid}: evidence path {s} is not a tracked file")
        for clause in evidence.split(";"):
            kit = [s.strip() for s in TICKS.findall(clause) if s.strip().startswith(KIT_DIR) and s.strip().endswith(".md") and s.strip() in self.tracked]
            secs = re.findall(r"\bsections? (\d+(?:\.\d+)*)", clause)
            secs += [x for grp in re.findall(r"\bsections? \d+(?:\.\d+)*(?:(?:,| and| to) \d+(?:\.\d+)*)+", clause) for x in re.findall(r"\d+(?:\.\d+)*", grp)]
            ids = re.findall(r"\bT-[A-Z]\d+[a-z]?\b", clause)
            if not kit:
                continue
            heads = set().union(*[headings_of(self.text(k)) for k in kit])
            for s in secs:
                if s not in heads:
                    raise LedgerError(f"row {rid}: section {s} is not a heading of {kit}")
            for t in ids:
                if not any(re.search(r"^\*\*" + re.escape(t) + r"\b", self.text(k), re.M) for k in kit):
                    raise LedgerError(f"row {rid}: table id {t} has no caption in {kit}")

    # ----- everything
    def render_all(self) -> tuple[list[dict], list[Rendered]]:
        groups, rows = self.load()
        out = []
        errors = []
        for r in rows:
            try:
                out.append(self.render_row(r))
            except LedgerError as exc:
                errors.append(str(exc))
        if errors:
            raise LedgerError("\n".join(errors))
        return groups, out

    # ----- output forms
    @staticmethod
    def group_table(rows: list[Rendered]) -> str:
        lines = ["| id | claim | label | number | evidence | what limits it |", "|---|---|---|---|---|---|"]
        for r in rows:
            lines.append("| " + " | ".join([r.id, cell(r.claim), cell(r.label_text), cell(r.number), cell(r.evidence), cell(r.limit)]) + " |")
        return "\n".join(lines)

    @staticmethod
    def counts_table(groups: list[dict], rows: list[Rendered]) -> str:
        lines = ["| label | rows | of which negative or null results |", "|---|---:|---:|"]
        for lab in LABELS:
            sel = [r for r in rows if r.label == lab]
            lines.append(f"| {lab} | {len(sel)} | {sum(r.negative for r in sel)} |")
        lines.append(f"| all labels | {len(rows)} | {sum(r.negative for r in rows)} |")
        lines.append("")
        lines.append("| group | rows |")
        lines.append("|---|---:|")
        for g in groups:
            lines.append(f"| {g['title']} | {sum(r.group == g['id'] for r in rows)} |")
        return "\n".join(lines)

    @staticmethod
    def negative_list(rows: list[Rendered]) -> str:
        ids = [r.id for r in rows if r.negative]
        return "Rows that state a negative or null result: " + ", ".join(ids) + "."

    def blocks(self, groups: list[dict], rows: list[Rendered]) -> dict[str, str]:
        b = {f"ledger_{g['id']}": self.group_table([r for r in rows if r.group == g["id"]]) for g in groups}
        b["ledger_counts"] = self.counts_table(groups, rows)
        b["ledger_negative"] = self.negative_list(rows)
        return b

    @staticmethod
    def csv_text(rows: list[Rendered]) -> str:
        import io
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["id", "group", "label", "negative_or_null", "claim", "number", "evidence", "what_limits_it", "numeric_sources"])
        for r in rows:
            w.writerow([r.id, r.group, r.label_text, "yes" if r.negative else "no", r.claim, r.number, r.evidence, r.limit, ";".join(r.sources)])
        return buf.getvalue()

    def sources_text(self, rows: list[Rendered]) -> str:
        import io
        use: dict[str, list[str]] = {}
        for r in rows:
            for s in r.sources:
                use.setdefault(s, []).append(r.id)
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["path", "last_commit", "rows"])
        for p in sorted(use):
            w.writerow([p, self.commit_of(p), " ".join(use[p])])
        return buf.getvalue()

    # ----- README blocks
    @staticmethod
    def split_blocks(text: str) -> dict[str, tuple[int, int]]:
        """name -> (index of the first line inside, index of the end line) in text.splitlines()."""
        lines = text.splitlines()
        out: dict[str, tuple[int, int]] = {}
        cur = None
        for i, line in enumerate(lines):
            m = BLOCK_START.match(line)
            if m:
                if cur:
                    raise LedgerError(f"block {cur[0]} is not closed before block {m.group(1)}")
                cur = (m.group(1), i + 1)
                continue
            m = BLOCK_END.match(line)
            if m:
                if not cur or cur[0] != m.group(1):
                    raise LedgerError(f"end marker of block {m.group(1)} without its start")
                if cur[0] in out:
                    raise LedgerError(f"block {cur[0]} appears twice")
                out[cur[0]] = (cur[1], i)
                cur = None
        if cur:
            raise LedgerError(f"block {cur[0]} is not closed")
        return out

    def spliced(self, text: str, blocks: dict[str, str]) -> str:
        spans = self.split_blocks(text)
        lines = text.splitlines()
        for name in blocks:
            if name not in spans:
                raise LedgerError(f"{self.readme_rel} has no block `{name}`")
        for name in sorted(blocks, key=lambda n: -spans[n][0]):
            a, b = spans[name]
            lines[a:b] = [""] + blocks[name].split("\n") + [""]
        return "\n".join(lines) + ("\n" if text.endswith("\n") else "")

    def outline_ids(self, text: str) -> set[str]:
        """Ids cited in the README outside its generated blocks."""
        spans = self.split_blocks(text)
        lines = text.splitlines()
        keep = []
        skip = set()
        for a, b in spans.values():
            skip.update(range(a, b))
        for i, line in enumerate(lines):
            if i not in skip:
                keep.append(line)
        body = "\n".join(keep)
        ids = set(ID_IN_TEXT.findall(body))
        for a, b in re.findall(r"\b(CL[A-Z]\d\d) to (CL[A-Z]\d\d)\b", body):         # a range inside one group: CLS01 to CLS14
            if a[:3] == b[:3] and int(a[3:]) <= int(b[3:]):
                ids |= {f"{a[:3]}{k:02d}" for k in range(int(a[3:]), int(b[3:]) + 1)}
        return ids

    def pointer_problems(self, text: str) -> list[str]:
        """Pointers of the README outside its generated blocks: `FILE.md` section N, Part N, table ids and figure ids must exist.

        The file a section number belongs to is the last markdown file named in backticks earlier in the same sentence (a document outside the kit
        is not checked); with no markdown file named it is a section of the README itself."""
        kit = {Path(p).name: p for p in self.tracked if p.startswith(KIT_DIR) and p.endswith(".md") and "/" not in p[len(KIT_DIR):]}
        skip: set[int] = set()
        for a, b in self.split_blocks(text).values():
            skip.update(range(a, b))
        figs = self.text(kit["FIGURES.md"]) if "FIGURES.md" in kit else None
        problems: list[str] = []
        for n, line in enumerate(text.splitlines()):
            if n in skip or line.startswith("#"):
                continue
            for sentence in re.split(r"(?<=[a-z0-9)])\.\s+(?=[A-Z*])", line):
                cur: str | None = None
                for m in POINTER.finditer(sentence):
                    if m.group("file") is not None:
                        f = m.group("file")
                        base = f.rsplit("/", 1)[-1]
                        if f.endswith(".md"):                       # a table, a script or a result file does not change the document a section number belongs to
                            cur = kit[base] if base in kit and (f == base or f == KIT_DIR + base) else "-"       # "-": a document outside the kit
                    elif m.group("sec") is not None and cur != "-":
                        target = cur or self.readme_rel                    # a section number with no document named is a section of the README itself
                        heads = headings_of(text if target == self.readme_rel else self.text(target))
                        for sec in expand_numbers(m.group("sec")):
                            if sec not in heads:
                                problems.append(f"{self.readme_rel} line {n + 1}: section {sec} is not a heading of {target}")
                    elif m.group("part") is not None and cur not in (None, "-"):
                        if not re.search(r"^#{1,3} Part " + m.group("part") + r"\b", self.text(cur), re.M):
                            problems.append(f"{self.readme_rel} line {n + 1}: Part {m.group('part')} is not a heading of {cur}")
                    elif m.group("tab") is not None:
                        for t in expand_ids(m.group("tab"), r"(?P<pre>T-[A-Z])(?P<num>\d+)(?P<let>[a-z]?)"):
                            if not any(re.search(r"^(?:\*\*|#{1,6} .*?\b)" + re.escape(t) + (r"[a-z]?" if t[-1].isdigit() else "") + r"(?![\w])", self.text(k), re.M) for k in kit.values()):
                                problems.append(f"{self.readme_rel} line {n + 1}: table id {t} has no caption or heading in a kit file")
                    elif m.group("fig") is not None and figs is not None:
                        for fid in expand_ids(re.sub(r"\([^()]*\)", "", m.group("fig")), r"(?P<pre>[PC])(?P<num>\d+)(?P<let>[a-z]?)"):
                            if not re.search(r"^(?:\*\*|\| )" + fid + (r"[a-z]?" if fid[-1].isdigit() else "") + r"\b", figs, re.M):
                                problems.append(f"{self.readme_rel} line {n + 1}: figure {fid} is not an entry of FIGURES.md")
        return problems

    # ----- commands
    def check(self) -> list[str]:
        problems: list[str] = []
        try:
            groups, rows = self.render_all()
        except LedgerError as exc:
            return [str(exc)]
        blocks = self.blocks(groups, rows)
        readme = self.root / self.readme_rel
        text = readme.read_text()
        try:
            want = self.spliced(text, blocks)
        except LedgerError as exc:
            return [str(exc)]
        if want != text:
            spans_now = self.split_blocks(text)
            lines = text.splitlines()
            for name, content in blocks.items():
                a, b = spans_now[name]
                now = "\n".join(lines[a:b]).strip("\n")
                if now != content.strip("\n"):
                    problems.append(f"block `{name}` of {self.readme_rel} differs from its rendering (run `write`)")
        csv_path = self.root / CSV_REL
        if not csv_path.exists() or csv_path.read_text() != self.csv_text(rows):
            problems.append(f"{CSV_REL} differs from its rendering (run `write`)")
        src_path = self.root / SOURCES_REL
        if not src_path.exists() or src_path.read_text() != self.sources_text(rows):
            problems.append(f"{SOURCES_REL} differs from its rendering (run `write`; a source file has a new commit or a row changed its sources)")
        problems += self.pointer_problems(text)
        cited = self.outline_ids(text)
        known = {r.id for r in rows}
        for i in sorted(cited - known):
            problems.append(f"the README cites {i}, which is not a row of the ledger")
        for i in sorted(known - cited):
            problems.append(f"ledger row {i} is not cited by the outline of the README")
        return problems

    def write(self, allow_dirty: bool = False) -> None:
        groups, rows = self.render_all()
        if not allow_dirty:
            for p in sorted({s for r in rows for s in r.sources}):
                if self.dirty(p):
                    raise LedgerError(f"source file {p} has uncommitted changes: commit it first (or --allow-dirty)")
        readme = self.root / self.readme_rel
        text = readme.read_text()
        readme.write_text(self.spliced(text, self.blocks(groups, rows)))
        (self.root / CSV_REL).write_text(self.csv_text(rows))
        (self.root / SOURCES_REL).write_text(self.sources_text(rows))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["write", "check", "list"])
    ap.add_argument("--allow-dirty", action="store_true")
    ns = ap.parse_args(argv)
    led = Ledger()
    try:
        if ns.cmd == "write":
            led.write(ns.allow_dirty)
            problems = led.check()
            print("written; " + ("OK" if not problems else "PROBLEMS:\n" + "\n".join(problems)))
            return 1 if problems else 0
        if ns.cmd == "check":
            problems = led.check()
            print("OK" if not problems else "PROBLEMS:\n" + "\n".join(problems))
            return 1 if problems else 0
        groups, rows = led.render_all()
        for r in rows:
            print(f"{r.id} [{r.label}] {'(negative) ' if r.negative else ''}{r.number}")
        return 0
    except LedgerError as exc:
        print("ERROR:\n" + str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
