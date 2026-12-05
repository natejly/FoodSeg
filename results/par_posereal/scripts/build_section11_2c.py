"""Stage 2c: build section 11 of docs/POSE_REALISTIC.md from a template, copying every table VERBATIM from the generated files under results/par_posereal/.

    python -I build_section11_2c.py TEMPLATE.md REPO_ROOT OUT.md

Template lines starting with `@@` are directives (all paths are relative to REPO_ROOT, fields separated by ` :: `):
    @@TABLE <file> :: <heading prefix> [:: n]          the n-th (default 1) markdown table after the first line that starts with the heading prefix
    @@ROWS  <file> :: <heading prefix> :: a,b,c        header, separator and the rows of the first table after that heading whose first cell (up to ' (=') is a, b or c
    @@LINES <file> :: <heading prefix> :: <start>      the lines after that heading (up to the next heading) that start with <start>
    @@TEXT  <file> :: <heading prefix> :: <start>      like @@LINES but the whole paragraph (consecutive non-empty lines) that starts with <start>
    @@FILE  <file>                                     the whole file, verbatim (a file without headings, e.g. match_check.md)
    @@FILE_TAIL <file> :: <start>                      the lines of a heading-less file from the first line starting with <start> to its end, verbatim, indented by 4 spaces (a literal block)
Every directive emits one caption line (`Copied from <file>, section "<heading>".`), a blank line, the block, a blank line.  Every other template line is copied as written (the prose of the section).
"""
import sys
from pathlib import Path


def find_heading(lines: list, prefix: str) -> int:
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            return i
    raise SystemExit(f"heading not found: {prefix!r}")


def tables_after(lines: list, i: int) -> list:
    """Consecutive '|' blocks after line i, stopping at the next heading of the same or a higher level than the one at i."""
    level = len(lines[i]) - len(lines[i].lstrip("#"))
    out, cur = [], []
    for ln in lines[i + 1:]:
        if ln.startswith("#") and (len(ln) - len(ln.lstrip("#"))) <= level:
            break
        if ln.startswith("|"):
            cur.append(ln)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def section_lines(lines: list, i: int) -> list:
    level = len(lines[i]) - len(lines[i].lstrip("#"))
    out = []
    for ln in lines[i + 1:]:
        if ln.startswith("#") and (len(ln) - len(ln.lstrip("#"))) <= level:
            break
        out.append(ln)
    return out


def main() -> int:
    tpl, root, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    cache: dict = {}
    last: tuple = ()
    res = []
    for raw in tpl.read_text().splitlines():
        if not raw.startswith("@@"):
            res.append(raw)
            if raw.startswith("#"):                          # a blank line after every heading (duplicates are collapsed below)
                res.append("")
            continue
        kind, rest = raw[2:].split(" ", 1)
        f = [x.strip() for x in rest.split(" :: ")]
        rel = f[0]
        lines = cache.setdefault(rel, (root / rel).read_text().splitlines())
        if kind == "FILE":                                   # a whole file without headings (match_check.md)
            res += [f"*Copied from `{rel}` (the whole file).*", ""] + list(lines) + [""]
            continue
        if kind == "FILE_TAIL":                              # the lines of a heading-less file from the first line that starts with <start> to the end
            start = f[1]
            j = next((k for k, ln in enumerate(lines) if ln.startswith(start)), None)
            if j is None:
                raise SystemExit(f"no line starting with {start!r} in {rel}")
            res += [f"*Copied from `{rel}` (the last lines, from the line starting \"{start[:40]}\").*", ""] + ["    " + ln for ln in lines[j:]] + [""]
            continue
        head = f[1]
        i = find_heading(lines, head)
        caption = f'*Copied from `{rel}`, section "{lines[i].lstrip("# ").strip()}".*'
        if kind in ("LINES", "TEXT") and last == (rel, i):                     # the same section as the directive before: no second caption
            caption = None
        last = (rel, i)
        if kind == "TABLE":
            n = int(f[2]) if len(f) > 2 else 1
            block = tables_after(lines, i)[n - 1]
        elif kind == "ROWS":
            names = set(f[2].split(","))
            tab = tables_after(lines, i)[0]
            keep = [ln for ln in tab[2:] if ln.strip("|").split("|")[0].strip().split(" (=")[0] in names]
            if not keep:
                raise SystemExit(f"no row of {names} in the table after {head!r} of {rel}")
            block = tab[:2] + keep
            caption = caption[:-2] + f'; rows {f[2].replace(",", ", ")} only (robustness: replicates and the rotation-scale variants next to C0 and RF).*'
        elif kind == "LINES":
            block = [ln for ln in section_lines(lines, i) if ln.startswith(f[2])]
            if not block:
                raise SystemExit(f"no line starting with {f[2]!r} after {head!r} of {rel}")
        elif kind == "TEXT":
            sec = section_lines(lines, i)
            j = next((k for k, ln in enumerate(sec) if ln.startswith(f[2])), None)
            if j is None:
                raise SystemExit(f"no paragraph starting with {f[2]!r} after {head!r} of {rel}")
            block = []
            while j < len(sec) and sec[j].strip():
                block.append(sec[j])
                j += 1
        else:
            raise SystemExit(f"unknown directive {kind}")
        res += ([caption, ""] if caption else []) + block + [""]
    kept: list = []
    for ln in res:                                           # one blank line at most between two lines
        if ln.strip() or (kept and kept[-1].strip()):
            kept.append(ln)
    while kept and not kept[-1].strip():
        kept.pop()
    res = kept
    out.write_text("\n".join(res) + "\n")
    print(f"wrote {out} ({len(res)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
