"""tools.writeup_bibcheck: the parser, the field and key rules, the citation extraction, the online comparison with the registries (stubbed, no network),
and, on the committed files, the check of docs/writeup/references.bib against docs/writeup/RELATED_WORK.md.

`test_unit_*` use toy files; `test_data_*` read the committed kit (skipped when a file is not there yet).
"""
from __future__ import annotations

import io
import json
import sys
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import writeup_bibcheck as BC  # noqa: E402

REPO = Path(__file__).resolve().parents[2]

GOOD = r"""
% a comment line
@string{acm = "ACM"}
@comment{ignored {nested} text}
@article{besl1992method,
  author  = {Besl, Paul J. and McKay, Neil D.},
  title   = {{A} Method for Registration of 3-{D} Shapes},
  journal = {IEEE Transactions on Pattern Analysis and Machine Intelligence},
  year    = 1992,
  volume  = {14},
  doi     = {10.1109/34.121791},
  note    = {verified 2026-12-06 against https://doi.org/10.1109/34.121791},
}
@inproceedings{curless1996volumetric,
  author    = "Curless, Brian and Levoy, Marc",
  title     = "A volumetric method for building complex models from range images",
  booktitle = "Proceedings of SIGGRAPH 1996",
  year      = {1996},
  note      = {verified 2026-12-06 against https://doi.org/10.1145/237170.237269},
}
@misc{apple2026ardepthdata,
  author = {{Apple Inc.}},
  title  = {{ARDepthData}},
  year   = {2026},
  url    = {https://developer.apple.com/documentation/arkit/ardepthdata},
  note   = {verified 2026-12-06 against https://developer.apple.com/documentation/arkit/ardepthdata},
}
@book{efron1993introduction,
  author    = {Efron, Bradley and Tibshirani, Robert J.},
  title     = {An Introduction to the Bootstrap},
  publisher = {Chapman \& Hall},
  year      = {1993},
  note      = {verified 2026-12-06 against https://www.routledge.com/example},
}
"""

MD_GOOD = """# Related work
Registration [besl1992method], fusion [curless1996volumetric; efron1993introduction], vendor documentation \\cite{apple2026ardepthdata}.
A link [see this page](https://example.org) and a checkbox [x] and a bracket [PENDING: later] are not citations. `[notacite2020code]` in code is ignored.
```
[inside2020fence]
```
"""


def _write(tmp_path: Path, bib: str, md: str) -> tuple[Path, Path]:
    b = tmp_path / "references.bib"
    m = tmp_path / "RELATED_WORK.md"
    b.write_text(bib, encoding="utf-8")
    m.write_text(md, encoding="utf-8")
    return b, m


def _errors(tmp_path: Path, bib: str, md: str, strict: bool = False) -> tuple[list[str], list[str]]:
    b, m = _write(tmp_path, bib, md)
    e, w, _ = BC.check_files(b, [m], strict)
    return e, w


def test_unit_parser_reads_nested_braces_quotes_bare_numbers_and_skips_comments():
    ents = BC.parse_bib(GOOD)
    assert [e["key"] for e in ents] == ["besl1992method", "curless1996volumetric", "apple2026ardepthdata", "efron1993introduction"]
    f = ents[0]["fields"]
    assert f["title"] == "{A} Method for Registration of 3-{D} Shapes"
    assert f["year"] == "1992"
    assert ents[1]["fields"]["author"] == "Curless, Brian and Levoy, Marc"
    assert ents[2]["fields"]["author"] == "{Apple Inc.}"
    assert ents[3]["fields"]["publisher"] == "Chapman \\& Hall"


def test_unit_good_file_has_no_errors_and_no_warnings(tmp_path):
    e, w = _errors(tmp_path, GOOD, MD_GOOD)
    assert e == [] and w == []


def test_unit_duplicate_key_is_an_error(tmp_path):
    dup = GOOD + "\n@misc{besl1992method, author={X}, title={Y}, year={1992}, url={https://a.org}, note={verified 2026-12-06 against https://a.org}}\n"
    e, _ = _errors(tmp_path, dup, MD_GOOD)
    assert any("duplicate key besl1992method" in x for x in e)


@pytest.mark.parametrize("drop,etype", [("journal", "article"), ("booktitle", "inproceedings"), ("publisher", "book"), ("url", "misc"), ("title", "article"), ("year", "article"), ("author", "book")])
def test_unit_missing_required_field_is_an_error(tmp_path, drop, etype):
    bib = GOOD
    # remove the field `drop` from the first entry of the wanted type
    start = bib.index("@" + etype)
    end = bib.index("\n@", start + 1) if "\n@" in bib[start + 1:] else len(bib)
    block = bib[start:end]
    lines = [ln for ln in block.split("\n") if not ln.strip().startswith(drop + " ") and not ln.strip().startswith(drop + "=")]
    bad = bib[:start] + "\n".join(lines) + bib[end:]
    assert bad != bib
    e, _ = _errors(tmp_path, bad, MD_GOOD)
    assert e, "removing %s from @%s must be an error" % (drop, etype)


