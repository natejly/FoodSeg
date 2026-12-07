r"""writeup_bibcheck: structural check of docs/writeup/references.bib and of the citation keys that the markdown files of the kit use.

    python -m tools.writeup_bibcheck [--bib docs/writeup/references.bib] [--md docs/writeup/RELATED_WORK.md ...] [--strict-unused] [--online] [--verification [CSV]]

Run from `pipeline/` (paths are relative to the repository root).  Exit status 1 when one of these holds:
  * a key occurs twice in the .bib;
  * an entry type is not one of article, inproceedings, incollection, book, phdthesis, mastersthesis, techreport, misc;
  * a required field of the type is missing or empty (author or editor or organization for every type; title; year; article: journal;
    inproceedings: booktitle; incollection: booktitle and publisher; book: publisher; thesis: school; techreport: institution;
    misc: one of url, eprint, doi, howpublished);
  * a key does not have the form lower-case letters and digits that contain a four-digit year (for example `curless1996volumetric`, `sam3dteam2025sam`);
  * the `note` field is missing or is not of the form "verified YYYY-MM-DD against <https URL>";
  * a citation key used in a markdown file is not in the .bib.  A citation is a bracket group `[key]` or `[key1; key2]` (not followed by a
    parenthesis, so markdown links are not citations) whose tokens all have the key form, or a LaTeX `\cite{key}` / `\citep{..}` / `\citet{..}`;
    fenced code blocks and inline code are ignored.
`--verification` additionally checks docs/writeup/tables/references_verification.csv (one row per entry plus one per work that could not be verified) against
the .bib: the same keys, an allowed status (verified, verified_with_differences, not_verified), the date of the entry's note, an evidence column, a repository_issue
for verified_with_differences, a `missing` text for not_verified (which has no .bib entry).
Warnings (exit status unchanged unless --strict-unused): a .bib entry that no markdown file cites; the year in a key differs from the `year` field.

`--online` additionally asks the public arXiv API (for entries with `eprint`) and the Crossref DOI registry (for entries with `doi`) and fails when the
registered title differs from the title in the .bib (normalised: letters and digits only, case ignored; an entry that has both an eprint and a DOI is compared
with Crossref only, since the published title may differ from the preprint's).  It sends only identifiers; tests never use it.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ALLOWED_TYPES = ("article", "inproceedings", "incollection", "book", "phdthesis", "mastersthesis", "techreport", "misc")
SKIP_TYPES = ("comment", "string", "preamble")
KEY_RE = re.compile(r"^[a-z][a-z0-9]*?(?:19|20)\d\d[a-z0-9]*$")
NOTE_RE = re.compile(r"verified\s+\d{4}-\d{2}-\d{2}\s+against\s+https?://\S+")
ROOT = Path(__file__).resolve().parents[2]


class BibError(Exception):
    pass


def _skip_ws(s: str, i: int) -> int:
    while i < len(s) and s[i] in " \t\r\n":
        i += 1
    return i


def _read_braced(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{': return (content without the outer braces, index after the closing brace)."""
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise BibError("unbalanced braces starting at offset %d" % i)


def _read_quoted(s: str, i: int) -> tuple[str, int]:
    j = i + 1
    depth = 0
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == '"' and depth == 0:
            return s[i + 1:j], j + 1
        j += 1
    raise BibError("unterminated quoted value at offset %d" % i)


