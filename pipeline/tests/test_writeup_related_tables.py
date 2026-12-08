"""tools.writeup_related_tables: the rendering of the two tables of docs/writeup/RELATED_WORK.md, the replacement of the generated blocks, the checks on
the CSV files, and, on the committed files, that the document holds exactly the regenerated blocks and that every source key is in references.bib.

`test_unit_*` use toy files; `test_data_*` read the committed kit (skipped while a file is not there)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import writeup_bibcheck as BC  # noqa: E402
from tools import writeup_related_tables as RT  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SPEC = RT.TABLES["related-closest"]
ROWS = [
    {"system": "System A", "sensor_and_input": "RGB-D | overhead", "evaluated_on": "100 dishes", "metric": "MAPE (%)", "number_as_reported": "12.8 % & more",
     "where": "Table 3", "key": "kwan2024nunet"},
    {"system": "System B", "sensor_and_input": "video", "evaluated_on": "21 items", "metric": "MAPE", "number_as_reported": "2.22 %", "where": "Sect. 5",
     "key": "haroon2025vole; thames2021nutrition5k"},
]


def test_unit_markdown_table_escapes_pipes_and_brackets_the_keys():
    md = RT.render_md(SPEC, ROWS)
    lines = md.split("\n")
    assert lines[0].startswith("| System | Sensor and input |") and lines[1].startswith("|---|")
    assert "RGB-D \\| overhead" in lines[2]
    assert lines[2].endswith("| [kwan2024nunet] |")
    assert lines[3].endswith("| [haroon2025vole]; [thames2021nutrition5k] |")
    assert all(l.count("|") - l.count("\\|") == 8 for l in lines)


def test_unit_tex_table_is_booktabs_escapes_and_cites():
    tex = RT.render_tex(SPEC, ROWS)
    assert tex.startswith("\\begin{tabular}") and "\\toprule" in tex and "\\midrule" in tex and "\\bottomrule" in tex
    assert "12.8 \\% \\& more" in tex
    assert "\\cite{kwan2024nunet}" in tex and "\\cite{haroon2025vole}; \\cite{thames2021nutrition5k}" in tex


def test_unit_replace_block_only_touches_the_named_block():
    text = "intro 12\n<!-- block: related-closest -->\nOLD\n<!-- end: related-closest -->\nmiddle\n<!-- block: related-uses -->\nKEEP\n<!-- end: related-uses -->\n"
    new, found = RT.replace_block(text, "related-closest", "NEW TABLE")
    assert found and "NEW TABLE" in new and "OLD" not in new and "KEEP" in new and new.startswith("intro 12\n")
    _, found2 = RT.replace_block(text, "no-such-block", "x")
    assert not found2


def test_unit_empty_required_cell_and_no_rows_are_problems():
    bad = [dict(ROWS[0], where=" ")]
    assert any("empty required column where" in p for p in RT.problems_in_rows(SPEC, bad))
    assert RT.problems_in_rows(SPEC, []) == ["no rows"]
    assert RT.problems_in_rows(SPEC, ROWS) == []


def test_unit_a_changed_cell_changes_the_rendering():
    changed = [dict(ROWS[0], number_as_reported="12.9 %")] + ROWS[1:]
    assert RT.render_md(SPEC, ROWS) != RT.render_md(SPEC, changed)
    assert RT.render_tex(SPEC, ROWS) != RT.render_tex(SPEC, changed)


WROWS = [
    {"section": "s1", "group": "Used", "label": "Curless and Levoy (1996)", "title": "A volumetric method for building complex models from range images", "key": "curless1996volumetric",
     "what_it_did": "Fuses range images into a signed distance volume.", "relation": "The repository fuses its depth maps the same way."},
    {"section": "s1", "group": "Used", "label": "Besl and McKay (1992)", "title": "A method for registration of 3-D shapes", "key": "besl1992method",
     "what_it_did": "Registers shapes by iterating closest points.", "relation": "Used for pose refinement."},
    {"section": "s1", "group": "Background", "label": "Efron (1979)", "title": "Bootstrap methods_ another *look*", "key": "efron1979bootstrap",
     "what_it_did": "Introduces the bootstrap.", "relation": "Named only."},
]


def test_unit_works_block_lists_label_title_key_what_and_relation_and_marks_groups():
    md = RT.render_works(WROWS)
    lines = md.split("\n")
    assert lines[0] == "**Used**" and lines[1] == ""
    assert lines[2] == ("- **Curless and Levoy (1996)**, *A volumetric method for building complex models from range images* [curless1996volumetric]. "
                        "Fuses range images into a signed distance volume. *Relation:* The repository fuses its depth maps the same way.")
    assert lines[3].startswith("- **Besl and McKay (1992)**, *A method for registration of 3-D shapes* [besl1992method].")
    assert lines[4] == "" and lines[5] == "**Background**" and lines[6] == ""
    assert "*Bootstrap methods\\_ another \\*look\\**" in lines[7]


def test_unit_uses_table_shows_only_rows_that_are_not_background():
    spec = RT.TABLES["related-uses"]
    rows = [{"work": "A", "key": "a2020x", "tier": "used", "used_where": "docs/X.md:1", "used_for": "u"},
            {"work": "B", "key": "b2020y", "tier": "background", "used_where": "docs/Y.md:2", "used_for": "n"},
            {"work": "C", "key": "c2020z", "tier": "tested", "used_where": "docs/Z.md:3", "used_for": "t"}]
    md = RT.render_md(spec, rows)
    assert "[a2020x]" in md and "[c2020z]" in md and "b2020y" not in md
    assert len(md.split("\n")) == 4
    assert "b2020y" not in RT.render_tex(spec, rows)


def test_data_works_csv_matches_the_bibliography_and_the_blocks():
    doc = REPO / RT.DOC
    bib = REPO / "docs/writeup/references.bib"
    secs, probs = RT.works_by_section(REPO)
    if not doc.exists() or not bib.exists() or probs:
        pytest.skip("RELATED_WORK.md, references.bib or related_works.csv is not committed yet")
    have = {e["key"] for e in BC.parse_bib(bib.read_text(encoding="utf-8"))}
    text = doc.read_text(encoding="utf-8")
    listed = set()
    for sid, rows in secs.items():
        new, found = RT.replace_block(text, "related-works-" + sid, RT.render_works(rows))
        assert found, "no block related-works-%s" % sid
        assert new == text, "block related-works-%s is not the regenerated one" % sid
        listed |= {r["key"].strip() for r in rows}
    assert listed <= have, sorted(listed - have)
    assert have <= listed | set(), "bibliography entries without a row in related_works.csv: %s" % sorted(have - listed)


def test_data_document_holds_the_regenerated_blocks_and_tex_files_match():
    doc = REPO / RT.DOC
    gen = RT.generate(REPO)
    if not doc.exists() or any(g["problems"] for g in gen.values()):
        pytest.skip("RELATED_WORK.md or a table CSV is not committed yet")
    text = doc.read_text(encoding="utf-8")
    new = text
    for name, spec in RT.TABLES.items():
        new, found = RT.replace_block(new, name, gen[name]["md"])
        assert found, "RELATED_WORK.md has no block %s" % name
        tex = REPO / spec["tex"]
        assert tex.exists() and tex.read_text(encoding="utf-8") == gen[name]["tex"], spec["tex"]
    assert new == text, "the generated blocks of RELATED_WORK.md are not the regenerated ones (run python -m tools.writeup_related_tables --write)"


def test_data_every_source_key_of_the_tables_is_in_the_bibliography():
    bib = REPO / "docs/writeup/references.bib"
    gen = RT.generate(REPO)
    if not bib.exists() or any(g["problems"] for g in gen.values()):
        pytest.skip("references.bib or a table CSV is not committed yet")
    have = {e["key"] for e in BC.parse_bib(bib.read_text(encoding="utf-8"))}
    missing = []
    for name, spec in RT.TABLES.items():
        for r in gen[name]["rows"]:
            for col in spec["key_columns"]:
                for k in [x.strip() for x in r[col].replace(";", ",").split(",") if x.strip()]:
                    if k not in have:
                        missing.append((name, k))
    assert missing == []
