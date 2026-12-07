"""Tests of pipeline/eval/thinprior.py (full-plates stage 4A: the thin-sheet prior table by food name; docs/FULL_PLATES_THIN.md 0.2 and the planner's amendment A1).

No network and no real key: the client is the project's real LLMClient and the module's real backend with a FAKE HTTP opener and a fake key, in a temporary directory; the answers are made by hand.
What is tested: the prompt equals the text between the code fences of 0.2 of the committed document byte for byte; the class rule at every limit (8 mm inclusive, a factor of 2 exclusive, one
model false, a missing field, null fields, unparsable answers, the confidence of A1 at 0.8 inclusive) against an independent oracle written from the declaration; geometric means; the one repeat is
a request of its own; the caps stop a batch and are read before EVERY batch; a request body holds the prompt and the name and nothing else (asserted on the body that goes out); no key anywhere;
the name stage reads only name columns; the table is a pure function of the answers file and `table --check` rebuilds it; prior_for with a fake client; the committed files rebuild.
"""
import hashlib
import itertools
import json
import math
import random
import sys
import threading
import urllib.error
import io
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import name_judge as NJ  # noqa: E402
from eval import thinprior as T  # noqa: E402

FAKE_KEY = "sk-proj-THINTESTKEY0123456789abcdefghijklmnopqrstuvwxyz"
DECL_SHA = "2f288298df4f4683554ca50d44afa302a226de880ec09e73156b875325aa8a4c"
AMEND_SHA = "c2e9404cee8a9844081a633e6a1e6cedb152d0ff614227a14dd333a6427b5663"
DECL_BYTES, AMEND_BYTES = 14224, 1214
AMEND2_SHA = "328f0cc97edfb1dc423273758aff0cc8d429a9c83c64dd315623a9efae21455e"                 # the planner's amendment A2 (stands after A1, before section 1)
AMEND2_BYTES = 1221
AMEND3_SHA = "6061bec92dedf9a4e70cfbe6c9313b35dffaaa3c0960298a297db4a487af6619"                 # the planner's amendment A3 (stands after A2, before section 1)
AMEND3_BYTES = 3888
DOC_PATH = ROOT / "docs" / "FULL_PLATES_THIN.md"
DROP = object()


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda s: None)


# ------------------------------------------------------------------------------------------------------------------ helpers
def doc_text() -> str:
    return DOC_PATH.read_bytes().decode("utf-8")


def declared_prompt(text: str) -> str:
    """The text between the code fences of 0.2 (the first fence after the line '* **Prompt**'), without the fence lines and without the newline before the closing fence."""
    i = text.index("* **Prompt**")
    start = text.index("```\n", i) + 4
    return text[start:text.index("\n```", start)]


def ans(sheet=True, air=True, low=1.0, typ=2.0, high=3.0, dim=80.0, height=12.0, conf=0.9, **over) -> str:
    """One raw answer as a model gives it (JSON text); a keyword given as DROP removes that key."""
    thk = {k: v for k, v in (("low", low), ("typical", typ), ("high", high)) if v is not DROP}
    d = {"sheet": sheet, "air_under": air, "thickness_mm": thk, "piece_max_dimension_mm": dim, "piece_max_height_mm": height, "confidence": conf}
    d.update(over)
    return json.dumps({k: v for k, v in d.items() if v is not DROP})


def row_of(a: str, b: str, name="x", sources="truth") -> dict:
    return T.build_row(name, sources, {"J1": T.resolve([a]), "J2": T.resolve([b])})


def expected_body(model: str, name: str) -> dict:
    return {"model": model, "input": [{"role": "user", "content": [{"type": "input_text", "text": declared_prompt(doc_text()).replace("{name}", name)}]}],
            "max_output_tokens": 6000, "store": False, "reasoning": {"effort": "low"}, "text": {"format": {"type": "json_object"}}}


class FakeResp:
    def __init__(self, body):
        self._b = json.dumps(body).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self._b


class FakeApi:
    """A fake HTTP opener.  Records every request; `answer(model, name, n)` returns the raw text of the n-th request of that model for that name, or an exception to raise."""

    def __init__(self, answer=None, tokens=(450, 120), returned=lambda m: m + "-fake"):
        self.calls, self.lock, self.tokens, self.returned = [], threading.Lock(), tokens, returned
        self.answer = answer or (lambda model, name, n: ans())

    def __call__(self, request, timeout=None):
        body = json.loads(request.data.decode())
        text = body["input"][0]["content"][0]["text"]
        name = text.split('Food label: "', 1)[1].split('"\nThe label was given', 1)[0]
        with self.lock:
            self.calls.append(dict(url=request.full_url, headers=dict(request.header_items()), body=body, name=name, wire=request.data))
            n = sum(1 for c in self.calls if c["name"] == name and c["body"]["model"] == body["model"])
        out = self.answer(body["model"], name, n)
        if isinstance(out, BaseException):
            raise out
        tin, tout = self.tokens if not callable(self.tokens) else self.tokens(body["model"])
        return FakeResp({"model": self.returned(body["model"]), "status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": out}]}],
                         "usage": {"input_tokens": tin, "output_tokens": tout, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}}})

    def by(self, model):
        return [c for c in self.calls if c["body"]["model"] == model]


def by_name(mapping):
    """answer function: mapping[name] = (J1 answer, J2 answer); an answer may be a list indexed by the request number of that model and name."""
    def f(model, name, n):
        v = mapping[name][0 if model == "gpt-6-luna" else 1]
        return v[min(n, len(v)) - 1] if isinstance(v, list) else v
    return f


def http_error(code, body=b'{"error": {"message": "no"}}'):
    return urllib.error.HTTPError("https://api.example/v1/responses", code, "err", {}, io.BytesIO(body))


@pytest.fixture
def world(tmp_path):
    root = tmp_path / "data"
    cache = root / "thinprior" / "llm_cache"
    cache.mkdir(parents=True)
    return root, cache


def asker_of(world, api, **kw):
    root, cache = world
    return T.Asker(cache_dir=cache, ledger_root=root, opener=api, key=FAKE_KEY, **kw)


