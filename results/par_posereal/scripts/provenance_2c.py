"""Stage 2c: provenance check of section 11 of docs/POSE_REALISTIC.md ("no number typed from memory").

    python -I provenance_2c.py DOC.md REPO_ROOT

Looks at the text from the line `## 11. Results` to the end of DOC.md and checks
  (1) every table line (starts with '|') is, character for character, a line of one of the generated files results/par_posereal/*.md, *.txt, tier23_rows/*.txt, tier1_rows/*.txt;
  (2) every number token of the prose (all other lines, except the heading lines, the `Copied from` captions and fenced code) occurs, as the same string, in one of those files or in the text of
      docs/POSE_REALISTIC.md before section 11 (thresholds and declared values);
      a token that only matches without its sign is reported as SIGN-ONLY; a token found nowhere is reported as NOT FOUND.
Exit 0 when nothing is reported under (1) and no NOT FOUND under (2)."""
import re
import sys
from pathlib import Path

NUM = re.compile(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?(?![\w])")


def main() -> int:
    doc, root = Path(sys.argv[1]), Path(sys.argv[2])
    text = doc.read_text().splitlines()
    k = next(i for i, ln in enumerate(text) if ln.startswith("## 11. Results"))
    before, sec = "\n".join(text[:k]), text[k:]
    rp = root / "results/par_posereal"
    src_files = sorted(list(rp.glob("*.md")) + list(rp.glob("*.txt")) + list((rp / "tier23_rows").glob("*.txt")) + list((rp / "tier1_rows").glob("*.txt")))
    src_text = {p: p.read_text() for p in src_files}
    all_lines = set()
    for p in src_files:
        all_lines.update(src_text[p].splitlines())
    bad_tables = [ln for ln in sec if ln.startswith("|") and ln not in all_lines]
    haystack = "\n".join(src_text.values()) + "\n" + before
    toks = {m.group(0) for p in src_text.values() for m in NUM.finditer(p)} | {m.group(0) for m in NUM.finditer(before)}
    unsigned = {t.lstrip("+-") for t in toks}
    nf, so = [], []
    in_code = False
    for ln in sec:
        if ln.startswith("```"):
            in_code = not in_code
            continue
        if in_code or ln.startswith("|") or ln.startswith("#") or ln.startswith("*Copied from"):
            continue
        for m in NUM.finditer(ln):
            t = m.group(0)
            if t in toks or (t.startswith("+") and t[1:] in toks):
                continue
            if t.lstrip("+-") in unsigned:
                so.append((t, ln.strip()[:110]))
            else:
                nf.append((t, ln.strip()[:110]))
    print(f"table lines in section 11: {sum(1 for ln in sec if ln.startswith('|'))}; not a line of any generated file: {len(bad_tables)}")
    for ln in bad_tables[:10]:
        print("  TABLE LINE NOT FOUND:", ln[:150])
    print(f"prose number tokens not found anywhere: {len(nf)}; found only without the sign: {len(so)}")
    for t, ln in nf:
        print(f"  NOT FOUND {t!r} in: {ln}")
    for t, ln in so:
        print(f"  SIGN-ONLY {t!r} in: {ln}")
    return 1 if (bad_tables or nf) else 0


if __name__ == "__main__":
    raise SystemExit(main())