def test_unit_key_must_have_the_year_form(tmp_path):
    bad = GOOD.replace("besl1992method", "beslMethod")
    e, _ = _errors(tmp_path, bad, MD_GOOD.replace("besl1992method", "beslMethod"))
    assert any("key must be" in x for x in e)


def test_unit_unknown_entry_type_is_an_error(tmp_path):
    bad = GOOD.replace("@book{efron1993introduction", "@software{efron1993introduction")
    e, _ = _errors(tmp_path, bad, MD_GOOD)
    assert any("@software is not allowed" in x for x in e)


@pytest.mark.parametrize("note", ["", "verified against https://x.org", "verified 2026-12-06 against doi 10.1/x", "checked 2026-12-06 against https://x.org"])
def test_unit_note_must_say_verified_date_against_url(tmp_path, note):
    bad = GOOD.replace("note    = {verified 2026-12-06 against https://doi.org/10.1109/34.121791},", ("note    = {%s}," % note) if note else "")
    assert bad != GOOD
    e, _ = _errors(tmp_path, bad, MD_GOOD)
    assert any("besl1992method" in x and "note" in x for x in e)


def test_unit_year_must_be_four_digits(tmp_path):
    bad = GOOD.replace("year    = 1992,", "year    = {92},")
    e, _ = _errors(tmp_path, bad, MD_GOOD)
    assert any("not a four-digit year" in x for x in e)


def test_unit_cited_key_missing_from_bib_is_an_error(tmp_path):
    md = MD_GOOD + "\nAlso [kutulakos2000theory] and \\citep{nobody1999here, besl1992method}.\n"
    e, _ = _errors(tmp_path, GOOD, md)
    assert any("[kutulakos2000theory]" in x for x in e)
    assert any("[nobody1999here]" in x for x in e)
    assert not any("besl1992method" in x for x in e)


def test_unit_what_counts_as_a_citation():
    t = "[a1999b; c2000d, e2001f] [x] [PENDING: z2020z] [link2020x](http://u) `[code2020x]` \\cite{p1999q}\n```\n[fence2020x]\n```"
    assert BC.cited_keys(t) == {"a1999b", "c2000d", "e2001f", "p1999q"}


def test_unit_uncited_entries_warn_and_strict_mode_fails(tmp_path):
    md = "Only [besl1992method].\n"
    e, w = _errors(tmp_path, GOOD, md)
    assert e == [] and any("cited by none" in x and "curless1996volumetric" in x for x in w)
    e2, _ = _errors(tmp_path, GOOD, md, strict=True)
    assert any("cited by none" in x for x in e2)


def test_unit_year_in_key_differs_from_year_field_warns(tmp_path):
    bad = GOOD.replace("year    = 1992,", "year    = {1993},")
    e, w = _errors(tmp_path, bad, MD_GOOD)
    assert e == [] and any("besl1992method" in x and "differs" in x for x in w)


def test_unit_unbalanced_braces_are_reported_not_raised(tmp_path):
    b, m = _write(tmp_path, "@article{a1999b, title = {oops", "x")
    e, _, _ = BC.check_files(b, [m])
    assert e and "unbalanced" in e[0]


def test_unit_online_check_compares_titles_with_stubbed_registries(monkeypatch):
    arx = (
        '<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
        '<entry><id>http://arxiv.org/abs/2103.03375v2</id><title>Nutrition5k: Towards Automatic Nutritional Understanding of Generic Food</title></entry>'
        '<entry><id>http://arxiv.org/abs/2304.02643v1</id><title>Segment Anything</title></entry></feed>'
    ).encode()
    cr = json.dumps({"message": {"title": ["A method for registration of 3-D shapes"], "subtitle": []}}).encode()

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=0):
        url = req.full_url if hasattr(req, "full_url") else req
        return Resp(arx if "arxiv.org" in url else cr)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(BC.time, "sleep", lambda s: None)
    bib = r"""
@misc{thames2021nutrition5k, author={Thames, Quin}, title={Nutrition5k: Towards Automatic Nutritional Understanding of Generic Food}, year={2021},
  eprint={2103.03375}, archiveprefix={arXiv}, note={verified 2026-12-06 against https://arxiv.org/abs/2103.03375}}
@misc{kirillov2023segment, author={Kirillov, Alexander}, title={Segment Anything Model}, year={2023},
  eprint={2304.02643}, archiveprefix={arXiv}, note={verified 2026-12-06 against https://arxiv.org/abs/2304.02643}}
@article{besl1992method, author={Besl, P.}, title={A Method for Registration of 3-{D} Shapes}, journal={TPAMI}, year={1992}, doi={10.1109/34.121791},
  note={verified 2026-12-06 against https://doi.org/10.1109/34.121791}}
@article{wrong1992title, author={X}, title={Another title}, journal={J}, year={1992}, doi={10.1/x},
  note={verified 2026-12-06 against https://doi.org/10.1/x}}
"""
    errs = BC.online_check(BC.parse_bib(bib))
    assert any("kirillov2023segment" in x and "differs from arXiv" in x for x in errs)
    assert any("wrong1992title" in x and "differs from Crossref" in x for x in errs)
    assert not any("thames2021nutrition5k" in x or "besl1992method" in x for x in errs)


