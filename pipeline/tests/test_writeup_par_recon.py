"""Tests of pipeline/tools/writeup_par_recon.py and of docs/writeup/par_reconstruction.md (the reconstruction chapter of the kit).

What is checked:
  * `--check` passes on the committed markdown file, table files, figure-data files and chart files;
  * changing ONE number in a generated block of a copy of the markdown file makes `--check` fail, and so does changing one
    number in a copy of a source result file (the generated tables then differ from the committed ones), and so does a
    missing marker;
  * `--verify-sources`: every numeric cell with an interval of the generated tables is printed verbatim in a source table;
  * the number check of the prose: every number of the prose outside the generated blocks is found, as printed, in a file of
    the Sources list;
  * the rules of the kit: an internal label appears at most once, no session or clock-time narration, every path named in the
    prose exists, every file of the Sources list has a commit;
  * the tex tables are booktabs; the charts can be drawn (skipped when matplotlib is not importable) at 300 dpi.
Only the standard library is needed for the script's tables and checks; no result file of the track is changed.
"""
from __future__ import annotations

import importlib.util
import re
import shutil
import struct
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
SCRIPT = REPO / "pipeline" / "tools" / "writeup_par_recon.py"
MD = REPO / "docs" / "writeup" / "par_reconstruction.md"

spec = importlib.util.spec_from_file_location("writeup_par_recon", SCRIPT)
W = importlib.util.module_from_spec(spec)
sys.modules["writeup_par_recon"] = W
spec.loader.exec_module(W)

BLOCK_RE = re.compile(r"<!-- BEGIN GENERATED par:(\w+) -->.*?<!-- END GENERATED par:\1 -->", re.S)


def prose_of(md: str) -> str:
    """The markdown text without the generated blocks."""
    return BLOCK_RE.sub(" ", md)


def sources_listed(md: str) -> list[tuple[str, str]]:
    block = W.extract_block(md, "recon_sources")
    assert block, "the Sources block is missing"
    out = re.findall(r"^- `([^`]+)` \(commit `([^`]+)`\)$", block, flags=re.M)
    assert out, "the Sources block lists no file"
    return out


# ------------------------------------------------------------------------------------------------------------ the check
def test_check_passes_on_the_committed_files(capsys):
    assert W.main(["--check"]) == 0
    assert "check: ok" in capsys.readouterr().out


def test_check_fails_when_a_number_of_a_generated_block_changes(tmp_path):
    md = MD.read_text(encoding="utf-8")
    good = tmp_path / "good.md"
    good.write_text(md, encoding="utf-8")
    assert W.main(["--check", "--md", str(good)]) == 0
    needle = "10.5 [6.2, 14.5]"
    block = W.extract_block(md, "recon_ladder")
    assert needle in block
    bad = tmp_path / "bad.md"
    bad.write_text(md.replace(block, block.replace(needle, "10.6 [6.2, 14.5]", 1), 1), encoding="utf-8")
    assert W.main(["--check", "--md", str(bad)]) == 1


def test_check_fails_when_a_marker_is_missing(tmp_path):
    md = MD.read_text(encoding="utf-8")
    bad = tmp_path / "nomarker.md"
    bad.write_text(md.replace(W.marker("recon_layers", "END"), "", 1), encoding="utf-8")
    assert W.main(["--check", "--md", str(bad)]) == 1


def test_check_fails_when_a_source_number_changes(tmp_path):
    S, tabs, figs = W.build_all(REPO)
    root = tmp_path / "src"
    for rel in S.used + W.PRINTED:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dst)
    assert W.main(["--check", "--src-root", str(root)]) == 0          # the copy itself is faithful
    p = root / W.R3
    lines = p.read_text(encoding="utf-8").split("\n")
    i = next(i for i, ln in enumerate(lines) if ln.startswith("score,C1,P_rho,score_pct,,"))
    f = lines[i].split(",")
    f[5] = "11.478375991050424"                                         # the score 10.478... of the primary method becomes 11.5
    lines[i] = ",".join(f)
    p.write_text("\n".join(lines), encoding="utf-8")
    assert W.main(["--check", "--src-root", str(root)]) == 1


def test_verify_sources_passes(capsys):
    assert W.main(["--verify-sources"]) == 0
    assert "verify-sources: ok" in capsys.readouterr().out


def test_every_block_of_the_markdown_file_is_generated_and_unique():
    md = MD.read_text(encoding="utf-8")
    S, tabs, figs = W.build_all(REPO)
    names = list(W.blocks_of(tabs, S))
    found = re.findall(r"<!-- BEGIN GENERATED par:(\w+) -->", md)
    assert sorted(found) == sorted(names)
    assert len(found) == len(set(found))
    # the tables are numbered in the order of the file
    assert found[:-1] == [f"recon_{t.name}" for t in tabs]


# ------------------------------------------------------------------------------------------------------------ the prose
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")


