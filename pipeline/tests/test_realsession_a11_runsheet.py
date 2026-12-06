"""The A11 block of docs/REAL_SESSION_RUN.md (operational text): the commands it prints are the files that were run in rehearsal (ii), every command block parses, the helper that runs a block after `env` works, the A9 block keeps
'on a CPU node' and points to the planner's two notes, and the figures of the A11 block are those of the committed result files."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
RUN = REPO / "docs/REAL_SESSION_RUN.md"
R = REPO / "results/realsession/a11_rehearsal"
SC = R / "scripts"
START = "**The silhouette arms and the SAM 3D arms, amendment A11"


def _block() -> str:
    text = RUN.read_text()
    i = text.index(START)
    return text[i: text.index("\n## 12.", i)]


def _fences(block: str) -> list[str]:
    return re.findall(r"```\n(.*?)\n```", block, re.S)


def _steps(text: str) -> list[tuple[str, str]]:
    return re.findall(r"#### STEP (\w+)\n(.*?)#### END \1\n", text, re.S)


def test_the_printed_commands_are_the_files_that_were_run():
    f = _fences(_block())
    assert len(f) == 3
    assert f[0] == (SC / "run_sheet_commands.sh").read_text().rstrip("\n")                                                     # the commands of rehearsal (ii), printed as they were run
    assert hashlib.sha256((SC / "run_sheet_commands.sh").read_bytes()).hexdigest() == (R / "rehearsal_ii/run_sheet_commands.sha256").read_text().strip()
    assert f[2] == (SC / "repair_attempt2_block.sh").read_text().rstrip("\n")                                                  # the repair of the first chain, as it was run
    assert "realsession_a11_passmarks" in f[1] and "--a9" in f[1]
    assert (R / "rehearsal_ii/run_sheet_commands.sha256").read_text().strip() in _block()


@pytest.mark.parametrize("name, ok", [("run_sheet_commands.sh", ["env", "plan", "deploy", "submit", "wait", "fetch", "table"]), ("local_fallback_v2.sh", None), ("repair_attempt2_block.sh", ["repair"])])
def test_every_block_of_every_command_file_parses_with_bash_n(tmp_path, name, ok):
    text = (SC / name).read_text()
    steps = _steps(text)
    if ok is not None:
        assert [n for n, _ in steps] == ok
    assert steps
    env = dict(_steps((SC / ("local_fallback_v2.sh" if name.startswith("local") else "run_sheet_commands.sh")).read_text())).get("env", "")
    for n, body in steps:
        p = tmp_path / f"{name}_{n}.sh"
        p.write_text(("" if n == "env" else env) + body)
        r = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True)
        assert r.returncode == 0, (name, n, r.stderr)
    assert subprocess.run(["bash", "-n", str(SC / "runstep.sh")]).returncode == 0


def test_runstep_runs_a_block_after_env_passes_the_status_on_and_refuses_a_missing_block(tmp_path):
    sheet = tmp_path / "sheet.sh"
    sheet.write_text("#### STEP env\nX=1\n#### END env\n#### STEP a\necho \"a sees X=$X\"\n#### END a\n#### STEP b\nfalse\necho not reached\n#### END b\n")
    run = lambda n, **kw: subprocess.run(["bash", str(SC / "runstep.sh"), n], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "SHEET": str(sheet), "TMPDIR": str(tmp_path), **kw})   # noqa: E731
    a, b, c = run("a"), run("b"), run("nothing")
    assert a.returncode == 0 and "a sees X=1" in a.stdout and "rc=0" in a.stdout
    assert b.returncode == 1 and "not reached" not in b.stdout and "rc=1" in b.stdout
    assert c.returncode == 64 and "no block named nothing" in c.stderr
    other = tmp_path / "blocks.sh"
    other.write_text("#### STEP z\necho \"z sees X=$X\"\n#### END z\n")
    z = run("z", BLOCKS=str(other))
    assert z.returncode == 0 and "z sees X=1" in z.stdout                                                                     # env from SHEET, the block from BLOCKS


def test_the_a9_block_keeps_cpu_node_and_points_to_the_two_planner_notes_and_the_fallback():
    text = RUN.read_text()
    i = text.index("A cell (one scan) is a run of the stage's own masks-first cell")
    a9 = text[i: text.index("\n", i)]
    assert "on a CPU node" in a9 and "15:03" in a9 and "16:33" in a9 and "tested fallback" in a9


def test_the_a11_block_names_the_notes_the_fallback_files_and_its_figures_are_those_of_the_result_files():
    block = _block()
    assert "15:03" in block and "16:33" in block and "tested fallback" in block and "local_fallback_v2.sh" in block and "DONE` does not mean complete" in block
    assert (SC / "local_fallback_v2.sh").is_file()
    j = json.loads((R / "rehearsal_ii/projection.json").read_text())
    g, P, c0, c1, sz = j["gpu"], j["projection"], j["cells"][0], j["cells"][1], j["sizes"]
    for needle in (f"{g['wall_s']} s for {g['views']} views = {g['gpu_hours']:.4f} GPU-hours", f"{P['gpu_h']:.2f} GPU-hours", f"{c0['elapsed_s']:.0f} s and {c0['max_rss_kb'] / 1024 ** 2:.2f} GiB", f"{c1['elapsed_s']:.0f} s and {c1['max_rss_kb'] / 1024 ** 2:.2f} GiB",
                   f"{sz['meshes']} meshes of the rehearsal: {sz['mesh_total_b'] / 1e6:.0f} MB", f"{P['units']['views_gb']:.1f} GB of views", f"{P['units']['meshes_gb']:.1f} GB of meshes"):
        assert needle in block, needle