@pytest.mark.parametrize("registry,bib", [
    ("Mobile AR Depth Estimation: Challenges &amp; Prospects", r"Mobile AR Depth Estimation: Challenges \& Prospects"),
    ("goFOOD™: An Artificial Intelligence System", r"goFOOD\texttrademark{}: An Artificial Intelligence System"),
    ("Properties of Pogácsa Cake", r"Properties of Pog{\'a}csa Cake"),
    ("Meal Images—Automatic Assessment", "Meal Images---Automatic Assessment"),
    ("A Method for Registration of 3-D Shapes", "A Method for Registration of 3-{D} Shapes"),
])
def test_unit_title_normalisation_ignores_entities_accents_trademark_and_dashes(registry, bib):
    assert BC._norm(registry) == BC._norm(bib) != ""


def test_unit_title_normalisation_still_tells_different_titles_apart():
    assert BC._norm("Segment Anything") != BC._norm("Segment Anything Model")
    assert BC._norm("goFOOD: A system") != BC._norm("goFOOD™: A system")


_VHEAD = "key,in_bib,status,verified_date,evidence,fields_seen,repository_issue,repository_claim,missing\n"
_VBIB = """
@article{aa2001one, author={A}, title={One}, journal={J}, year={2001}, note={verified 2026-12-06 against https://doi.org/10.1/x}}
@misc{bb2002two, author={B}, title={Two}, year={2002}, url={https://x.org}, note={verified 2026-12-07 against https://x.org}}
"""


def _vcheck(tmp_path, rows):
    p = tmp_path / "v.csv"
    p.write_text(_VHEAD + "".join(rows), encoding="utf-8")
    return BC.check_verification_table(BC.parse_bib(_VBIB), p)


_V_OK = ["aa2001one,yes,verified,2026-12-06,crossref_record,title,,,\n",
         "bb2002two,yes,verified_with_differences,2026-12-07,page,title,the repository gives another year,,\n",
         "cc2003three,no,not_verified,,,,,x,the page was not readable\n"]


def test_unit_verification_table_good_file_has_no_errors(tmp_path):
    assert _vcheck(tmp_path, _V_OK) == []


@pytest.mark.parametrize("edit,needle", [
    (lambda r: r[1:], "has no row"),                                                                  # entry without a row
    (lambda r: r + ["dd2004four,yes,verified,2026-12-06,page,title,,,\n"], "is not in the .bib"),     # row without an entry
    (lambda r: r + [r[0]], "occurs twice"),
    (lambda r: [r[0].replace(",verified,", ",probably,")] + r[1:], "has status"),
    (lambda r: [r[0].replace("2026-12-06", "2026-12-05")] + r[1:], "the .bib note says"),            # date differs from the note
    (lambda r: [r[0].replace("crossref_record", "")] + r[1:], "no evidence route"),
    (lambda r: [r[0], r[1].replace("the repository gives another year", "")] + r[2:], "without a repository_issue"),
    (lambda r: r[:2] + ["cc2003three,no,not_verified,,,,,x,\n"], "non-empty `missing`"),
    (lambda r: r[:2] + ["aa2001one,no,not_verified,,,,,x,gone\n"], "is not_verified but is in the .bib"),
])
def test_unit_verification_table_defects_are_found(tmp_path, edit, needle):
    errs = _vcheck(tmp_path, edit(list(_V_OK)))
    assert any(needle in x for x in errs), errs


def test_data_committed_verification_table_agrees_with_the_bib():
    bib = REPO / "docs/writeup/references.bib"
    csvp = REPO / "docs/writeup/tables/references_verification.csv"
    if not bib.exists() or not csvp.exists():
        pytest.skip("references.bib or references_verification.csv not committed yet")
    entries = BC.parse_bib(bib.read_text(encoding="utf-8"))
    assert BC.check_verification_table(entries, csvp) == []


def test_data_committed_bib_has_no_errors_and_every_key_is_cited():
    bib = REPO / "docs/writeup/references.bib"
    md = REPO / "docs/writeup/RELATED_WORK.md"
    if not bib.exists() or not md.exists():
        pytest.skip("references.bib or RELATED_WORK.md not committed yet")
    e, w, entries = BC.check_files(bib, [md], strict_unused=False)
    assert e == [], "\n".join(e[:20])
    assert len(entries) >= 50
    uncited = [x for x in w if "cited by none" in x]
    assert uncited == [], uncited