def parse_bib(text: str) -> list[dict]:
    """Return a list of entries: {"type", "key", "fields": {name: value}, "line"} in file order (duplicates kept)."""
    entries: list[dict] = []
    i = 0
    n = len(text)
    while True:
        i = text.find("@", i)
        if i < 0:
            break
        line = text.count("\n", 0, i) + 1
        m = re.compile(r"@\s*([A-Za-z]+)\s*([{(])").match(text, i)
        if not m:
            i += 1
            continue
        etype = m.group(1).lower()
        opener = m.group(2)
        if etype in SKIP_TYPES:
            # skip to the matching close
            if opener == "{":
                _, i = _read_braced(text, m.end() - 1)
            else:
                i = m.end()
            continue
        j = m.end()
        km = re.compile(r"\s*([^\s,{}=]+)\s*,").match(text, j)
        if not km:
            raise BibError("line %d: entry of type %s has no key" % (line, etype))
        key = km.group(1)
        j = km.end()
        fields: dict[str, str] = {}
        close = "}" if opener == "{" else ")"
        while True:
            j = _skip_ws(text, j)
            if j >= n:
                raise BibError("line %d: entry %s is not closed" % (line, key))
            if text[j] == close:
                j += 1
                break
            if text[j] == ",":
                j += 1
                continue
            fm = re.compile(r"([A-Za-z][A-Za-z0-9_\-:]*)\s*=\s*").match(text, j)
            if not fm:
                raise BibError("line %d: entry %s: cannot read a field at %r" % (line, key, text[j:j + 30]))
            name = fm.group(1).lower()
            j = fm.end()
            parts = []
            while True:
                j = _skip_ws(text, j)
                if j >= n:
                    raise BibError("line %d: entry %s: value of %s is not closed" % (line, key, name))
                c = text[j]
                if c == "{":
                    v, j = _read_braced(text, j)
                elif c == '"':
                    v, j = _read_quoted(text, j)
                else:
                    vm = re.compile(r"[^\s,#{}()]+").match(text, j)
                    if not vm:
                        raise BibError("line %d: entry %s: bad value for %s" % (line, key, name))
                    v, j = vm.group(0), vm.end()
                parts.append(v)
                j = _skip_ws(text, j)
                if j < n and text[j] == "#":
                    j += 1
                    continue
                break
            fields[name] = "".join(parts)
        entries.append({"type": etype, "key": key, "fields": fields, "line": line})
        i = j
    return entries


def _clean(v: str) -> str:
    return re.sub(r"\s+", " ", v.replace("{", "").replace("}", "")).strip()


