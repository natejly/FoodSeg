"""Tests of tools.writeup_results_other, the generator of the headline tables of docs/writeup/RESULTS_SEG_NAME_KCAL.md.

Three kinds of test:
  * the tables on disk and the marked blocks of the document equal a fresh rendering from the committed result files (the test of the convention
    "a marked block that a tool rewrites and a test compares");
  * each table is read against a SECOND source of the same numbers, printed by another tool (the scorer's own markdown, the published document, the
    study's selection record), so that a wrong key or column in the generator would be caught;
  * deliberate defects (a changed source number, a changed cell of a block, a missing block, a missing file) are reported by `check`.
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tools import writeup_results_other as W

ROOT = W.repo_root()


# ------------------------------------------------------------------------------------------------------------------------ helpers

@pytest.fixture(scope="module")
def rendered():
    return W.render_all(ROOT)


def table(rendered, name):
    return next(t for t in rendered["tables"] if t.name == name)


def md_rows(text: str, heading_re: str) -> list[list[str]]:
    """Cells of the data rows of the first markdown table after the first line that matches heading_re."""
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if re.search(heading_re, ln))
    j = next(k for k in range(i, len(lines)) if lines[k].startswith("|"))
    out = []
    for ln in lines[j + 2:]:
        if not ln.startswith("|"):
            break
        out.append([c.strip() for c in ln.strip().strip("|").split("|")])
    return out


def unsigned(s: str) -> str:
    return s.replace("+", "")


# ------------------------------------------------------------------------------------------------------------------------ unit tests

def test_fnum_rounds_zero_without_a_sign_and_puts_plus_on_positive_values():
    assert W.fnum(0.04, 1, True) == "0.0" and W.fnum(-0.04, 1, True) == "0.0"
    assert W.fnum(3.14159, 2) == "3.14" and W.fnum(3.14159, 2, True) == "+3.14" and W.fnum(-3.14159, 2, True) == "-3.14"
    assert W.fnum(None) == "n/a" and W.fnum("") == "n/a"


def test_interval_display_and_csv_columns():
    col = W.Col("x", "x", "ci", 1, True)
    assert W.display(col, (19.64, -17.8, 21.84)) == "+19.6 [-17.8, +21.8]"
    t = W.Table("t", "title", [W.Col("a", "a"), col, W.Col("n", "n", "int")], [{"a": "u", "x": (1.5, 1.0, 2.0), "n": 3}, {"a": "v", "x": None, "n": 4}])
    assert W.render_csv(t).splitlines() == ["a,x,x_lo,x_hi,n", "u,1.5,1.0,2.0,3", "v,,,,4"]


def test_md_and_tex_rendering_escape_what_they_must():
    t = W.Table("t", "a title", [W.Col("a", "set | band"), W.Col("v", "error %", "num", 1, True)], [{"a": "x_y & >=80", "v": -2.0}, {"a": "<10", "v": 3.0}])
    md = W.render_md_table(t)
    assert md.splitlines()[0] == "| set \\| band | error % |"
    tex = W.render_tex(t, {})
    assert r"x\_y \& $\geq$80 & $-$2.0" in tex and r"$<$10 & +3.0" in tex
    assert "\\toprule" in tex and "\\midrule" in tex and "\\bottomrule" in tex and tex.count("\\\\") == 3


def test_put_block_replaces_only_the_block_and_get_block_reads_it_back():
    doc = "# T\ntext 12.5\n<!-- block: a -->\nold\n<!-- end: a -->\nmiddle\n<!-- block: b -->\n<!-- end: b -->\nend\n"
    new = W.put_block(doc, "a", "NEW LINE 1\nNEW LINE 2")
    assert W.get_block(new, "a") == "NEW LINE 1\nNEW LINE 2"
    assert new.startswith("# T\ntext 12.5\n") and "middle" in new and new.endswith("end\n") and W.get_block(new, "b") == ""
    new2 = W.put_block(new, "b", "B")
    assert W.get_block(new2, "b") == "B" and W.get_block(new2, "a") == "NEW LINE 1\nNEW LINE 2"
    assert W.put_block(new2, "a", "NEW LINE 1\nNEW LINE 2") == new2                      # writing the same text again changes nothing
    with pytest.raises(KeyError):
        W.put_block(doc, "zz", "x")


def test_commit_hashes_are_masked_for_the_comparison_only():
    a = "files: `r/x.csv` (commit 1234abcd); `r/y.json` (commit ?)"
    assert W.mask_commits(a) == "files: `r/x.csv` (commit H); `r/y.json` (commit H)"
    assert W.mask_commits("a number 12.5 (commit not-a-hash)") == "a number 12.5 (commit not-a-hash)"


# ------------------------------------------------------------------------------------------------------------------------ the convention

def test_tables_on_disk_equal_a_fresh_rendering(rendered):
    for rel, text in rendered["files"].items():
        p = ROOT / rel
        assert p.is_file(), f"{rel} is missing: run `python3 pipeline/tools/writeup_results_other.py write`"
        assert W.mask_commits(p.read_text()) == W.mask_commits(text), f"{rel} differs from its rendering"


def test_blocks_of_the_document_equal_a_fresh_rendering(rendered):
    doc = (ROOT / W.DOC).read_text()
    for name, body in rendered["blocks"].items():
        cur = W.get_block(doc, name)
        assert cur is not None, f"block {name} is not in the document"
        assert W.mask_commits(cur.strip("\n")) == W.mask_commits(body), f"block {name} differs from its rendering"


def test_every_block_of_the_document_is_generated_and_every_generated_table_has_a_block(rendered):
    doc = (ROOT / W.DOC).read_text()
    in_doc = re.findall(r"<!--\s*block:\s*([\w.\-]+)\s*-->", doc)
    assert sorted(in_doc) == sorted(rendered["blocks"]), "a block of the document has no table, or a table has no block"
    assert len(in_doc) == len(set(in_doc))


def test_recorded_commits_are_the_last_commits_of_the_files_unless_the_file_is_unchanged_since(rendered):
    texts = (ROOT / W.DOC).read_text() + "".join((ROOT / rel).read_text() for rel in rendered["files"] if rel.endswith(".tex"))
    assert W.commit_problems(ROOT, rendered["tables"], texts) == []


def test_every_commit_named_in_the_document_is_right(rendered):
    text = (ROOT / W.DOC).read_text()
    assert len(W.DOC_COMMIT_RE.findall(text)) >= 25                 # the blocks and the Sources lines both carry them
    assert W.doc_commit_problems(ROOT, text) == []


def test_a_wrong_commit_in_the_document_is_caught():
    path = "docs/CONFIRM_RESULTS.md"
    first = subprocess.run(["git", "log", "--format=%h", "--", path], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert len(first) >= 2, "the test needs a file with two commits"
    assert W.doc_commit_problems(ROOT, f"`{path}` (commit {first[0]})") == []
    assert W.doc_commit_problems(ROOT, f"`{path}` (commit {first[-1]})")             # the oldest commit of a file that has changed since
    assert W.doc_commit_problems(ROOT, f"`{path}` (commit 0000000)") == []           # unknown hash (published copy): nothing to compare


def test_every_source_is_committed(rendered):
    missing = {p for p, h in rendered["commits"].items() if not h}
    assert not missing, f"sources without a commit: {sorted(missing)}"


# ------------------------------------------------------------------------------------------------------------------------ second sources

def test_seg_found_counts_equal_the_published_summary_of_each_root(rendered):
    t = table(rendered, "seg_found")
    by_name = {name: (directory, label) for _, directory, name, label in W.SETS}
    n = 0
    for r in t.rows:
        directory, label = by_name[r["set"]]
        arm = next(a for a, nm in W.ARM_NAMES.items() if nm == r["arm"])
        s = json.load(open(ROOT / directory / "summary.json"))["absolute"][arm]
        assert r["plates"] == s["n_scenes"] and r["items"] == s["n_items"]
        assert r["missed_pct"] / 100 == pytest.approx(s["missed_share_items"], abs=1e-12)
        assert r["extras_per_plate"] == pytest.approx(s["extras_per_scene"], abs=1e-12)
        assert r["extra_share"] / 100 == pytest.approx(s["extra_volume_share_mean"], abs=1e-9)
        assert r["label"] == label and r["absorbed"] == 0 and r["found"] + r["missed"] == r["items"]
        n += 1
    assert n == 4 + 4 + 2                                   # the validation and first sealed roots hold four arms of interest, the second sensor root two


def test_seg_registered_and_kcal_arms_equal_the_scorers_own_markdown(rendered):
    md = (ROOT / "results/confirm/main/summary.md").read_text()
    rows = {r[0]: r for r in md_rows(md, r"## Absolute estimates")}
    seg = table(rendered, "seg_registered")
    kc = table(rendered, "kcal_arms")
    for r in seg.rows:
        if not r["set"].startswith("first sealed"):
            continue
        arm = next(a for a, nm in W.ARM_NAMES.items() if nm == r["arm"])
        src = rows[arm]
        assert W.display(W.Col("a", "a", "ci", 1), r["ape"]) == src[3]
        assert unsigned(W.display(W.Col("a", "a", "ci", 1, True), r["signed"])) == src[4]
        assert W.display(W.Col("a", "a", "ci", 1), r["scan_ape"]) == src[8]
    for r in kc.rows:
        arm = next(a for a, nm in W.ARM_NAMES.items() if nm == r["arm"])
        src = rows[arm]
        assert W.display(W.Col("a", "a", "ci", 1), r["ape"]) == src[12]
        assert unsigned(W.display(W.Col("a", "a", "ci", 1, True), r["signed"])) == src[13]
        assert round(r["rnri"][0], 1) == pytest.approx(float(re.match(r"[\d.]+", src[10]).group(0)), abs=1e-9)


def test_kcal_arms_equal_the_published_document_table_and_the_contrasts(rendered):
    doc = (ROOT / "docs/CONFIRM_RESULTS.md").read_text()
    pub = {r[0]: r for r in md_rows(doc, r"### 4\.1 The four arms")}
    kc = table(rendered, "kcal_arms")
    for r in kc.rows:
        arm = next(a for a, nm in W.ARM_NAMES.items() if nm == r["arm"])
        if arm in pub:                                       # the five registered arms, printed with signs by the document's own tool
            assert W.display(W.Col("a", "a", "ci", 1), r["ape"]) == pub[arm][8]
            assert W.display(W.Col("a", "a", "ci", 1, True), r["signed"]) == pub[arm][9]
    paired = {r[0]: r for r in md_rows(doc, r"Paired differences against BASE")}
    for key, arm in (("CAP (C2)", "CAP"), ("SEG (C3)", "SEG"), ("FROZEN1 (C1)", "FROZEN1"), ("NAM8 (C9)", "NAM8")):
        row = next(r for r in kc.rows if r["arm"] == W.ARM_NAMES[arm])
        assert W.display(W.Col("a", "a", "ci", 1, True), row["contrast"]) == paired[key][5]


def test_kcal_decomp_equals_the_anatomy_document_table(rendered):
    doc = (ROOT / "docs/CONFIRM_ANATOMY.md").read_text()
    rows = md_rows(doc, r"## 4\. Calories: why SEG")
    vrow = next(r for r in rows if r[0].startswith("volume term V"))
    rrow = next(r for r in rows if r[0].startswith("kcal-per-mL term R"))
    o_vol = next(r for r in rows if r[0].startswith("APE if volume were exact"))
    o_kpm = next(r for r in rows if r[0].startswith("APE if kcal per mL were exact"))
    t = table(rendered, "kcal_decomp")
    for arm, j in (("SEG", 1), ("FROZEN1", 2)):
        row = next(r for r in t.rows if r["arm"] == W.ARM_NAMES[arm])
        assert W.display(W.Col("a", "a", "ci", 1, True), row["V"]) == vrow[j]
        assert W.display(W.Col("a", "a", "ci", 1, True), row["R"]) == rrow[j]
        assert W.display(W.Col("a", "a", "ci", 1), row["ape_vol"]) == o_vol[j]
        assert W.display(W.Col("a", "a", "ci", 1), row["ape_kpm"]) == o_kpm[j]


def test_seg_cost_all_rows_equal_the_published_blocks_of_the_chain_document(rendered):
    doc = (ROOT / "docs/FULL_PLATES_CHAIN.md").read_text()
    t = table(rendered, "seg_cost")
    est_code = {nm: code for code, nm in W.ESTIMATORS}
    blocks = {"validation plates (C)": "cost_val", "first sealed set, iPhone LiDAR model, families used for fitting": "cost_main",
              "first sealed set, second sensor model nominal, families used for fitting": "cost_v3b_nom"}
    checked = 0
    for r in t.rows:
        if r["set"] not in blocks:
            continue
        body = W.get_block(doc, blocks[r["set"]])
        line = next(ln for ln in body.splitlines() if ln.startswith("| all | " + est_code[r["estimator"]] + " |"))
        cells = [c.strip() for c in line.strip("|").split("|")]
        # cells: band, arm, n, chain, true, difference [family CI], (scene clusters) [CI], median of paired differences, share
        assert int(cells[2]) == r["n"] and cells[3] == W.fnum(r["chain"], 2) and cells[4] == W.fnum(r["true"], 2)
        assert cells[5] == W.fci(r["diff_fam"], 2, True) and cells[6] == W.fci(r["diff_scn"], 2, True)
        assert cells[8] == W.fnum(r["worse"], 2)
        checked += 1
    assert checked == 12


def test_name_cal_equals_the_selection_record_and_the_study_prose(rendered):
    sel = json.load(open(ROOT / "results/namer2/selection.json"))
    t = table(rendered, "name_cal")
    for r in t.rows:
        arm = r["arm"]
        if arm not in sel["arms"]:
            continue
        a = sel["arms"][arm]
        assert r["ape"][0] == pytest.approx(a["arm_median"], abs=1e-9) and r["diff"] == pytest.approx(tuple(a["pooled_diff"]), abs=1e-9)
        assert r["qualifies"] == ("yes" if arm in sel["qualifying"] else "no")
        assert r["worst"] == pytest.approx(max(a["per_set"][s]["diff"] for s in a["per_set"]), abs=1e-9)
        for key, s in (("d_v", "val"), ("d_d", "dev"), ("d_s", "sealed")):
            assert r[key] == pytest.approx(a["per_set"][s]["diff"], abs=1e-9)
    assert sel["decision"] == "n0_stays" and sel["qualifying"] == []
    prose = (ROOT / "docs/NAMER2.md").read_text()
    n1 = next(r for r in t.rows if r["arm"] == "N1")
    assert f"{n1['ape'][0]:.1f} [{n1['ape'][1]:.1f}, {n1['ape'][2]:.1f}]" in prose            # 19.1 [16.8, 23.3] in section 2.1
    lv = {r["arm"]: r for r in table(rendered, "name_levels").rows}
    for arm in ("N0", "N1", "N2", "N3", "N4", "N5", "X1", "X2"):
        assert f"{lv[arm]['judged'][0]:.1f} %" in prose, arm                                    # the judged level, section 2.1
    assert f"exact {lv['N1']['exact'][0]:.1f} against {lv['N0']['exact'][0]:.1f} %" in prose


def test_name_hold_equals_the_study_prose(rendered):
    prose = (ROOT / "docs/NAMER2.md").read_text()
    h = {r["arm"]: r for r in table(rendered, "name_hold").rows}
    n0 = h["N0"]
    assert n0["plates"] == 71 and n0["n"] == 514
    assert f"{n0['ape'][0]:.1f} [{n0['ape'][1]:.1f}, {n0['ape'][2]:.1f}] on 71 plates (514 items" in prose
    assert f"names exact {n0['exact'][0]:.1f} %, price {n0['price'][0]:.1f} %, both judges {n0['judged'][0]:.1f} %" in prose


# ------------------------------------------------------------------------------------------------------------------------ deliberate defects

@pytest.fixture()
def copy_root(tmp_path, rendered):
    """A scratch copy of everything the generator reads, the document and the tables, outside the repository."""
    files = {p for t in rendered["tables"] for p in t.sources} | set(rendered["files"]) | {W.DOC}
    for rel in files:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    return tmp_path


def test_the_copy_passes_the_check(copy_root):
    assert W.check(copy_root) == []


def test_a_changed_source_number_is_reported_for_the_tables_that_read_it(copy_root):
    p = copy_root / "results/namer2/tables.csv"
    text = p.read_text()
    row = next(ln for ln in text.splitlines() if ln.startswith("A_plate_ape,pooled,N1,median_ape_pct"))
    cells = row.split(",")
    cells[5] = repr(float(cells[5]) + 1.0)
    p.write_text(text.replace(row, ",".join(cells)))
    diffs = W.check(copy_root)
    assert "block differs: name_cal" in diffs and "file differs: docs/writeup/tables/name_cal.csv" in diffs and "block differs: name_levels" not in diffs


def test_a_changed_cell_of_a_block_is_reported(copy_root):
    doc = copy_root / W.DOC
    text = doc.read_text()
    body = W.get_block(text, "kcal_arms")
    assert "37.2 [27.1, 46.4]" in body
    doc.write_text(W.put_block(text, "kcal_arms", body.replace("37.2 [27.1, 46.4]", "37.3 [27.1, 46.4]", 1).strip("\n")))
    assert W.check(copy_root) == ["block differs: kcal_arms"]


def test_a_missing_block_and_a_missing_file_are_reported(copy_root):
    doc = copy_root / W.DOC
    doc.write_text(re.sub(r"<!-- block: seg_found -->.*?<!-- end: seg_found -->\n?", "", doc.read_text(), flags=re.S))
    (copy_root / "docs/writeup/tables/seg_found.tex").unlink()
    diffs = W.check(copy_root)
    assert f"block seg_found is not in {W.DOC}" in diffs and "missing file docs/writeup/tables/seg_found.tex" in diffs


def test_write_restores_a_damaged_copy(copy_root):
    doc = copy_root / W.DOC
    text = doc.read_text()
    body = W.get_block(text, "name_hold")
    assert "33.6 [23.6, 43.3]" in body
    doc.write_text(W.put_block(text, "name_hold", body.replace("33.6 [23.6, 43.3]", "99.9 [23.6, 43.3]").strip("\n")))
    (copy_root / "docs/writeup/tables/kcal_arms.csv").write_text("broken\n")
    assert W.check(copy_root)
    W.write(copy_root, require_commits=False)                     # the copy is no git repository: its sources have no commit
    assert W.check(copy_root) == []
    assert W.mask_commits(doc.read_text()) == W.mask_commits((ROOT / W.DOC).read_text())