def seed_ledger(path, usd, n=1, model="gpt-6.2-sol"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        for _ in range(n):
            f.write(json.dumps({"ts": "2026-01-01T00:00:00+00:00", "key": "k", "model": model, "tag": "other", "usd": usd / n}) + "\n")


NAMES5 = ["apple", "tortilla chips", "pizza", "x y", "Z"]


def names_rows(names=NAMES5):
    return [dict(name=n, sources="truth") for n in names]


# ------------------------------------------------------------------------------------------------------------------ the prompt and the document
def test_prompt_equals_the_text_between_the_fences_of_the_committed_document():
    declared = declared_prompt(doc_text())
    assert T.PROMPT == declared
    assert T.PROMPT.encode("utf-8") == declared.encode("utf-8")
    assert T.PROMPT.count("{name}") == 1 and declared.startswith("You are a food scientist.") and declared.endswith("an item carrying this label.")
    assert T.PROMPT_SHA256 == hashlib.sha256(declared.encode("utf-8")).hexdigest()


def test_the_document_still_begins_with_the_declaration_and_the_amendment():
    b = DOC_PATH.read_bytes()
    assert hashlib.sha256(b[:DECL_BYTES]).hexdigest() == DECL_SHA
    assert hashlib.sha256(b[DECL_BYTES:DECL_BYTES + AMEND_BYTES]).hexdigest() == AMEND_SHA
    a2 = DECL_BYTES + AMEND_BYTES
    assert hashlib.sha256(b[a2:a2 + AMEND2_BYTES]).hexdigest() == AMEND2_SHA                           # A2 follows A1, byte for byte
    a3 = a2 + AMEND2_BYTES
    assert hashlib.sha256(b[a3:a3 + AMEND3_BYTES]).hexdigest() == AMEND3_SHA                           # A3 follows A2, byte for byte
    assert b[a3 + AMEND3_BYTES:].startswith(b"\n## 1. The prior table (stage 4A; written after the freeze)\n")


def test_render_prompt_replaces_only_the_placeholder():
    declared = declared_prompt(doc_text())
    assert T.render_prompt("tortilla chips") == declared.replace("{name}", "tortilla chips")
    odd = 'a "b" {c} {name} d\\e'
    assert T.render_prompt(odd) == declared.replace("{name}", odd)
    assert T.render_prompt(odd).count(odd) == 1 and '"low": number' in T.render_prompt("x")


# ------------------------------------------------------------------------------------------------------------------ the class rule
def test_a_clean_pair_is_in_S_with_geometric_means_of_the_right_fields():
    r = row_of(ans(typ=1.2, height=10.0, dim=50.0), ans(typ=1.8, height=40.0, dim=200.0))
    assert r["in_S"] is True and r["reason"] == "" and r["in_S_any"] is True and r["reason_any"] == ""
    assert math.isclose(r["t_mm"], math.sqrt(1.2 * 1.8), rel_tol=1e-12)
    assert r["H_mm"] == 20.0 and r["L_mm"] == 100.0                        # sqrt(10 * 40), sqrt(50 * 200): neither the arithmetic mean (25, 125) nor a swap of height and length
    assert (r["t_any_mm"], r["H_any_mm"], r["L_any_mm"]) == (r["t_mm"], r["H_mm"], r["L_mm"])


def test_t_comes_from_the_typical_thickness_not_from_low_or_high():
    r = row_of(ans(low=0.5, typ=2.0, high=7.0), ans(low=0.4, typ=2.0, high=6.0))
    assert r["in_S"] and r["t_mm"] == 2.0 and r["j1_thk_low"] == 0.5 and r["j2_thk_high"] == 6.0


@pytest.mark.parametrize("t1,t2,inside", [(8.0, 8.0, True), (8.0, 5.0, True), (7.999999, 7.999999, True), (8.000001, 8.000001, False), (8.0, 8.01, False), (5.0, 8.01, False),
                                           (8.01, 5.0, False), (9.0, 12.0, False)])
def test_thickness_limit_is_8_mm_inclusive(t1, t2, inside):
    r = row_of(ans(typ=t1), ans(typ=t2))
    assert r["in_S"] is inside and r["in_S_any"] is inside
    if not inside:
        assert r["reason"].startswith("thickness_over_8mm(")


def test_thickness_reason_names_the_models_that_fail():
    assert row_of(ans(typ=9.0), ans(typ=5.0))["reason"] == "thickness_over_8mm(j1)"
    assert row_of(ans(typ=5.0), ans(typ=9.0))["reason"] == "thickness_over_8mm(j2)"
    assert row_of(ans(typ=9.0), ans(typ=9.5))["reason"] == "thickness_over_8mm(j1,j2)"


@pytest.mark.parametrize("t1,t2,inside", [(1.0, 1.9999999, True), (1.0, 2.0, False), (2.0, 1.0, False), (3.0, 6.0, False), (4.0, 7.9, True), (4.0, 8.0, False), (8.0, 4.0, False),
                                           (0.5, 0.9999, True), (0.5, 1.0, False), (2.0, 2.0, True), (1.0, 3.0, False)])
def test_two_typical_thicknesses_must_differ_by_less_than_a_factor_of_2_exclusive(t1, t2, inside):
    r = row_of(ans(typ=t1), ans(typ=t2))
    assert r["in_S"] is inside and r["in_S_any"] is inside
    if not inside:
        assert r["reason"] == "thickness_ratio_ge_2"


@pytest.mark.parametrize("a,b,why", [
    (ans(sheet=False), ans(), "sheet_false(j1)"), (ans(), ans(sheet=False), "sheet_false(j2)"), (ans(sheet=False), ans(sheet=False), "sheet_false(j1,j2)"),
    (ans(air=False), ans(), "air_under_not_true(j1)"), (ans(), ans(air=False), "air_under_not_true(j2)"),
    (ans(air=None), ans(), "air_under_not_true(j1)"), (ans(), ans(air=DROP), "air_under_not_true(j2)"), (ans(air="true"), ans(), "air_under_not_true(j1)"),
    (ans(air=1), ans(), "air_under_not_true(j1)"),
])
def test_one_model_false_keeps_the_name_out(a, b, why):
    r = row_of(a, b)
    assert r["in_S"] is False and r["in_S_any"] is False and r["reason"] == why and r["reason_any"] == why
    assert r["t_mm"] is None and r["t_any_mm"] is None


@pytest.mark.parametrize("field,value", [("thk_typ", DROP), ("thk_typ", None), ("thk_typ", "2.0"), ("thk_typ", 0), ("thk_typ", -2.0), ("thk_typ", True), ("thk_typ", float("nan")),
                                         ("dim", DROP), ("dim", None), ("dim", "80"), ("dim", 0), ("dim", -1.0), ("dim", True), ("dim", float("inf")),
                                         ("height", DROP), ("height", None), ("height", "12"), ("height", 0), ("height", -1.0), ("height", False), ("height", [12.0])])
@pytest.mark.parametrize("which", [1, 2])
def test_a_missing_null_or_unusable_numeric_field_keeps_the_name_out(field, value, which):
    def make(v):
        if field == "thk_typ":
            return ans(thickness_mm=({"low": 1.0, "high": 3.0} if v is DROP else {"low": 1.0, "typical": v, "high": 3.0}))
        if field == "dim":
            return ans(piece_max_dimension_mm=v)
        return ans(piece_max_height_mm=v)
    bad, good = make(value), ans()
    r = row_of(bad, good) if which == 1 else row_of(good, bad)
    assert r["in_S"] is False and r["in_S_any"] is False and r["reason"] == f"numeric_missing(j{which})"


def test_thickness_object_missing_or_not_an_object_is_a_missing_field():
    for thk in (DROP, None, 2.0, "2", [1, 2, 3], {}):
        r = row_of(ans(thickness_mm=thk), ans())
        assert r["in_S"] is False and r["reason"] == "numeric_missing(j1)", thk


def test_an_answer_with_low_or_high_missing_but_typical_present_can_still_be_in_S():
    r = row_of(ans(thickness_mm={"typical": 2.0}), ans())
    assert r["in_S"] is True and r["j1_thk_low"] is None and r["j1_thk_high"] is None


def test_unparsable_twice_counts_as_sheet_false_with_a_flag():
    a = T.resolve(["I cannot answer", "{broken"])
    assert a["parse"] == "unparsable" and a["sheet"] is False and a["thk_typ"] is None and a["confidence"] is None
    r = T.build_row("n", "chain", {"J1": a, "J2": T.resolve([ans()])})
    assert r["j1_parse"] == "unparsable" and r["j1_sheet"] is False and r["in_S"] is False and r["reason"] == "unparsable(j1)" and r["j2_parse"] == "ok"
    assert row_of(ans(), ans())["j1_parse"] == "ok"


def test_unparsable_once_and_then_good_uses_the_repeat_and_is_flagged():
    a = T.resolve(["Sure! here it is", ans(typ=2.5)])
    assert a["parse"] == "repeat" and a["thk_typ"] == 2.5
    r = T.build_row("n", "chain", {"J1": a, "J2": T.resolve([ans()])})
    assert r["j1_parse"] == "repeat" and r["in_S"] is True


def test_inconsistent_answer_records_are_refused():
    with pytest.raises(ValueError):
        T.resolve(["not json"])                       # the repeat is missing: the procedure has not finished
    with pytest.raises(ValueError):
        T.resolve([ans(), ans()])                     # a repeat although the first answer parsed
    with pytest.raises(ValueError):
        T.resolve(["x", "y", "z"])                    # at most ONE repeat
    with pytest.raises(ValueError):
        T.resolve([])


CONF = [0.8, 0.9, 1.0, 0.7999, 0.79, 0.0, 0.5, DROP, None, "0.9", "high", True, False, float("nan"), [0.9], {"v": 0.9}]


def conf_ok(c):
    return isinstance(c, (int, float)) and not isinstance(c, bool) and math.isfinite(c) and c >= 0.8


@pytest.mark.parametrize("c", CONF, ids=repr)
@pytest.mark.parametrize("which", [1, 2])
def test_confidence_of_each_model_is_needed_at_0_8_inclusive(c, which):
    other = ans(conf=0.9)
    r = row_of(ans(conf=c), other) if which == 1 else row_of(other, ans(conf=c))
    assert r["in_S"] is conf_ok(c)
    assert r["in_S_any"] is True and r["reason_any"] == ""                       # the class of 0.2 without the confidence condition
    if conf_ok(c):
        assert r["reason"] == "" and r["t_mm"] == r["t_any_mm"]
    else:
        assert r["reason"] == f"confidence_below_0.8(j{which})" and r["t_mm"] is None and r["t_any_mm"] is not None


def test_confidence_reason_names_both_models_and_in_S_any_keeps_its_own_numbers():
    r = row_of(ans(conf=0.5, typ=1.0, height=10.0, dim=40.0), ans(conf=DROP, typ=1.5, height=40.0, dim=90.0))
    assert r["reason"] == "confidence_below_0.8(j1,j2)" and r["in_S"] is False and r["in_S_any"] is True
    assert math.isclose(r["t_any_mm"], math.sqrt(1.5), rel_tol=1e-12) and r["H_any_mm"] == 20.0 and r["L_any_mm"] == 60.0
    assert r["t_mm"] is None and r["H_mm"] is None and r["L_mm"] is None
    assert r["j1_confidence"] == 0.5 and r["j2_confidence"] is None


def test_an_earlier_failing_condition_is_the_reason_when_the_confidence_is_low_too():
    r = row_of(ans(sheet=False, conf=0.1), ans(conf=0.1))
    assert r["reason"] == "sheet_false(j1)" and r["in_S_any"] is False


def oracle(a: dict, b: dict) -> tuple[bool, bool]:
    """(in_S_any, in_S) written independently from the declaration: 0.2 as written, and with A1's confidence of both models at least 0.8."""
    def num(x):
        return x if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0 else None
    pieces = []
    for m in (a, b):
        thk = m.get("thickness_mm") if isinstance(m.get("thickness_mm"), dict) else {}
        pieces.append((m.get("sheet") is True, m.get("air_under") is True, num(thk.get("typical")), num(m.get("piece_max_dimension_mm")), num(m.get("piece_max_height_mm"))))
    ok = all(p[0] and p[1] and p[2] is not None and p[3] is not None and p[4] is not None for p in pieces)
    if ok:
        t1, t2 = pieces[0][2], pieces[1][2]
        ok = t1 <= 8 and t2 <= 8 and max(t1, t2) / min(t1, t2) < 2
    conf = [m.get("confidence") if isinstance(m.get("confidence"), (int, float)) and not isinstance(m.get("confidence"), bool) else 0 for m in (a, b)]
    return ok, ok and all(c >= 0.8 for c in conf)


def test_rule_agrees_with_an_independent_oracle_on_a_grid():
    rng = random.Random(7)
    n = 0
    for _ in range(6000):
        pair = []
        for _m in range(2):
            typ = rng.choices([2.0, 1.5, 2.5, 3.0, 1.999, 7.999, 8.0, 8.001, 12.0, 0.5, None], weights=[8, 8, 8, 8, 2, 1, 1, 1, 1, 1, 1])[0]
            conf = rng.choices([0.8, 0.95, 0.79, 0.0, None], weights=[8, 8, 2, 1, 1])[0]
            raw = ans(sheet=rng.random() < 0.95, air=rng.choices([True, False, None], weights=[12, 1, 1])[0], typ=(DROP if typ is None else typ), conf=(DROP if conf is None else conf),
                      dim=rng.choices([50.0, 120.0, None], weights=[5, 5, 1])[0], height=rng.choices([6.0, 20.0, None], weights=[5, 5, 1])[0])
            pair.append(raw)
        r = row_of(*pair)
        want_any, want_s = oracle(json.loads(pair[0]), json.loads(pair[1]))
        assert (r["in_S_any"], r["in_S"]) == (want_any, want_s), pair
        assert (r["reason_any"] == "") == want_any and (r["reason"] == "") == want_s
        n += want_s
    assert 800 < n < 5000                                                 # the grid reaches the class and also stays out of it


# ------------------------------------------------------------------------------------------------------------------ parsing
def test_parse_accepts_a_json_object_and_one_code_fence_only():
    good = ans()
    assert T.parse_answer(good)["sheet"] is True
    assert T.parse_answer("  \n" + good + "\n\n")["sheet"] is True
    assert T.parse_answer("```json\n" + good + "\n```")["sheet"] is True
    assert T.parse_answer("```\n" + good + "```")["sheet"] is True
    for bad in ("", "   ", "Sure: " + good, good + " thanks", "[" + good + "]", "true", "3", "null", '"sheet"', "{broken", '{"air_under": true}', '{"sheet": "true"}', '{"sheet": 1}',
                '{"sheet": null}', "```json\n" + good, good + "\n```", None, 5):
        assert T.parse_answer(bad) is None, bad


def test_parse_reads_the_fields_as_far_as_they_are_usable():
    p = T.parse_answer('{"sheet": true, "air_under": "yes", "thickness_mm": {"low": "x", "typical": 2, "high": 3.5}, "piece_max_dimension_mm": 80, "piece_max_height_mm": null, "confidence": 1}')
    assert p == dict(sheet=True, air_under=None, thk_low=None, thk_typ=2.0, thk_high=3.5, dim_mm=80.0, height_mm=None, confidence=1.0)
    huge = T.parse_answer('{"sheet": true, "piece_max_dimension_mm": 1' + "0" * 400 + ', "piece_max_height_mm": 1e999}')
    assert huge["dim_mm"] is None and huge["height_mm"] is None


# ------------------------------------------------------------------------------------------------------------------ the name stage
def write_csv(path, header, rows):
    import csv
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def test_names_are_read_from_the_name_column_only(tmp_path):
    write_csv(tmp_path / "a.csv", ["scene", "volume_ml", "name", "height_med_mm"], [["s1", "NOT-A-NUMBER", "pizza", "\x07BOOM"], ["s2", "1e", "apple", "12,5"], ["s3", "--", "pizza", "x"]])
    values, empty = T.read_column(tmp_path / "a.csv", "name")
    assert values == ["pizza", "apple", "pizza"] and empty == 0
    # the other columns would raise if they were parsed as numbers
    for bad in ("NOT-A-NUMBER", "\x07BOOM", "12,5"):
        with pytest.raises(ValueError):
            float(bad)


def test_names_are_used_as_written_with_surrounding_white_space_stripped(tmp_path):
    write_csv(tmp_path / "a.csv", ["id", "name"], [[1, "  Tortilla Chips "], [2, "tortilla chips"], [3, "a  b"], [4, ""], [5, "   "], [6, "\tcheese, sliced\n"], [7, "Z"], [8, "apple"]])
    values, empty = T.read_column(tmp_path / "a.csv", "name")
    assert values == ["Tortilla Chips", "tortilla chips", "a  b", "cheese, sliced", "Z", "apple"] and empty == 2


def test_read_column_short_rows_bom_gzip_and_header_errors(tmp_path):
    import gzip
    p = tmp_path / "b.csv.gz"
    with gzip.open(p, "wt", encoding="utf-8-sig", newline="") as f:
        f.write("a,name,c\r\n1,kiwi,2\r\n3\r\n4,mango,5\r\n")
    assert T.read_column(p, "name") == (["kiwi", "mango"], 1)
    write_csv(tmp_path / "c.csv", ["a", "b"], [[1, 2]])
    with pytest.raises(ValueError):
        T.read_column(tmp_path / "c.csv", "name")
    write_csv(tmp_path / "d.csv", ["name", "name"], [[1, 2]])
    with pytest.raises(ValueError):
        T.read_column(tmp_path / "d.csv", "name")
    (tmp_path / "e.csv").write_text("")
    with pytest.raises(ValueError):
        T.read_column(tmp_path / "e.csv", "name")


def synthetic_root(tmp_path):
    import gzip
    root = tmp_path / "repo"
    (root / "results/fullplates/stage3").mkdir(parents=True)
    (root / "results/fullplates/stage2").mkdir(parents=True)
    with gzip.open(root / T.TRUTH_SOURCE[0], "wt", encoding="utf-8", newline="") as f:
        f.write("scene,volume_ml,x,x2,x3,x4,x5,x6,name\ns1,WRONG,,,,,,,pizza\ns2,WRONG,,,,,,,tortilla chips\ns3,WRONG,,,,,,,apple\ns4,WRONG,,,,,,,pizza\n")
    for rel, names in zip((c[0] for c in T.CHAIN_SOURCES), (["tortilla chips", "chips", "zucchini"], ["chips", "apple", "banana"], ["banana", "Apple"])):
        write_csv(root / rel, ["scene", "gt_name", "volume_ml", "item_name"], [[f"s{i}", "NOT A NAME", "BOOM", n] for i, n in enumerate(names)])
    return root


def test_collect_names_sources_order_and_stats(tmp_path):
    rows, st = T.collect_names(synthetic_root(tmp_path))
    assert [(r["name"], r["sources"]) for r in rows] == [("Apple", "chain"), ("apple", "truth|chain"), ("banana", "chain"), ("chips", "chain"), ("pizza", "truth"), ("tortilla chips", "truth|chain"),
                                                         ("zucchini", "chain")]
    assert st["n_names"] == 7 and st["by_sources"] == {"chain": 4, "truth": 1, "truth|chain": 2}
    assert st["files"][T.TRUTH_SOURCE[0]]["distinct"] == 3 and st["files"][T.CHAIN_SOURCES[0][0]]["column"] == "item_name"


def test_names_csv_round_trip_and_cmd_names(tmp_path):
    root = synthetic_root(tmp_path)
    out = tmp_path / "names.csv"
    args = T.build_parser().parse_args(["names", "--root", str(root), "--out", str(out)])
    assert T.cmd_names(args, log=lambda *a: None) == 0
    rows = T.read_names(out)
    assert rows == T.collect_names(root)[0]
    assert out.read_bytes().startswith(b"name,sources\n") and b"\r" not in out.read_bytes()
    out.write_text("name,sources\na,truth\na,chain\n")
    with pytest.raises(ValueError):
        T.read_names(out)
    out.write_text("n,s\na,truth\n")
    with pytest.raises(ValueError):
        T.read_names(out)


@pytest.mark.skipif(not all((ROOT / rel).exists() for rel, _ in (T.TRUTH_SOURCE,) + T.CHAIN_SOURCES), reason="the committed name sources are not present")
def test_the_committed_names_file_is_the_pure_rebuild_from_the_committed_sources():
    if not T.NAMES_CSV.exists():
        pytest.skip("names.csv not written yet")
    rows, _ = T.collect_names(ROOT)
    assert T.read_names(T.NAMES_CSV) == rows


# ------------------------------------------------------------------------------------------------------------------ the request
@pytest.mark.parametrize("name", ["tortilla chips", 'he said "chips"', "crème brûlée", "a, b", "x {name} y"])
@pytest.mark.parametrize("judge,model", [("J1", "gpt-6-luna"), ("J2", "gpt-6.2-sol")])
def test_a_request_body_is_the_prompt_and_the_name_and_nothing_else(world, name, judge, model):
    api = FakeApi()
    out = asker_of(world, api).ask_one(name, judge)
    assert len(api.calls) == 1 and out["live"] == 1
    c = api.calls[0]
    assert c["body"] == expected_body(model, name)                                      # exact equality: no key, no path, no scene id, no instruction, no temperature
    assert c["url"].endswith("/responses") and set(k.lower() for k in c["headers"]) == {"content-type", "authorization"}
    assert "temperature" not in c["body"] and c["body"]["reasoning"] == {"effort": "low"}
    rest = c["wire"].decode().replace(json.dumps(T.render_prompt(name))[1:-1], "")
    for forbidden in ("/home", "results", "scene", "s99", "fullplates", "Thesis", "path", "volume", "mesh", "openai.env", "sk-", "thinprior", "project"):
        assert forbidden not in rest


def test_the_saved_request_holds_nothing_more_and_no_key_is_written_anywhere(world, capsys):
    api = FakeApi()
    asker = asker_of(world, api)
    asker.ask_one("tortilla chips", "J1")
    asker.ask_one("tortilla chips", "J2")
    root, cache = world
    files = [p for p in root.rglob("*") if p.is_file()]
    assert len([p for p in files if p.name != "ledger.jsonl"]) == 2
    for p in files:
        data = p.read_bytes()
        assert FAKE_KEY.encode() not in data and b"sk-proj" not in data and b"Bearer" not in data, p
    rec = json.loads(next(p for p in files if p.name != "ledger.jsonl").read_text())
    assert rec["meta"]["backend"] == "openai-responses-thinprior-v1" and rec["meta"]["effort"] == "low" and "temperature" in rec["meta"] and rec["meta"]["store"] is False
    saved = dict(rec["request"])
    saved.pop("messages")
    assert saved in (expected_body("gpt-6-luna", "tortilla chips"), expected_body("gpt-6.2-sol", "tortilla chips"))
    ledger = (cache / "ledger.jsonl").read_text()
    assert "tortilla" not in ledger and FAKE_KEY not in ledger and all(json.loads(x)["tag"].startswith("thin:") for x in ledger.splitlines())
    out = capsys.readouterr()
    assert FAKE_KEY not in out.out + out.err


def test_the_key_is_read_only_when_a_request_has_to_be_sent(world, monkeypatch):
    calls = []
    monkeypatch.setattr(NJ, "load_key", lambda: calls.append(1) or FAKE_KEY)
    api = FakeApi()
    root, cache = world
    asker = T.Asker(cache_dir=cache, ledger_root=root, opener=api)            # no key given: it must be read from the key file, and only now
    assert calls == []
    asker.ask_one("pizza", "J1")
    assert calls == [1] and len(api.calls) == 1
    asker2 = T.Asker(cache_dir=cache, ledger_root=root, opener=api)
    out = asker2.ask_one("pizza", "J1")                                       # the cache answers: no key, no network
    assert calls == [1] and len(api.calls) == 1 and out["live"] == 0 and asker2.peek("pizza", "J1") == out["raws"]


def test_the_environment_key_is_never_used(world, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-proj-FROMTHEENVIRONMENT0000000000000000000000")
    seen = []
    monkeypatch.setattr(NJ, "load_key", lambda: seen.append(1) or FAKE_KEY)
    api = FakeApi()
    root, cache = world
    T.Asker(cache_dir=cache, ledger_root=root, opener=api).ask_one("pizza", "J2")
    assert seen == [1] and "FROMTHEENVIRONMENT" not in api.calls[0]["headers"]["Authorization"]
    with pytest.raises(SystemExit):
        T.ThinBackend("gpt-6-luna", api_key=None)


def test_an_error_text_never_carries_the_key(world):
    leaky = http_error(403, ('{"error": {"message": "Incorrect key ' + FAKE_KEY + ' for the project"}}').encode())
    api = FakeApi(answer=lambda m, n, k: leaky)
    with pytest.raises(T.ApiError) as ei:
        asker_of(world, api).ask_one("pizza", "J1")
    assert FAKE_KEY not in str(ei.value) and "sk-proj" not in str(ei.value) and ei.value.status == 403


def test_the_module_reads_no_environment_and_has_one_place_that_reads_the_key():
    src = Path(T.__file__).read_text()
    assert "os.environ" not in src and "getenv" not in src and "import os" not in src
    assert src.count("NJ.load_key()") == 1                                       # the key policy of the naming study, imported, in one place
    assert "openai.env" not in src and "Desktop" not in src and "api_key=key" in src


def test_the_judges_are_the_registered_ones():
    assert T.JUDGES == {"J1": "gpt-6-luna", "J2": "gpt-6.2-sol"} and T.EFFORT == "low" and T.TEMPERATURE is None
    T.check_registration()


def test_a_judge_that_is_not_the_registered_one_is_refused(monkeypatch):
    roles = NJ.load_judges()
    for role, key, value in (("J1", "model", "gpt-6.1-terra"), ("J2", "model", "gpt-6-luna"), ("J1", "effort", "high")):
        bad = json.loads(json.dumps(roles))
        bad[role][key] = value
        monkeypatch.setattr(NJ, "load_judges", lambda bad=bad: bad)
        with pytest.raises(RuntimeError):
            T.check_registration()


# ------------------------------------------------------------------------------------------------------------------ the repeat and the cache
def test_the_repeat_is_a_request_of_its_own_and_only_one(world):
    api = FakeApi(answer=by_name({"x": (["garbage", ans(typ=2.5)], [ans()]), "y": (["no", "still no", ans()], [ans()])}))
    a = asker_of(world, api)
    out = a.ask_one("x", "J1")
    assert out["raws"] == ["garbage", ans(typ=2.5)] and out["live"] == 2 and len(api.by("gpt-6-luna")) == 2
    assert api.by("gpt-6-luna")[0]["body"] == api.by("gpt-6-luna")[1]["body"]            # the same request body goes out twice: the repeat is not served from the cache
    out = a.ask_one("y", "J1")
    assert out["raws"] == ["no", "still no"] and out["live"] == 2 and len(api.by("gpt-6-luna")) == 4      # never a third try
    assert len([p for p in world[1].rglob("*.json")]) == 4
    assert T.resolve(out["raws"])["parse"] == "unparsable"


def test_a_good_first_answer_is_not_repeated(world):
    api = FakeApi()
    out = asker_of(world, api).ask_one("pizza", "J2")
    assert len(out["raws"]) == 1 and len(api.calls) == 1


def test_cache_first_a_second_run_sends_nothing(world):
    api = FakeApi(answer=by_name({"x": (["garbage", ans()], [ans()]), "y": ([ans()], [ans(sheet=False)])}))
    a = asker_of(world, api)
    s = a.run(["x", "y"], log=lambda *m: None)
    n = len(api.calls)
    assert s["stopped"] is None and s["answered"] == 4 and s["repeats"] == 1 and n == 5
    assert asker_of(world, api).pending(["x", "y"]) == []
    s2 = asker_of(world, api).run(["x", "y"], log=lambda *m: None)
    assert s2["pending"] == 0 and len(api.calls) == n


def test_the_model_ids_the_api_returned_are_kept_and_a_substituted_model_is_refused(world):
    api = FakeApi(returned=lambda m: m + "-2026-11-01")
    a = asker_of(world, api)
    a.ask_one("pizza", "J1")
    assert a.responses("pizza", "J1")[0]["model"] == "gpt-6-luna-2026-11-01"
    api2 = FakeApi(returned=lambda m: "gpt-6.1-terra")
    root = world[0].parent / "other"
    cache = root / "thinprior" / "llm_cache"
    cache.mkdir(parents=True)
    with pytest.raises(T.ModelMismatch):
        T.Asker(cache_dir=cache, ledger_root=root, opener=api2, key=FAKE_KEY).ask_one("pizza", "J1")


def test_a_transient_server_error_is_retried_inside_the_client(world):
    state = {"n": 0}

    def flaky(model, name, n):
        state["n"] += 1
        return http_error(500) if state["n"] == 1 else ans()
    api = FakeApi(answer=flaky)
    out = asker_of(world, api).ask_one("pizza", "J1")
    assert len(out["raws"]) == 1 and len(api.calls) == 2


# ------------------------------------------------------------------------------------------------------------------ caps
@pytest.mark.parametrize("stage,proj,est,k", [
    (0.0, 0.0, [0.5, 0.5, 0.5], 3), (0.0, 0.0, [0.5, 0.5, 0.5, 0.5], 3), (0.0, 0.0, [0.5, 0.5, 0.5, 0.5, 0.5], 3), (1.5, 0.0, [0.5], 0), (1.5, 0.0, [0.4999], 1), (1.5, 0.0, [0.25, 0.25], 1),
    (0.0, 69.5, [0.5], 0), (0.0, 69.5, [0.4999], 1), (0.0, 69.0, [0.4, 0.4, 0.4], 2), (2.5, 0.0, [0.0], 0), (0.0, 70.0, [0.0], 0), (0.0, 0.0, [], 0), (0.0, 0.0, [1.0, 1.0], 1), (0.0, 0.0, [1.0, 0.5], 2)])
def test_budget_is_strict_at_both_caps(stage, proj, est, k):
    assert T.budget(stage, proj, est, 2.0, 70.0) == k


def test_budget_defaults_are_the_declared_caps():
    assert T.STAGE_CAP_USD == 2.00 and T.PROJECT_STOP_USD == 70.0
    assert T.budget(1.99, 0.0, [0.0099]) == 1 and T.budget(1.99, 0.0, [0.01]) == 0 and T.budget(0.0, 69.99, [0.0099]) == 1 and T.budget(0.0, 69.99, [0.01]) == 0


def test_the_stage_cap_stops_a_batch_and_nothing_more_is_sent(world):
    root, cache = world
    seed_ledger(cache / "ledger.jsonl", 1.99)
    api = FakeApi()
    s = asker_of(world, api).run(NAMES5, log=lambda *m: None)
    assert s["stopped"].startswith("budget") and len(api.calls) == 1 and api.calls[0]["body"]["model"] == "gpt-6-luna"          # the cheap call fits under 2.00, the dear one does not
    seed_ledger(cache / "ledger.jsonl", 0.02)
    api2 = FakeApi()
    s = asker_of(world, api2).run(NAMES5, log=lambda *m: None)
    assert s["stopped"].startswith("budget") and api2.calls == []


def test_a_call_is_refused_at_the_cap_even_inside_a_batch(world):
    api = FakeApi(tokens=lambda m: (0, 800000 if m == "gpt-6-luna" else 40000))        # every call costs 0.40 USD, far above the estimate
    s = asker_of(world, api).run([f"n{i}" for i in range(12)], batch_names=1, workers=1, log=lambda *m: None)
    spent = asker_of(world, api).stage_total()
    assert spent == pytest.approx(2.0) and s["stopped"].startswith("budget") and len(api.calls) == 5 and s["batches"] == 3        # the ledger reaches 2.00 USD with the fifth call: the sixth is not sent
    assert len(s["failures"]) == 1 and s["failures"][0]["error"].startswith("BudgetStop")


def test_a_single_call_is_refused_by_its_own_estimate_close_to_the_stage_cap(world):
    root, cache = world
    seed_ledger(cache / "ledger.jsonl", 1.99)
    api = FakeApi()
    a = asker_of(world, api)
    with pytest.raises(T.BudgetStop):
        a.ask_one("pizza", "J2")                      # the worst case of a gpt-6.2-sol call (about 0.06 USD) would take the ledger past 2.00; the client's own input-only check would let it pass
    assert api.calls == []
    out = a.ask_one("pizza", "J1")                    # the worst case of a gpt-6-luna call (about 0.003 USD) fits
    assert out["live"] == 1 and len(api.calls) == 1


def test_a_single_call_is_refused_by_its_own_estimate_close_to_the_project_stop(world):
    root, cache = world
    seed_ledger(root / "namer2" / "llm_cache" / "ledger.jsonl", 69.99, n=3)
    api = FakeApi()
    a = asker_of(world, api)
    with pytest.raises(T.BudgetStop):
        a.ask_one("pizza", "J2")
    assert api.calls == []
    assert a.ask_one("pizza", "J1")["live"] == 1 and len(api.calls) == 1


def test_the_batch_is_trimmed_before_anything_of_it_is_sent_and_in_every_batch_not_only_the_first(world):
    root, cache = world
    seed_ledger(cache / "ledger.jsonl", 1.9)
    api = FakeApi()                                                                       # cheap calls: the per-call guard never fires, only the estimate of the batch does
    s = asker_of(world, api).run([f"n{i:02d}" for i in range(12)], batch_names=8, workers=1, log=lambda *m: None)
    est1, est2 = asker_of(world, api).per_call_usd("J1"), asker_of(world, api).per_call_usd("J2")
    assert est1 + est2 < 0.1 and est1 + est2 + est1 + est2 > 0.1                          # the first batch (one name) fits whole, the second does not
    cum, k = 0.0, 0
    for e in [est1, est2] * 8:
        cum += e
        if 1.9 + cum < 2.0:
            k += 1
    assert 2 < 2 + k < 16 and len(api.calls) == 2 + k and s["batches"] == 2 and s["stopped"].startswith("budget") and s["failures"] == []


def test_the_project_cap_stops_at_70_usd_from_the_ledgers_found(world):
    root, cache = world
    seed_ledger(root / "namer2" / "llm_cache" / "ledger.jsonl", 40.0, n=4)
    seed_ledger(root / "mf3d" / "easy_llm" / "llm_cache" / "ledger.jsonl", 29.99, n=3)
    assert T.project_report(root, extra=[cache / "ledger.jsonl"])["total_usd"] == pytest.approx(69.99)
    api = FakeApi()
    s = asker_of(world, api).run(["a", "b"], log=lambda *m: None)
    assert s["stopped"].startswith("budget") and len(api.calls) == 1                                  # only the cheap call fits under 70.00
    seed_ledger(root / "x" / "llm_cache" / "ledger.jsonl", 0.01)
    api2 = FakeApi()
    assert asker_of(world, api2).run(["c"], log=lambda *m: None)["stopped"].startswith("budget") and api2.calls == []


def test_project_report_lists_every_ledger_found_and_this_stage_once(world):
    root, cache = world
    seed_ledger(root / "namer2" / "llm_cache" / "ledger.jsonl", 7.5, n=3)
    seed_ledger(root / "tmp_keep" / "kcalpath" / "llm_cache" / "ledger.jsonl", 4.25, n=2)
    seed_ledger(cache / "ledger.jsonl", 0.5)
    (root / "namejudge" / "llm_cache").mkdir(parents=True)
    (root / "namejudge" / "llm_cache" / "ledger.jsonl").write_text('{"usd": 0.25}\nnot json\n\n{"usd": 0.25}\n')
    rep = T.project_report(root, extra=[cache / "ledger.jsonl"])
    assert [r[0] for r in rep["ledgers"]] == ["namejudge/llm_cache/ledger.jsonl", "namer2/llm_cache/ledger.jsonl", "thinprior/llm_cache/ledger.jsonl", "tmp_keep/kcalpath/llm_cache/ledger.jsonl"]
    assert [r[1] for r in rep["ledgers"]] == [2, 3, 1, 2] and rep["total_usd"] == pytest.approx(0.5 + 7.5 + 4.25 + 0.5)
    text = T.project_lines(rep)
    assert "TOTAL 12.750000 USD" in text and "70 USD" in text


def test_the_estimate_is_the_worst_case_first_and_the_measured_mean_after_ten_calls(world):
    root, cache = world
    a = asker_of(world, FakeApi())
    worst1, worst2 = a.per_call_usd("J1"), a.per_call_usd("J2")
    assert worst1 == pytest.approx((len(T.PROMPT) / 3.2 + 40) * 0.10e-6 + 6000 * 0.50e-6) and worst2 == pytest.approx((len(T.PROMPT) / 3.2 + 40) * 2.0e-6 + 6000 * 10e-6)
    for i in range(9):
        seed_ledger(cache / "ledger.jsonl", 0.004, model="gpt-6.2-sol-x")
    with open(cache / "ledger.jsonl", "a") as f:
        for i in range(9):
            f.write(json.dumps({"model": "gpt-6.2-sol-x", "tag": "thin:J2:a1", "usd": 0.004}) + "\n")
    assert a.per_call_usd("J2") == worst2                                                  # 9 measured calls of the stage are not enough, and calls of other tags do not count
    with open(cache / "ledger.jsonl", "a") as f:
        f.write(json.dumps({"model": "gpt-6.2-sol-x", "tag": "thin:J2:a2", "usd": 0.004}) + "\n")
    assert a.per_call_usd("J2") == pytest.approx(1.5 * 0.004)
    assert a.per_call_usd("J1") == worst1


# ------------------------------------------------------------------------------------------------------------------ errors
@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_a_refused_model_or_a_gated_error_stops_at_once_and_is_reported(world, code):
    api = FakeApi(answer=lambda m, n, k: http_error(code))
    s = asker_of(world, api).run(NAMES5, log=lambda *m: None)
    assert s["stopped"].startswith(f"API error {code}") and len(api.calls) == 2 and all(f["status"] == code for f in s["failures"])
    assert s["answered"] == 0 and s["batches"] == 1


def test_the_first_batch_is_one_name_so_a_refused_model_costs_nothing(world):
    api = FakeApi(answer=lambda m, n, k: http_error(403) if m == "gpt-6.2-sol" else ans())
    s = asker_of(world, api).run(NAMES5, log=lambda *m: None)
    assert len(api.calls) == 2 and {c["body"]["model"] for c in api.calls} == {"gpt-6-luna", "gpt-6.2-sol"} and s["stopped"] and s["answered"] == 1


def test_a_failure_in_the_first_batch_stops_the_run_before_more_is_spent(world):
    api = FakeApi(answer=lambda m, n, k: http_error(503) if m == "gpt-6.2-sol" else ans())
    s = asker_of(world, api).run(NAMES5, log=lambda *m: None)
    assert s["stopped"].startswith("a call of the first batch failed") and s["answered"] == 1 and len(s["failures"]) == 1 and s["failures"][0]["status"] == 503
    assert {c["name"] for c in api.calls} == {NAMES5[0]} and s["batches"] == 1


def test_a_whole_failing_batch_stops_the_run(world):
    def f(model, name, n):
        return ans() if name == "n00" else http_error(500)
    api = FakeApi(answer=f)
    names = [f"n{i:02d}" for i in range(12)]
    s = asker_of(world, api).run(names, batch_names=4, workers=2, log=lambda *m: None)
    assert s["stopped"].startswith("every one of the 8 calls") and s["batches"] == 2 and s["answered"] == 2 and len(s["failures"]) == 8
    assert s["unfinished"] == len(names) * 2 - 2 - 8


def test_a_lone_transient_failure_is_reported_and_the_rerun_finishes(world):
    state = {"bad": True}

    def f(model, name, n):
        if name == "n03" and model == "gpt-6.2-sol" and state["bad"]:
            return http_error(503)
        return ans()
    api = FakeApi(answer=f)
    names = [f"n{i:02d}" for i in range(6)]
    s = asker_of(world, api).run(names, batch_names=3, workers=1, log=lambda *m: None)
    assert s["stopped"] is None and s["answered"] == 11 and len(s["failures"]) == 1 and s["failures"][0]["status"] == 503
    state["bad"] = False
    n = len(api.calls)
    s2 = asker_of(world, api).run(names, log=lambda *m: None)
    assert s2["pending"] == 1 and s2["answered"] == 1 and len(api.calls) == n + 1


def test_cmd_ask_dry_run_sends_nothing_and_reads_no_key(world, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(NJ, "load_key", lambda: (_ for _ in ()).throw(AssertionError("the key must not be read")))
    names = tmp_path / "names.csv"
    T.write_names(names, names_rows())
    api = FakeApi()
    args = T.build_parser().parse_args(["ask", "--names", str(names), "--dry-run"])
    rc = T.cmd_ask(args, asker=T.Asker(cache_dir=world[1], ledger_root=world[0], opener=api))
    out = capsys.readouterr().out
    assert rc == 0 and api.calls == [] and "dry run" in out and "project total from the ledgers found" in out and "10 pairs" in out


def test_cmd_ask_prints_the_project_total_before_the_first_call_and_returns_codes(world, tmp_path, capsys):
    names = tmp_path / "names.csv"
    T.write_names(names, names_rows())
    seed_ledger(world[0] / "namer2" / "llm_cache" / "ledger.jsonl", 12.5)
    api = FakeApi()
    args = T.build_parser().parse_args(["ask", "--names", str(names), "--workers", "1"])
    rc = T.cmd_ask(args, asker=asker_of(world, api))
    out = capsys.readouterr().out
    assert rc == 0 and len(api.calls) == 10 and out.index("TOTAL 12.500000 USD") < out.index("batch 1:") and FAKE_KEY not in out
    seed_ledger(world[1] / "ledger.jsonl", 2.5)
    rc = T.cmd_ask(T.build_parser().parse_args(["ask", "--names", str(names)]), asker=asker_of(world, FakeApi()))
    assert rc == 0                                                                           # everything is cached: nothing to send, nothing refused
    names2 = tmp_path / "names2.csv"
    T.write_names(names2, names_rows(["brand new"]))
    api3 = FakeApi()
    rc = T.cmd_ask(T.build_parser().parse_args(["ask", "--names", str(names2)]), asker=asker_of(world, api3))
    assert rc == 3 and api3.calls == []


# ------------------------------------------------------------------------------------------------------------------ answers, table, check
def run_world(world, tmp_path, mapping=None, names=NAMES5):
    api = FakeApi(answer=by_name(mapping) if mapping else None)
    asker = asker_of(world, api)
    assert asker.run(names, workers=1, log=lambda *m: None)["stopped"] is None
    nm, an = tmp_path / "names.csv", tmp_path / "prior_answers.jsonl"
    T.write_names(nm, names_rows(names))
    T.write_jsonl(an, T.export_answers(names, asker))
    return api, asker, nm, an


MAP5 = {"apple": (ans(sheet=False), ans(sheet=False)), "tortilla chips": (ans(typ=1.6, height=14.0, dim=70.0), ans(typ=2.0, height=20.0, dim=80.0)), "pizza": (ans(sheet=False), ans()),
        "x y": (["junk", ans(typ=1.0, conf=0.6)], ans(typ=1.2)), "Z": (["junk", "junk"], ans())}


def table_args(tmp_path, nm, an, *extra):
    return T.build_parser().parse_args(["table", "--names", str(nm), "--answers", str(an), "--out", str(tmp_path / "prior_table.csv"), "--meta", str(tmp_path / "prior_meta.json"), *extra])


def test_the_answers_file_holds_name_judge_model_attempt_and_raw_only(world, tmp_path):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    recs = [json.loads(x) for x in an.read_text().splitlines()]
    assert all(set(r) == {"name", "judge", "model", "attempt", "raw"} for r in recs) and len(recs) == 10 + 2
    assert [(r["name"], r["judge"], r["attempt"]) for r in recs] == sorted((r["name"], r["judge"], r["attempt"]) for r in recs)
    assert sum(1 for r in recs if r["attempt"] == 2) == 2 and {r["model"] for r in recs} == {"gpt-6-luna", "gpt-6.2-sol"}
    text = an.read_text()
    assert FAKE_KEY not in text and "/home" not in text and "Bearer" not in text
    assert T.read_answers(an)[("Z", "J1")] == {1: "junk", 2: "junk"}


def test_the_table_is_a_pure_function_of_the_names_and_the_answers(world, tmp_path, capsys):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    rows = T.build_table(T.read_names(nm), T.read_answers(an))
    by = {r["name"]: r for r in rows}
    assert [r["name"] for r in rows] == sorted(NAMES5) and by["tortilla chips"]["in_S"] and by["tortilla chips"]["j1_parse"] == "ok"
    assert by["x y"]["j1_parse"] == "repeat" and by["x y"]["in_S_any"] and not by["x y"]["in_S"] and by["x y"]["reason"] == "confidence_below_0.8(j1)"
    assert by["Z"]["j1_parse"] == "unparsable" and by["Z"]["reason"] == "unparsable(j1)" and by["pizza"]["reason"] == "sheet_false(j1)"
    data = T.table_bytes(rows)
    lines = data.decode().splitlines()
    assert lines[0] == ",".join(T.COLUMNS) and len(lines) == 6 and b"\r" not in data
    cells = next(l for l in lines if l.startswith("tortilla chips,")).split(",")
    assert cells[2:11] == ["true", "true", "1", "1.6", "3", "70", "14", "0.9", "ok"] and cells[20:] == ["true", "1.78885438", "16.7332005", "74.8331477", "", "true", "1.78885438", "16.7332005", "74.8331477", ""]
    # a different order of the answers gives the same table
    recs = an.read_text().splitlines()
    random.Random(3).shuffle(recs)
    (tmp_path / "shuffled.jsonl").write_text("\n".join(recs) + "\n")
    assert T.table_bytes(T.build_table(T.read_names(nm), T.read_answers(tmp_path / "shuffled.jsonl"))) == data


def test_table_check_rebuilds_from_the_answers_and_compares_the_sha256(world, tmp_path, capsys):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    assert T.cmd_table(table_args(tmp_path, nm, an), asker=asker, log=lambda *m: None) == 0
    tab, meta = tmp_path / "prior_table.csv", tmp_path / "prior_meta.json"
    assert T.cmd_table(table_args(tmp_path, nm, an, "--check"), log=print) == 0
    assert "OK" in capsys.readouterr().out
    # 1. an answer is altered so that the class changes: the rebuilt table differs
    recs = [json.loads(x) for x in an.read_text().splitlines()]
    for r in recs:
        if r["name"] == "pizza" and r["judge"] == "J1":
            r["raw"] = ans()
    T.write_jsonl(tmp_path / "altered.jsonl", recs)
    assert T.cmd_table(table_args(tmp_path, nm, tmp_path / "altered.jsonl", "--check"), log=lambda *m: None) == 1
    # 2. a cell of the table is altered
    good = tab.read_bytes()
    tab.write_bytes(good.replace(b"1.78885438", b"1.78885439", 1))
    assert T.cmd_table(table_args(tmp_path, nm, an, "--check"), log=lambda *m: None) == 1
    tab.write_bytes(good)
    # 3. the sha256 recorded in the meta is altered
    m = json.loads(meta.read_text())
    m["table_sha256"] = "0" * 64
    meta.write_text(json.dumps(m))
    assert T.cmd_table(table_args(tmp_path, nm, an, "--check"), log=lambda *m: None) == 1
    # 4. the table is missing
    tab.unlink()
    assert T.cmd_table(table_args(tmp_path, nm, an, "--check"), log=lambda *m: None) == 1


def test_table_refuses_incomplete_or_foreign_answers(world, tmp_path):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    recs = [json.loads(x) for x in an.read_text().splitlines()]
    with pytest.raises(ValueError):
        T.build_table(T.read_names(nm), {k: v for k, v in T.read_answers(an).items() if k != ("apple", "J2")})
    foreign = T.read_answers(an)
    foreign[("not listed", "J1")] = {1: ans()}
    with pytest.raises(ValueError):
        T.build_table(T.read_names(nm), foreign)
    gap = T.read_answers(an)
    gap[("Z", "J1")] = {1: "junk", 3: "junk"}
    with pytest.raises(ValueError):
        T.build_table(T.read_names(nm), gap)
    bad = [dict(r) for r in recs]
    bad[0]["extra"] = 1
    T.write_jsonl(tmp_path / "bad.jsonl", bad)
    with pytest.raises(ValueError):
        T.read_answers(tmp_path / "bad.jsonl")
    dup = recs + [recs[0]]
    T.write_jsonl(tmp_path / "dup.jsonl", dup)
    with pytest.raises(ValueError):
        T.read_answers(tmp_path / "dup.jsonl")
    wrong = [dict(r) for r in recs]
    wrong[0]["model"] = "gpt-6.1-terra"
    T.write_jsonl(tmp_path / "wrong.jsonl", wrong)
    with pytest.raises(ValueError):
        T.read_answers(tmp_path / "wrong.jsonl")
    with pytest.raises(ValueError):
        T.export_answers(["never asked"], asker)


def test_the_meta_records_the_run_as_the_cache_and_the_ledger_say(world, tmp_path):
    api = FakeApi(answer=by_name(MAP5), returned=lambda m: m + "-2026-11-01")
    asker = asker_of(world, api)
    asker.run(NAMES5, workers=1, log=lambda *m: None)
    nm, an = tmp_path / "names.csv", tmp_path / "prior_answers.jsonl"
    T.write_names(nm, names_rows())
    T.write_jsonl(an, T.export_answers(NAMES5, asker))
    assert T.cmd_table(table_args(tmp_path, nm, an), asker=asker, log=lambda *m: None) == 0
    meta = json.loads((tmp_path / "prior_meta.json").read_text())
    assert meta["judges"] == {"J1": {"requested": "gpt-6-luna", "returned": {"gpt-6-luna-2026-11-01": 7}}, "J2": {"requested": "gpt-6.2-sol", "returned": {"gpt-6.2-sol-2026-11-01": 5}}}
    assert meta["prompt_sha256"] == hashlib.sha256(declared_prompt(doc_text()).encode()).hexdigest() and meta["reasoning_effort"] == "low" and "not sent" in meta["temperature"]
    assert meta["table_sha256"] == hashlib.sha256((tmp_path / "prior_table.csv").read_bytes()).hexdigest() and meta["answers_sha256"] == hashlib.sha256(an.read_bytes()).hexdigest()
    assert meta["names_sha256"] == hashlib.sha256(nm.read_bytes()).hexdigest() and meta["module_sha256"] == hashlib.sha256(Path(T.__file__).read_bytes()).hexdigest()
    c = meta["counts"]
    assert c["names"] == 5 and c["in_S"] == 1 and c["in_S_any"] == 2 and c["in_S_any_not_S"] == 1 and c["j1_parse"] == {"ok": 3, "repeat": 1, "unparsable": 1} and c["sheet_disagree"] == 2
    assert meta["cost"]["real_calls"] == len(api.calls) == 12 and meta["cost"]["total_usd"] == pytest.approx(asker.stage_total(), abs=1e-6) and meta["cost"]["stage_cap_usd"] == 2.0
    assert meta["dates"]["first_call_utc"] <= meta["dates"]["last_call_utc"] and meta["dates"]["table_built"][:2] == "20"
    assert meta["class_rule"]["thickness_typical_max_mm_inclusive"] == 8.0 and meta["class_rule"]["typical_ratio_below_exclusive"] == 2.0 and meta["class_rule"]["confidence_min_inclusive"] == 0.8
    assert meta["declaration_sha256"] == DECL_SHA and meta["amendment_a1_sha256"] == AMEND_SHA and meta["stop_reasons"] == {"end_turn": 12}


def test_a_frozen_table_and_meta_are_not_overwritten(world, tmp_path):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    assert T.cmd_table(table_args(tmp_path, nm, an), asker=asker, log=lambda *m: None) == 0
    marked = json.loads((tmp_path / "prior_meta.json").read_text())
    marked["marker"] = "the meta of the freeze"
    (tmp_path / "prior_meta.json").write_text(json.dumps(marked))
    meta_before = (tmp_path / "prior_meta.json").read_bytes()
    assert T.cmd_table(table_args(tmp_path, nm, an), asker=asker, log=lambda *m: None) == 0
    assert (tmp_path / "prior_meta.json").read_bytes() == meta_before                          # the meta of the freeze (its dates) stays
    recs = [json.loads(x) for x in an.read_text().splitlines()]
    for r in recs:
        if r["name"] == "pizza" and r["judge"] == "J1":
            r["raw"] = ans()
    T.write_jsonl(an, recs)
    tab_before = (tmp_path / "prior_table.csv").read_bytes()
    assert T.cmd_table(table_args(tmp_path, nm, an), asker=asker, log=lambda *m: None) == 1
    assert (tmp_path / "prior_table.csv").read_bytes() == tab_before


def test_load_table_restores_the_types(world, tmp_path):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    rows = T.build_table(T.read_names(nm), T.read_answers(an))
    (tmp_path / "t.csv").write_bytes(T.table_bytes(rows))
    back = T.load_table(tmp_path / "t.csv")
    r = back["tortilla chips"]
    assert r["in_S"] is True and r["in_S_any"] is True and r["j1_sheet"] is True and r["j1_air_under"] is True and r["t_mm"] == pytest.approx(math.sqrt(1.6 * 2.0))
    assert back["apple"]["in_S"] is False and back["apple"]["t_mm"] is None and back["apple"]["j1_sheet"] is False and back["Z"]["j1_parse"] == "unparsable"
    assert back["x y"]["in_S_any"] is True and back["x y"]["in_S"] is False and back["x y"]["t_mm"] is None and back["x y"]["t_any_mm"] == pytest.approx(math.sqrt(1.2))
    (tmp_path / "t2.csv").write_text("a,b\n1,2\n")
    with pytest.raises(ValueError):
        T.load_table(tmp_path / "t2.csv")


# ------------------------------------------------------------------------------------------------------------------ prior_for
def test_prior_for_answers_a_name_by_the_table_then_the_cache_then_a_live_call(world, tmp_path):
    api, asker, nm, an = run_world(world, tmp_path, MAP5)
    (tmp_path / "t.csv").write_bytes(T.table_bytes(T.build_table(T.read_names(nm), T.read_answers(an))))
    table = T.load_table(tmp_path / "t.csv")
    n0 = len(api.calls)
    r = T.prior_for("  tortilla chips  ", table=table, asker=asker)
    assert r["origin"] == "table" and r["in_S"] is True and len(api.calls) == n0                      # in the frozen table: no call at all
    new_api = FakeApi(answer=by_name({"potato crisps": (ans(typ=1.4, height=9.0, dim=60.0), ans(typ=1.6, height=11.0, dim=64.0))}))
    new = asker_of(world, new_api)
    r = T.prior_for("potato crisps", table=table, asker=new)
    assert r["origin"] == "live" and r["in_S"] is True and len(new_api.calls) == 2 and r["sources"] == "new" and r["t_mm"] == pytest.approx(math.sqrt(1.4 * 1.6))
    assert new_api.calls[0]["body"] == expected_body("gpt-6-luna", "potato crisps") and new_api.calls[1]["body"] == expected_body("gpt-6.2-sol", "potato crisps")
    r2 = T.prior_for("potato crisps", table=table, asker=asker_of(world, new_api))
    assert r2["origin"] == "cache" and len(new_api.calls) == 2 and r2["t_mm"] == r["t_mm"]            # the second time: the cache, no request
    assert T.prior_for("potato crisps", table={}, asker=asker_of(world, new_api))["in_S"] is True
    with pytest.raises(ValueError):
        T.prior_for("   ", table=table, asker=asker)


def test_prior_for_applies_the_same_rule_and_the_same_repeat_as_the_table(world):
    api = FakeApi(answer=by_name({"leaf": (["??", ans(typ=0.2, conf=0.85)], [ans(typ=0.3, conf=0.8)]), "wedge": (ans(sheet=False), ans())}))
    a = asker_of(world, api)
    r = T.prior_for("leaf", table={}, asker=a)
    assert r["in_S"] and r["j1_parse"] == "repeat" and r["t_mm"] == pytest.approx(math.sqrt(0.2 * 0.3))
    w = T.prior_for("wedge", table={}, asker=a)
    assert not w["in_S"] and w["reason"] == "sheet_false(j1)"
    assert r == dict(T.build_row("leaf", "new", {"J1": T.resolve(["??", ans(typ=0.2, conf=0.85)]), "J2": T.resolve([ans(typ=0.3, conf=0.8)])}), origin="live")


def test_prior_for_is_stopped_by_the_caps(world):
    root, cache = world
    seed_ledger(cache / "ledger.jsonl", 2.5)
    api = FakeApi()
    with pytest.raises(T.BudgetStop):
        T.prior_for("anything", table={}, asker=asker_of(world, api))
    assert api.calls == []


# ------------------------------------------------------------------------------------------------------------------ the committed files (after the freeze)
FROZEN = all(p.exists() for p in (T.NAMES_CSV, T.ANSWERS_JSONL, T.TABLE_CSV, T.META_JSON))


@pytest.mark.skipif(not FROZEN, reason="the prior is not frozen yet")
def test_the_committed_table_rebuilds_from_the_committed_answers_and_matches_its_meta():
    rows = T.build_table(T.read_names(T.NAMES_CSV), T.read_answers(T.ANSWERS_JSONL))
    data = T.table_bytes(rows)
    assert data == T.TABLE_CSV.read_bytes()
    meta = json.loads(T.META_JSON.read_text())
    assert meta["table_sha256"] == hashlib.sha256(data).hexdigest() and meta["answers_sha256"] == T.sha256_file(T.ANSWERS_JSONL) and meta["names_sha256"] == T.sha256_file(T.NAMES_CSV)
    assert meta["prompt_sha256"] == T.PROMPT_SHA256 and meta["counts"] == json.loads(json.dumps(T.table_counts(rows)))
    assert T.main(["table", "--check"]) == 0


@pytest.mark.skipif(not FROZEN, reason="the prior is not frozen yet")
def test_the_committed_answers_hold_no_secret_and_no_path():
    text = T.ANSWERS_JSONL.read_text()
    for forbidden in ("sk-", "Bearer", "/home/", "openai.env", "results/", "scene"):
        assert forbidden not in text
    assert all(set(json.loads(x)) == {"name", "judge", "model", "attempt", "raw"} for x in text.splitlines())
