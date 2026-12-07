"""Test of results/s3dfit/stage2/fit_specs.json (docs/S3D_FIT.md 0.13 (a), stage 2b of track MAIN/s3dfit): the specification file of the DEV fits equals, field by field, the calls that the methods freeze states
(docs/S3D_FIT_METHODS.md section 6, parsed from the document's own code block; STATUS_freeze.md of the freeze worker is compared too when it is present), nothing in it is chosen by the stage-2b worker, and the
runner turns it into exactly the frozen calls of R7 and R8 with E0's placement as their start (the planner's note after section 7 of the document).  No fit is run; no DEV, TEST or sealed file."""
from __future__ import annotations

import ast
import inspect
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3dfit_fit as FIT  # noqa: E402
from eval import s3f_fitrun as FR  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "results" / "s3dfit" / "stage2" / "fit_specs.json"
DOC = ROOT / "docs" / "S3D_FIT_METHODS.md"
STATUS_FREEZE = Path("/home/nate/data/foodseg_main/s3dfit/STATUS_freeze.md")


def frozen_calls(text: str) -> dict:
    """The kwargs of the lines `r7 = FIT.fit_r(...)` and `r8 = FIT.fit_r(...)` of an interface block, parsed (not matched by text): {name: {kwarg: python value}}; `extra_starts=[r7.placement]` becomes
    {"extra_from": "R7"}."""
    out: dict = {}
    for ln in text.splitlines():
        m = re.match(r"^(r[78])\s*=\s*FIT\.fit_r\(.*$", ln)
        if not m:
            continue
        call = ast.parse(ln.strip()).body[0].value
        assert isinstance(call, ast.Call) and [a.id for a in call.args if isinstance(a, ast.Name)] == ["sh", "start", "scan"], ln
        kw: dict = {}
        for k in call.keywords:
            if k.arg == "extra_starts":
                (el,) = k.value.elts
                assert isinstance(el, ast.Attribute) and el.attr == "placement" and isinstance(el.value, ast.Name)
                kw["extra_from"] = el.value.id.upper()
            elif k.arg == "sigma":
                assert isinstance(k.value, ast.Name) and k.value.id == "sigma"
            else:
                kw[k.arg] = ast.literal_eval(k.value)
        out[m.group(1).upper()] = kw
    return out


def doc_section6() -> str:
    t = DOC.read_text()
    i = t.index("\n## 6. The frozen list and the interface")
    j = t.index("\n## 7. ", i)
    return t[i:j]


def test_the_specification_file_equals_the_frozen_interface_of_the_methods_document():
    spec = json.loads(SPECS.read_text())
    frozen = frozen_calls(doc_section6())
    assert set(frozen) == {"R7", "R8"} == set(spec["fits"])
    for name, kw in frozen.items():
        sp = spec["fits"][name]
        assert sp["mode"] == kw["mode"]
        assert sp["extra_from"] == kw.get("extra_from")                                                          # R8 nests R7 through R7's solution as an extra start; R7 has none
        for key in ("scale_starts", "turn_starts_deg"):
            want = kw.get(key)                                                                                    # not passed = the library's defaults (null in the file)
            assert (None if sp[key] is None else tuple(sp[key])) == want, (name, key, sp[key], want)
        assert sp["sil"] is False and sp["prior"] is False and sp["guard"] is None                                # section 6: no silhouette term, no prior, no guard (the library's default for modes r1 and r2)
        assert sp["start"] == "e0"                                                                                # the planner's note after section 7: E0's placement
    assert frozen["R7"]["mode"] == "r1" and frozen["R8"]["mode"] == "r2" and frozen["R8"]["extra_from"] == "R7"
    assert frozen["R8"]["scale_starts"] == (1.0,) and frozen["R8"]["turn_starts_deg"] == (0,)
    s6 = doc_section6()
    assert "the fallback is none" in s6 and spec["fallback"] == "none"                                           # 5.6 / 6: the flags are read-outs, no volume changes
    assert "flag  = FIT.do_no_harm(r.res_med_mm, r.frac_out, s_sil=r.s_sil) or r.failed" in s6
    assert set(spec) == {"version", "fits", "fallback", "source", "start_note"} and spec["version"] == 1
    note = DOC.read_text()
    assert "### Planner's note of 2026-12-06 18:00 CST: the start of R7 and R8 on the DEV foods is E0's placement" in note                  # the note the file points to is in the document
    assert "2026-12-06 18:00 CST" in spec["start_note"] and "e97803ac" in spec["start_note"] and "05f9b184" in spec["source"] and "section 6" in spec["source"]


def test_the_status_file_of_the_freeze_worker_states_the_same_calls():
    if not STATUS_FREEZE.exists():
        pytest.skip("STATUS_freeze.md is outside the repository and absent here")
    assert frozen_calls(STATUS_FREEZE.read_text()) == frozen_calls(doc_section6())


def test_the_specification_loads_and_the_runner_builds_exactly_the_frozen_calls():
    spec = FR.load_specs(SPECS)
    assert spec["fallback"] == "none" and list(spec["fits"]) == ["R7", "R8"]
    for p in ("sil", "prior", "guard"):                                                                           # an explicit False / None is the library's default for r1 and r2
        assert inspect.signature(FIT.fit_r).parameters[p].default is None
    calls = []
    fake = NS(GUARD=FIT.GUARD, fit_r=lambda shape, start, scan, **kw: calls.append((shape, start, scan, kw)) or NS(placement=("sol", len(calls))))
    scan = NS(sigma=0.0021)
    done: dict = {}
    for name, sp in spec["fits"].items():
        done[name] = FR.call_fit(fake, name, sp, "SHAPE", "E0_PLACEMENT", scan, done)
    (s7, st7, sc7, k7), (s8, st8, sc8, k8) = calls
    assert (s7, st7, sc7, s8, st8, sc8) == ("SHAPE", "E0_PLACEMENT", scan, "SHAPE", "E0_PLACEMENT", scan)        # E0's placement is the start of both
    assert k7 == dict(mode="r1", sil=False, prior=False, guard=None, sigma=0.0021)                                  # R7: the library's default 12 starts
    assert k8 == dict(mode="r2", sil=False, prior=False, guard=None, sigma=0.0021, scale_starts=(1.0,), turn_starts_deg=(0,), extra_starts=[("sol", 1)])   # R8 nests R7's solution
