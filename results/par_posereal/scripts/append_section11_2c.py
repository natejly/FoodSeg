"""Stage 2c: append section 11 (built by build_section11_2c.py) to the end of the document, after the last amendment, without touching any earlier byte.
    python -I append_section11_2c.py DOC.md SECTION.md OUT.md
OUT may be DOC (in place) or another path (a candidate).  Refuses when DOC already has a section 11.  The earlier text is kept byte for byte (checked)."""
import sys
from pathlib import Path

doc, sec, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
old = doc.read_text()
if "\n## 11. Results" in old or old.startswith("## 11. Results"):
    raise SystemExit("DOC already contains a section 11")
text = sec.read_text()
if not text.startswith("## 11. Results"):
    raise SystemExit("SECTION does not start with the section 11 heading")
head = old if old.endswith("\n") else old + "\n"
new = head + "\n" + text
assert new.startswith(old), "earlier text changed"
out.write_text(new)
print(f"wrote {out}: earlier text {len(old)} bytes kept, section 11 {len(text)} bytes appended")