def check_entries(entries: list[dict]) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for the entries themselves (no markdown involved)."""
    errors: list[str] = []
    warns: list[str] = []
    seen: dict[str, int] = {}
    for e in entries:
        k, t, f, ln = e["key"], e["type"], e["fields"], e["line"]
        where = "%s (line %d)" % (k, ln)
        if k in seen:
            errors.append("duplicate key %s (first at line %d, again at line %d)" % (k, seen[k], ln))
        else:
            seen[k] = ln
        if t not in ALLOWED_TYPES:
            errors.append("%s: entry type @%s is not allowed (use one of %s)" % (where, t, ", ".join(ALLOWED_TYPES)))
            continue
        if not KEY_RE.match(k):
            errors.append("%s: key must be lower-case letters and digits and contain a four-digit year (curless1996volumetric)" % where)

        def has(*names: str) -> bool:
            return any(_clean(f.get(nm, "")) for nm in names)

        if not has("author", "editor", "organization"):
            errors.append("%s: missing author (or editor or organization)" % where)
        if not has("title"):
            errors.append("%s: missing title" % where)
        if not has("year"):
            errors.append("%s: missing year" % where)
        elif not re.fullmatch(r"(?:19|20)\d\d", _clean(f["year"])):
            errors.append("%s: year %r is not a four-digit year" % (where, f["year"]))
        need = {
            "article": ("journal",),
            "inproceedings": ("booktitle",),
            "incollection": ("booktitle", "publisher"),
            "book": ("publisher",),
            "phdthesis": ("school",),
            "mastersthesis": ("school",),
            "techreport": ("institution",),
        }.get(t, ())
        for nm in need:
            if not has(nm):
                errors.append("%s: @%s needs field %s" % (where, t, nm))
        if t == "misc" and not has("url", "eprint", "doi", "howpublished"):
            errors.append("%s: @misc needs one of url, eprint, doi, howpublished" % where)
        note = _clean(f.get("note", ""))
        if not note:
            errors.append("%s: missing note = {verified YYYY-MM-DD against URL}" % where)
        elif not NOTE_RE.search(note):
            errors.append("%s: note must contain 'verified YYYY-MM-DD against https://...' (found %r)" % (where, note[:80]))
        ym = re.search(r"(?:19|20)\d\d", k)
        if ym and has("year") and ym.group(0) != _clean(f["year"]):
            warns.append("%s: the year in the key (%s) differs from the year field (%s)" % (where, ym.group(0), _clean(f["year"])))
    return errors, warns


_FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.S | re.M)
_INLINE = re.compile(r"`[^`\n]*`")
_BRACKET = re.compile(r"(?<!\])\[([^\[\]\n]{1,400})\](?!\()")
_CITE = re.compile(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}")
_TOKEN = re.compile(r"^[a-z][a-z0-9]*$")


def cited_keys(md_text: str) -> set[str]:
    """Citation keys used in a markdown text (see the module docstring for what counts as a citation)."""
    t = _FENCE.sub("", md_text)
    t = _INLINE.sub("", t)
    out: set[str] = set()
    for m in _BRACKET.finditer(t):
        toks = [x.strip() for x in re.split(r"[;,]", m.group(1)) if x.strip()]
        if toks and all(_TOKEN.match(x) and KEY_RE.match(x) for x in toks):
            out.update(toks)
    for m in _CITE.finditer(t):
        out.update(x.strip() for x in m.group(1).split(",") if x.strip())
    return out


def check_files(bib_path: Path, md_paths: list[Path], strict_unused: bool = False) -> tuple[list[str], list[str], list[dict]]:
    text = bib_path.read_text(encoding="utf-8")
    try:
        entries = parse_bib(text)
    except BibError as ex:
        return ["%s: %s" % (bib_path.name, ex)], [], []
    errors, warns = check_entries(entries)
    have = {e["key"] for e in entries}
    used: set[str] = set()
    for p in md_paths:
        if not p.exists():
            errors.append("%s does not exist" % p)
            continue
        ks = cited_keys(p.read_text(encoding="utf-8"))
        used |= ks
        for k in sorted(ks - have):
            errors.append("%s cites [%s], which is not in %s" % (p.name, k, bib_path.name))
    unused = sorted(have - used)
    if md_paths and unused:
        msg = "%d .bib entries are cited by none of the markdown files: %s" % (len(unused), ", ".join(unused[:12]) + (" ..." if len(unused) > 12 else ""))
        (errors if strict_unused else warns).append(msg)
    return errors, warns, entries


VERIFICATION_STATUS = ("verified", "verified_with_differences", "not_verified")


def check_verification_table(entries: list[dict], csv_path: Path) -> list[str]:
    """The verification table (one row per .bib entry, plus one row per work that could not be verified) must agree with the .bib:
    same keys, a status that is allowed, the date of the entry's note, a non-empty evidence column for every entry, a non-empty
    `repository_issue` for `verified_with_differences`, a non-empty `missing` and no .bib entry for `not_verified`."""
    import csv

    if not csv_path.exists():
        return ["%s does not exist" % csv_path]
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8", newline="")))
    errors: list[str] = []
    seen: set[str] = set()
    bib = {e["key"]: e for e in entries}
    for r in rows:
        k = r.get("key", "")
        if k in seen:
            errors.append("verification table: key %s occurs twice" % k)
        seen.add(k)
        st = r.get("status", "")
        if st not in VERIFICATION_STATUS:
            errors.append("verification table: %s has status %r (allowed: %s)" % (k, st, ", ".join(VERIFICATION_STATUS)))
        if st == "not_verified":
            if k in bib:
                errors.append("verification table: %s is not_verified but is in the .bib" % k)
            if r.get("in_bib") != "no" or not r.get("missing", "").strip():
                errors.append("verification table: %s is not_verified and needs in_bib=no and a non-empty `missing`" % k)
            continue
        if k not in bib:
            errors.append("verification table: %s (%s) is not in the .bib" % (k, st))
            continue
        if r.get("in_bib") != "yes":
            errors.append("verification table: %s is in the .bib but in_bib=%r" % (k, r.get("in_bib")))
        if not r.get("evidence", "").strip():
            errors.append("verification table: %s has no evidence route" % k)
        if st == "verified_with_differences" and not r.get("repository_issue", "").strip():
            errors.append("verification table: %s is verified_with_differences without a repository_issue" % k)
        m = NOTE_RE.search(_clean(bib[k]["fields"].get("note", "")))
        d = re.search(r"verified\s+(\d{4}-\d{2}-\d{2})", m.group(0)) if m else None
        if d and d.group(1) != r.get("verified_date", ""):
            errors.append("verification table: %s has date %s, the .bib note says %s" % (k, r.get("verified_date"), d.group(1)))
    for k in sorted(set(bib) - seen):
        errors.append("verification table: .bib entry %s has no row" % k)
    return errors


def _norm(s: str) -> str:
    """Title comparison form: letters and digits only, case ignored.  Registry text is HTML-unescaped ('&amp;'), accents are folded
    ('a with acute' and the LaTeX form {\\'a} both give 'a') and the trademark sign gives 'tm' (as does the LaTeX \\texttrademark)."""
    s = html.unescape(s).replace("\\texttrademark", "TM")
    s = re.sub(r"\\[a-zA-Z]+\s*", "", s)
    s = s.replace("{", "").replace("}", "")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def online_check(entries: list[dict]) -> list[str]:
    """Compare titles with the arXiv and Crossref registries (network). Returns error strings."""
    errors: list[str] = []
    ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}

    def get(url: str) -> bytes | None:
        for attempt in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=60) as r:
                    return r.read()
            except urllib.error.HTTPError as ex:
                if ex.code in (429, 503):
                    time.sleep(15 * (attempt + 1))
                    continue
                if ex.code == 404:
                    return None
                raise
        return None

    ax = {e["key"]: _clean(e["fields"]["eprint"]) for e in entries if _clean(e["fields"].get("eprint", "")) and _clean(e["fields"].get("archiveprefix", "arXiv")).lower() == "arxiv"}
    ids = sorted(set(ax.values()))
    titles: dict[str, str] = {}
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for k in range(0, len(ids), 30):
        batch = ids[k:k + 30]
        data = get("https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"id_list": ",".join(batch), "max_results": len(batch)}))
        time.sleep(3.6)
        if data is None:
            continue
        for ent in ET.fromstring(data).findall("a:entry", ns):
            m = re.search(r"arxiv\.org/abs/(.+?)(v\d+)?$", ent.find("a:id", ns).text)
            if m:
                titles[m.group(1)] = " ".join((ent.find("a:title", ns).text or "").split())
    for e in entries:
        key = e["key"]
        doi = _clean(e["fields"].get("doi", ""))
        if key in ax:
            reg = titles.get(re.sub(r"v\d+$", "", ax[key]))
            if reg is None:
                errors.append("%s: arXiv id %s not found on arXiv" % (key, ax[key]))
            elif not doi and _norm(reg) != _norm(e["fields"].get("title", "")):
                # an entry with a DOI cites the published version: its title may differ from the preprint's and is checked against Crossref below
                errors.append("%s: title differs from arXiv %s: %r" % (key, ax[key], reg))
        if doi:
            data = get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/()"))
            time.sleep(0.4)
            if data is None:
                continue  # DOI registered elsewhere (for example DataCite): not checkable here
            msg = json.loads(data)["message"]
            reg_title = " ".join((msg.get("title") or [""])[0].split())
            sub = " ".join((msg.get("subtitle") or [""])[0].split())
            have = _norm(e["fields"].get("title", ""))
            if _norm(reg_title) != have and _norm(reg_title + " " + sub) != have:
                errors.append("%s: title differs from Crossref %s: %r" % (key, doi, reg_title))
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bib", default="docs/writeup/references.bib")
    ap.add_argument("--md", action="append", default=None, help="markdown file whose citation keys are checked (repeatable); default docs/writeup/RELATED_WORK.md")
    ap.add_argument("--strict-unused", action="store_true")
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--verification", nargs="?", const="docs/writeup/tables/references_verification.csv", default=None,
                    help="also check the verification table against the .bib (default path docs/writeup/tables/references_verification.csv)")
    a = ap.parse_args(argv)
    bib = ROOT / a.bib
    mds = [ROOT / p for p in (a.md or ["docs/writeup/RELATED_WORK.md"])]
    errors, warns, entries = check_files(bib, mds, a.strict_unused)
    if a.verification and entries:
        errors += check_verification_table(entries, ROOT / a.verification)
    if a.online and not errors:
        errors += online_check(entries)
    for w in warns:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    kinds: dict[str, int] = {}
    for e in entries:
        kinds[e["type"]] = kinds.get(e["type"], 0) + 1
    print("%d entries (%s); %d errors, %d warnings" % (len(entries), ", ".join("%s %d" % kv for kv in sorted(kinds.items())), len(errors), len(warns)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