def prose_numbers(md: str) -> list[str]:
    t = prose_of(md)
    t = re.sub(r"`[^`]*`", " ", t)                              # code spans: names, paths, labels
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)                 # images
    t = re.sub(r"\b[Ss]tage[ -]\d[a-z]?\b", " ", t)             # the names of the stages
    return NUM.findall(t)


def test_every_number_of_the_prose_is_in_a_source_file():
    md = MD.read_text(encoding="utf-8")
    corpus = "\n".join((REPO / p).read_text(encoding="utf-8") for p, _ in sources_listed(md))
    missing = sorted({n for n in prose_numbers(md) if not re.search(r"(?<![\w.])" + re.escape(n) + r"(?![\w])", corpus)})
    assert not missing, f"numbers of the prose that no source file prints: {missing}"


def test_every_interval_of_the_prose_is_printed_verbatim():
    md = MD.read_text(encoding="utf-8")
    corpus = "\n".join((REPO / p).read_text(encoding="utf-8") for p, _ in sources_listed(md))
    t = re.sub(r"`[^`]*`", " ", prose_of(md))
    found = re.findall(r"-?\d+\.\d+ \[-?\d+\.\d+, -?\d+\.\d+\]", t)
    assert len(found) >= 20
    missing = sorted({f for f in found if f not in corpus})
    assert not missing, f"intervals of the prose that no source prints verbatim: {missing}"


def test_headline_sentences_agree_with_the_data():
    """The key sentences of the prose are rebuilt from the result files and must occur word for word."""
    prose = " ".join(prose_of(MD.read_text(encoding="utf-8")).split())
    S = W.Src(REPO)
    C = W.Cells(S.rows(W.R3))
    K = W.Cells(S.rows(W.CAT))
    s = lambda X, ctx, arm: W.fx(X.num("score", ctx, arm, "score_pct")[0])
    d = lambda X, ctx, arm, ref: W.fci(*X.num("paired", ctx, arm, "score_difference_points", "", ref))
    want = [
        f"{s(C, 'C1', 'ref:S_ext')} for extent matching and {s(C, 'C1', 'ref:S_fuse')} for fusion, against "
        f"{s(C, 'C1', 'ref:plane')} for plane closing and {s(C, 'C1', 'ref:BL')} for the blend",
        f"the ceiling with the item's true fullness ratio scores {C.score('C1', 'PO_rho')} at shipped poses and "
        f"{C.score('C3', 'PO_rho')} at true poses with clean depth",
        f"The primary method scores {C.score('C1', 'P_rho')}, above plane closing's {s(C, 'C1', 'ref:plane')} although the paired "
        f"difference ({d(C, 'C1', 'P_rho', 'ref:plane')}) is not resolved",
        f"it is {d(C, 'C1', 'P_rho', 'PO_rho')} worse than the ceiling",
        f"({d(C, 'C1', 'P_rho', 'P_envk')}, no difference)",
        f"scores {C.score('C1', 'P_ext')}, not resolvably different from the midterm's own {s(C, 'C1', 'ref:S_ext')} "
        f"({d(C, 'C1', 'P_ext', 'ref:S_ext')})",
        f"it is {C.score('C3', 'P_envk')} at true poses with clean depth, where the envelope is exact and plane closing scores "
        f"{s(C, 'C3', 'ref:plane')}",
        f"the primary method scores {C.score('C2', 'P_rho')} with them, against plane closing's {s(C, 'C2', 'ref:plane')}, and the "
        f"ceiling {C.score('C2', 'PO_rho')}",
        f"The base method scores {K.score('C1', 'P_rhoc')} with true masks and {K.score('C2', 'P_rhoc')} with the pipeline's masks",
        f"({s(C, 'C1', 'P_rho')} with true masks, {s(C, 'C2', 'P_rho')} with the pipeline's masks)",
        f"({s(C, 'C1', 'PF0')} to {s(C, 'C1', 'PF1')})",
        f"score {C.score('C1', 'PF_lev')}: the deficit",
    ]
    for w in want:
        assert w in prose, f"sentence not found in the prose: {w}"
    # stage 1 and stage 2a numbers, from their own result files
    r1 = {r["config"]: r for r in S.rows(W.R1) if (r["table"], r["capture"], r["masks"], r["rung"], r["set"], r["pop"]) in
          {("REF", "T0", "gt", "B", "all46", "all"), ("QB", "T0", "gt", "B", "all46", "all"), ("QC", "T0", "gt", "B", "all46", "all")}}
    sc = lambda cfg: W.fci(float(r1[cfg]["score"]), float(r1[cfg]["score_lo"]), float(r1[cfg]["score_hi"]))
    for w in [f"scores {sc('ref:O_ext')}, as badly as SAM 3D's meshes ({W.fx(float(r1['ref:S_ext']['score']))})",
              f"oracle scores {sc('ref:SAM|aligned')} with one scale and {sc('ref:SAM8|aligned')} with a vertical stretch added",
              f"scores {sc('ELW|cal')}, not below plane closing",
              f"improves from {W.fx(float(r1['ref:S_ext']['score']))} to {sc('S_ext[Eh_c|raw]')}"]:
        assert w in prose, f"sentence not found in the prose: {w}"
    J = S.json(W.R2A)["groups"]
    g = lambda grp, m: W.fx(J[grp][m]["med"], 2, keep=True)
    for w in [f"the deficit is {g('NP ip gt', 'deficit_mm')} mm", f"it is {g('B ip gt', 'deficit_mm')} mm with the iPhone model and "
              f"{g('B v3b gt', 'deficit_mm')} mm with the second sensor model", f"({g('NP ip gt', 'T2_mm')} mm)"]:
        assert w in prose, f"sentence not found in the prose: {w}"


