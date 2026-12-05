"""pipeline/tools/confirm_results_doc.py, the family M and PAR parts (track MAIN/a3, step 0 of the A3 task, 2026-12-04).

The results document is GENERATED from files; these tests pin what the two newly wired parts do: section 6.5 and its echoes (7.2, 8, 10, 11) show the sealed family M numbers read from
`results/famm/sealed/famm_dev.json` (never typed), PAR's fragment is included unchanged and marked with its source and hash, the committed document is what the committed inputs generate, and
without the two inputs the text stays "pending" as it was."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "pipeline" / "tools" / "confirm_results_doc.py"
CONFIRM = REPO / "results" / "confirm"
FAMM_JSON = REPO / "results" / "famm" / "sealed" / "famm_dev.json"
STATE, PAR = CONFIRM / "famm_state.md", CONFIRM / "par_section.md"
DOC = REPO / "docs" / "CONFIRM_RESULTS.md"

pytestmark = pytest.mark.skipif(not (CONFIRM / "main" / "summary.json").exists() or not FAMM_JSON.exists() or not STATE.exists() or not PAR.exists(), reason="results/confirm or results/famm/sealed not present")


def generate(out: Path, *args: str, confirm: Path = CONFIRM, stamp: str = "2026-12-04 test") -> str:
    p = subprocess.run([sys.executable, "-I", str(TOOL), "--confirm", str(confirm), "--out", str(out), "--stamp", stamp, *args], capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stderr[-800:]
    return out.read_text()


def section(text: str, heading: str) -> str:
    i = text.index(heading)
    j = text.find("\n## ", i + 1)
    k = text.find("\n### ", i + 1)
    ends = [x for x in (j, k) if x > 0]
    return text[i:min(ends)] if ends else text[i:]


def test_the_sealed_family_m_numbers_are_read_from_the_scorers_json(tmp_path):
    F = json.loads(FAMM_JSON.read_text())
    text = generate(tmp_path / "d.md", "--famm-state", str(STATE), "--par-section", str(PAR))
    s65 = section(text, "### 6.5 Family M")
    assert s65.startswith("### 6.5 Family M (masks-first, B15): SENSITIVITY") and "pending" not in s65
    for arm in ("BASE", "CAP", "SEG", "FROZEN1"):
        row = next(ln for ln in s65.splitlines() if ln.startswith(f"| {arm} ("))
        a, m, pr = F["absolute"][arm]["median_ape"], F["absolute"][arm + "_M"]["median_ape"], F["paired_m_minus_auto"][arm]["median_ape"]
        assert f"{a[0]:.1f} [{a[1]:.1f}, {a[2]:.1f}]" in row and f"{m[0]:.1f} [{m[1]:.1f}, {m[2]:.1f}]" in row
        assert f"{pr['point']:+.1f} [{pr['lo']:+.1f}, {pr['hi']:+.1f}]" in row
        assert f"{F['decisions'][arm]['n_flip']} of 285 scenes" in row
    c1a, c1m = F["family_contrasts"]["automatic"]["C1"]["median_ape"], F["family_contrasts"]["M"]["C1"]["median_ape"]
    assert f"{c1a['point']:+.1f} [{c1a['lo']:+.1f}, {c1a['hi']:+.1f}]" in s65 and f"{c1m['point']:+.1f} [{c1m['lo']:+.1f}, {c1m['hi']:+.1f}]" in s65
    assert "none of the 24 paired intervals" in s65 and "SENSITIVITY (B15): exploratory, unadjusted, no label" in s65
    # the echoes: sections 7.2, 8, 10 and the B14 / threat 23 row of 11 no longer say pending
    assert "(its result: section 6.5)" in text and "ran once on the sealed set after the primary (section 6.5)" in text
    assert "* Family M on the sealed set (B15): done, section 6.5" in text
    row23 = next(ln for ln in text.splitlines() if ln.startswith("| 23 automatic order vs masks-first (B14)"))
    assert "SENSITIVITY, no label (section 6.5)" in row23 and "pending" not in row23


def test_pars_fragment_is_included_unchanged_with_its_source_and_hash(tmp_path):
    text = generate(tmp_path / "d.md", "--famm-state", str(STATE), "--par-section", str(PAR))
    frag = PAR.read_text().strip()
    assert frag in text
    assert hashlib.sha256(PAR.read_bytes()).hexdigest() in text and "commit `912a268a`" in text
    assert "PAR blind second scorer on the sealed rows with each alternative switch: done, see section 9" in text
    assert "is PENDING" not in text                                         # the default text of section 9 is replaced


def test_without_the_two_inputs_the_family_m_and_par_parts_stay_pending(tmp_path):
    # a --confirm folder with no sibling famm/sealed (a symlink in a temporary folder) and no flags: the document as it was before the two parts were wired
    (tmp_path / "c").mkdir()
    link = tmp_path / "c" / "confirm"
    link.symlink_to(CONFIRM)
    text = generate(tmp_path / "d.md", confirm=link)
    assert "### 6.5 Family M (masks-first, B15): pending" in text
    assert "| 23 automatic order vs masks-first (B14) | family M | pending (section 6.5) |" in text
    assert "The comparison with PAR's alternative switches on the sealed rows is PENDING" in text
    assert "* PAR blind second scorer on the sealed rows with each alternative switch: see section 9." in text
    # the flag alone, without the scorer's JSON next to the confirm folder, keeps the pending text too (a number is never typed in)
    text2 = generate(tmp_path / "d2.md", "--famm-state", str(STATE), confirm=link)
    assert "### 6.5 Family M (masks-first, B15): pending" in text2


def test_the_committed_document_is_what_the_committed_inputs_generate(tmp_path):
    committed = DOC.read_text()
    stamp = re.search(r"^Status: written (.*?) by track MAIN/results", committed, re.M).group(1)
    regenerated = generate(tmp_path / "d.md", "--famm-state", str(STATE), "--par-section", str(PAR), stamp=stamp)
    assert regenerated == committed, "docs/CONFIRM_RESULTS.md is generated: regenerate it (command in its section 13), never edit it by hand"
