"""Amendment A3 as REGISTERED in docs/REAL_SESSION_PREREG.md (track MAIN/a3, 2026-12-04): the gate of the one-command runner reads the real file.

The other real-session tests write their own small `### A3` sections; these use the registered text itself, so that an edit that breaks what the runner reads (the two `Primary ...:` lines, the
frame-handling line, a draft placeholder) turns a test red before it turns the session day red.  The runs are the real `scripts/real_session/run_session.sh` against the fake cluster of
`test_realsession_run_session.py` (no ssh, no Slurm, no GPU), with the registered pre-registration as its `--prereg`."""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_driver as D  # noqa: E402
from test_realsession_run_session import Fake, SCRIPT  # noqa: E402,F401

REPO = Path(__file__).resolve().parents[2]
PREREG = REPO / "docs" / "REAL_SESSION_PREREG.md"
A3_LINE = "A3 registered: primary pipeline = FROZEN1 (frozen pipeline, read on the guided scans), primary order = masks-first, frame handling N = all"


def a3_section(text: str) -> str:
    m = re.search(r"^### A3\b.*?(?=^#{2,3}\s)", text, re.S | re.M)
    assert m, "no ### A3 section"
    return m.group(0)


def test_the_gate_reads_the_registered_section():
    g = D.a3_gate(PREREG)
    assert g["registered"], g["message"]
    assert (g["primary_pipeline"], g["family"], g["mode"], g["primary_order"], g["frame_n"]) == ("FROZEN1", "frozen", "guided", "masks-first", "all")
    assert g["message"] == A3_LINE
    fh = D.frame_handling(g, "auto")
    assert fh["ok"] and fh["n"] is None and "N = all from the registered amendment A3" in fh["message"]
    assert not D.frame_handling(g, "96")["ok"]                                              # a different explicit N is refused against the registered clause
    assert D.frame_handling(g, "all")["ok"]


def test_the_registered_section_holds_what_the_planner_decided_and_no_draft_residue():
    sec = a3_section(PREREG.read_text())
    assert "<<" not in sec and "2026-12-DD" not in sec
    assert len(re.findall(r"Primary pipeline:?\*{0,2}\s*(?:FROZEN1|CAP|SEG|BASE)\b", sec)) == 1
    assert len(re.findall(r"Primary order:?\*{0,2}\s*(?:automatic|masks-first)\b", sec, re.I)) == 1
    for needle in ("sensitivity (A3)", "A departure from A1 point 6", "docs/FAMILY_M.md", "results/realsession/a3_basis/between_scan_sd.md", "Frame handling:** N = all",
                   "Three-volume readout", "forced space-carving", "plane-closing", "frozen and listed in a dated addendum", "No extra plates are part of this amendment"):
        assert needle in sec, needle
    # A1 and A2 are still there, unedited in their own sections, and the A3 section is the last one before section 9
    text = PREREG.read_text()
    assert text.index("### A1,") < text.index("### A2,") < text.index("### A3,") < text.index("## 9. Reproduce")


@pytest.mark.skipif(shutil.which("rsync") is None or not SCRIPT.exists(), reason="rsync or the script is not available")
def test_run_session_passes_the_a3_gate_with_the_registered_text_and_refuses_without_it(tmp_path):
    fake = Fake(tmp_path)
    fake.prereg.write_text(PREREG.read_text())
    p = fake.run("--no-wait", check=5)                                                      # A3 is registered, the A2 entries are not: the refusal is the A2 one, and A3 is reported as registered
    assert "WAITING FOR THE DECISION ENTRY" in p.stdout and A3_LINE in p.stdout and "frame handling: N = all from the registered amendment A3" in p.stdout
    assert fake.sbatch() == []
    fake.markers()                                                                          # the two A2 headings (written here by the test, never by the program)
    p = fake.run("--no-wait", check=0)
    assert A3_LINE in p.stdout and "submit the chain" in p.stdout and len(fake.sbatch()) > 0
    # the same run without the A3 section: exit 6
    text = PREREG.read_text()
    (tmp_path / "second").mkdir()
    fake2 = Fake(tmp_path / "second")
    fake2.markers()
    fake2.prereg.write_text(text.replace(a3_section(text), ""))
    p2 = fake2.run("--no-wait", check=6)
    assert "no `### A3` section" in p2.stdout and fake2.sbatch() == []