LABELS = ["S_ext", "S_fuse", "P_env", "P_envk", "P_rho0", "P_rho", "PO_rho", "P_ext", "P_ext3", "PB075", "PF0", "PF1", "PF_med",
          "PF_maj", "PF_lev", "P_rho_f", "P_rhoc", "P_rhoc_d", "PBc075", "C1", "C2", "C3", "iphone_v2", "lidar_v3b", "rung B",
          "rung NP", "pair a", "pair b", "pair c", "pair d", "NP"]


def test_each_internal_label_appears_at_most_once():
    md = MD.read_text(encoding="utf-8")
    for lab in LABELS:
        n = len(re.findall(r"(?<![\w])" + re.escape(lab) + r"(?![\w])", md))
        assert n <= 1, f"internal label {lab} appears {n} times"


def test_no_session_narration_and_no_clock_times():
    md = MD.read_text(encoding="utf-8")
    for w in ["planner", "worker", "agent", "MAIN", "session", "CST", "Co-Authored", "Generated with"]:
        assert not re.search(r"(?<![\w])" + w + r"(?![\w])", md), f"narration word {w}"
    assert not re.search(r"\b\d{1,2}:\d{2}\b", md), "a clock time"


def test_every_path_named_in_the_prose_exists():
    md = prose_of(MD.read_text(encoding="utf-8"))
    skip = ("docs/writeup/tables/par_recon_", "docs/writeup/figures/par_recon_")
    for tok in re.findall(r"`([A-Za-z0-9_./-]+/[A-Za-z0-9_./-]+)`", md):
        if tok.startswith(skip) or "<" in tok or tok.endswith("/") or "." not in tok.split("/")[-1]:
            continue
        assert (REPO / tok).exists(), f"{tok} does not exist"
    for img in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", md):
        assert (MD.parent / img).exists(), f"{img} does not exist"


def test_sources_have_commits_and_exist():
    md = MD.read_text(encoding="utf-8")
    for path, commit in sources_listed(md):
        assert (REPO / path).exists(), path
        assert commit == W.commit_of(path) and commit != "not committed", (path, commit)


def test_the_tables_name_sources_and_labels():
    S, tabs, figs = W.build_all(REPO)
    for t in tabs:
        assert t.label in (W.LABEL_DEV, W.LABEL_EXP)
        assert t.sources and all((REPO / s).exists() for s in t.sources)
        assert "Evidence label" in t.md_block() and "commit `" in t.md_block()
        # a generated table carries no internal label (the csv column source_label does)
        blk = t.md_block()
        for lab in ("P_rho", "PO_rho", "P_envk", "PF_lev", "S_ext", "S_fuse"):
            assert not re.search(r"(?<![\w])" + lab + r"(?![\w])", blk), (t.name, lab)


def test_tex_tables_are_booktabs():
    for p in sorted((REPO / "docs" / "writeup" / "tables").glob("par_recon_*.tex")):
        s = p.read_text(encoding="utf-8")
        assert "\\toprule" in s and "\\midrule" in s and "\\bottomrule" in s and "\\begin{tabular}" in s, p.name
    assert len(list((REPO / "docs" / "writeup" / "tables").glob("par_recon_*.tex"))) == len(W.BUILDERS)


# ------------------------------------------------------------------------------------------------------------ the charts
def test_charts_can_be_drawn_at_300_dpi(tmp_path):
    pytest.importorskip("matplotlib")
    S, tabs, figs = W.build_all(REPO)
    W.draw_charts(figs, tmp_path)
    for n in W.CHART_NAMES:
        pdf = tmp_path / W.FIG_REL / f"{W.PFX}{n}.pdf"
        png = tmp_path / W.FIG_REL / f"{W.PFX}{n}.png"
        assert pdf.read_bytes()[:5] == b"%PDF-", n
        head = png.read_bytes()[:24]
        assert head[:8] == b"\x89PNG\r\n\x1a\n", n
        width, height = struct.unpack(">II", head[16:24])
        assert width >= 1800 and height >= 1000, (n, width, height)
    ladder = (tmp_path / W.FIG_REL / f"{W.PFX}ladder.png").read_bytes()[:24]
    assert struct.unpack(">I", ladder[16:20])[0] == 2160            # 7.2 inches at 300 dpi
