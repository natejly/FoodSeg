"""mf3_easy: the EASY / NOT labelling of food category names through the REAL name_judge backend with a FAKE HTTP opener (no network, no key): the request holds the rule text and the
names only, batches of about 40, strict schema, both-models rule, repair of an invalid answer, hard cap, key scrubbing, the < 12 rule, deterministic outputs."""
import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import mf3_easy as ME  # noqa: E402
from eval import name_judge as NJ  # noqa: E402
from tools import kcalpath_llm as L  # noqa: E402

FAKE_KEY = "sk-proj-TESTKEY0123456789abcdefghijklmnopqrstuvwxyz"
OWNER_RULE = ("Label each food name EASY or NOT. EASY = a single-ingredient food in its whole or simply cut natural form that an ordinary adult would name correctly at a glance when it "
              "lies alone on a plate: whole or sliced fruit, berries, raw or plainly cooked whole vegetables, a piece of cheese, an egg, plain bread or a roll, plain nuts. NOT = mixed or "
              "prepared dishes, battered, fried or sauced foods, baked goods with fillings, processed snacks and sweets, anything whose identity depends on what is inside it, and anything "
              "commonly confused with a similar-looking food.")


class FakeResp:
    def __init__(self, body):
        self.b = json.dumps(body).encode()

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def body_of(text, model, inp=400, out=300):
    return {"model": model, "status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
            "usage": {"input_tokens": inp, "output_tokens": out, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 50}}}


class FakeAPI:
    """rule(model, name) -> label; `bad` = {call number: 'drop' | 'junk' | 'extra'} makes that call's answer invalid."""

    def __init__(self, rule, model="gpt-6-luna", bad=None):
        self.rule, self.model, self.bad = rule, model, bad or {}
        self.bodies = []

    def __call__(self, req, timeout=0):
        body = json.loads(req.data)
        self.bodies.append(body)
        names = [ln for ln in body["input"][0]["content"][0]["text"].splitlines() if ln]
        labels = [{"name": n, "label": self.rule(self.model, n)} for n in names]
        kind = self.bad.get(len(self.bodies))
        if kind == "drop":
            labels = labels[:-1]
        elif kind == "extra":
            labels = labels + [{"name": "unicorn steak", "label": "EASY"}]
        text = "not json" if kind == "junk" else json.dumps({"labels": labels})
        return FakeResp(body_of(text, self.model))


NAMES = ["apple", "banana", "bagel", "burger", "cake", "egg", "grape", "kiwi", "lemon", "pizza", "sushi", "tofu"]


def easy_rule(model, name):
    return "EASY" if name in ("apple", "banana", "egg", "grape", "kiwi", "lemon", "tofu") else "NOT"


def names_tsv(tmp_path, names=NAMES):
    p = tmp_path / "easy_names.tsv"
    p.write_text("name\tn_metafood3d\tn_open\tsources\n" + "".join(f"{n}\t1\t0\tmetafood3d\n" for n in names))
    return p


def run_label(tmp_path, apis, names=NAMES, **kw):
    p = names_tsv(tmp_path, names)
    out = {}
    for m, api in apis.items():
        out[m] = ME.label_with_model(ME.read_names(p), m, opener=api, key=FAKE_KEY, cache_dir=tmp_path / "cache", log=lambda *_: None, **kw)
    return out


# ------------------------------------------------------------------------------------------------------------------ the rule text and the requests
def test_rule_text_is_the_owners_verbatim():
    assert ME.RULE == OWNER_RULE


def test_batches_of_about_forty():
    assert [len(b) for b in ME.make_requests([f"n{i:03d}" for i in range(71)])] == [36, 35]
    assert [len(b) for b in ME.make_requests([f"n{i:03d}" for i in range(40)])] == [40]
    assert [len(b) for b in ME.make_requests([f"n{i:03d}" for i in range(41)])] == [21, 20]
    assert [len(b) for b in ME.make_requests([f"n{i:03d}" for i in range(120)])] == [40, 40, 40]
    flat = [n for b in ME.make_requests([f"n{i:03d}" for i in range(71)]) for n in b]
    assert flat == sorted(flat) and len(flat) == 71


def test_request_holds_rule_and_names_only_and_a_strict_schema(tmp_path):
    api = FakeAPI(easy_rule)
    run_label(tmp_path, {"gpt-6-luna": api})
    assert len(api.bodies) == 1
    b = api.bodies[0]
    flat = json.dumps(b)
    assert OWNER_RULE in flat
    assert b["input"][0]["content"][0]["text"] == "\n".join(sorted(NAMES))          # the names, one per line, nothing else
    fmt = b["text"]["format"]
    assert fmt["type"] == "json_schema" and fmt["strict"] is True
    assert fmt["schema"]["properties"]["labels"]["items"]["properties"]["label"]["enum"] == ["EASY", "NOT"]
    assert "temperature" not in b
    assert FAKE_KEY not in flat
    assert api.bodies[0].get("model") == "gpt-6-luna"


# ------------------------------------------------------------------------------------------------------------------ parsing, repair, caps
def test_parse_requires_every_name_exactly_once():
    batch = ["a", "b"]
    assert ME.parse_labels(json.dumps({"labels": [{"name": "a", "label": "EASY"}, {"name": "b", "label": "NOT"}]}), batch)[0] == {"a": "EASY", "b": "NOT"}
    for bad in ({"labels": [{"name": "a", "label": "EASY"}]},
                {"labels": [{"name": "a", "label": "EASY"}, {"name": "a", "label": "NOT"}, {"name": "b", "label": "NOT"}]},
                {"labels": [{"name": "a", "label": "EASY"}, {"name": "b", "label": "MAYBE"}]},
                {"labels": [{"name": "a", "label": "EASY"}, {"name": "b", "label": "NOT"}, {"name": "c", "label": "NOT"}]}):
        got, problems = ME.parse_labels(json.dumps(bad), batch)
        assert got == {} and problems
    assert ME.parse_labels("nonsense", batch)[0] == {}


@pytest.mark.parametrize("kind", ["drop", "junk", "extra"])
def test_invalid_answer_is_asked_again_with_a_different_request(tmp_path, kind):
    api = FakeAPI(easy_rule, bad={1: kind})
    out = run_label(tmp_path, {"gpt-6-luna": api})["gpt-6-luna"]
    assert out[0] == {n: easy_rule("", n) for n in NAMES}
    assert len(api.bodies) == 2
    t1, t2 = (b["input"][0]["content"][0]["text"] for b in api.bodies)
    assert t1 != t2 and sorted(t1.splitlines()) == sorted(t2.splitlines())            # the repeat is the reversed list: not a cache replay
    assert [r["problems"] != [] for r in out[1]["requests"]] == [True, False]


def test_repeated_invalid_answers_raise_and_nothing_is_defaulted(tmp_path):
    api = FakeAPI(easy_rule, bad={1: "drop", 2: "drop", 3: "drop"})
    with pytest.raises(ME.LabelError):
        run_label(tmp_path, {"gpt-6-luna": api})


def test_hard_dollar_cap(tmp_path):
    api = FakeAPI(easy_rule)
    p = names_tsv(tmp_path)
    with pytest.raises(L.BudgetExceeded):
        ME.label_with_model(ME.read_names(p), "gpt-6-luna", opener=api, key=FAKE_KEY, cache_dir=tmp_path / "cache", max_usd=0.0, log=lambda *_: None)
    assert api.bodies == []


def test_key_never_reaches_an_error_text(tmp_path):
    def opener(req, timeout=0):
        raise RuntimeError(f"boom with {FAKE_KEY} inside")
    p = names_tsv(tmp_path)
    with pytest.raises(NJ.JudgeError) as ei:
        ME.label_with_model(ME.read_names(p), "gpt-6-luna", opener=opener, key=FAKE_KEY, cache_dir=tmp_path / "cache", log=lambda *_: None)
    assert FAKE_KEY not in str(ei.value) and "[KEY]" in str(ei.value)


# ------------------------------------------------------------------------------------------------------------------ both models, outputs
def test_both_models_must_say_easy_and_outputs_are_written(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ME, "EXT", tmp_path / "ext")
    monkeypatch.setattr(ME, "NAMER2_SPEND", tmp_path / "no_such_spend.json")
    monkeypatch.setattr(ME, "MIN_EASY", 5)                                              # the 12-category rule has its own test below
    luna = FakeAPI(lambda m, n: "EASY" if n in ("apple", "banana", "egg", "grape", "kiwi", "lemon", "tofu", "bagel", "cake", "pizza") else "NOT", model="gpt-6-luna")
    sol = FakeAPI(lambda m, n: "EASY" if n in ("apple", "banana", "egg", "grape", "kiwi", "lemon", "tofu", "burger") else "NOT", model="gpt-6.2-sol")
    p = names_tsv(tmp_path)
    models_api = {"gpt-6-luna": luna, "gpt-6.2-sol": sol}

    real_make = NJ.make_client

    def make_client(model, **kw):
        return real_make(model, **dict(kw, opener=models_api[model], key=FAKE_KEY))
    monkeypatch.setattr(NJ, "make_client", make_client)
    rc = ME.run(p, tmp_path / "out", log=lambda *_: None, cache_dir=tmp_path / "cache")
    assert rc == 0
    rows = list(csv.DictReader(open(tmp_path / "out" / "easy_categories.tsv"), delimiter="\t"))
    assert list(rows[0].keys()) == ["category", "verdict_gpt-6-luna", "verdict_gpt-6.2-sol", "final"]
    final = {r["category"]: r["final"] for r in rows}
    assert {n for n, v in final.items() if v == "EASY"} == {"apple", "banana", "egg", "grape", "kiwi", "lemon", "tofu"}      # only where both say EASY
    assert final["bagel"] == "NOT" and final["burger"] == "NOT"                                                             # one model alone is not enough
    meta = json.loads((tmp_path / "out" / "easy_label_runs.json").read_text())
    assert meta["rule"] == OWNER_RULE and meta["n_easy"] == 7 and meta["agreement"]["only_one_easy"] == 4
    assert FAKE_KEY not in json.dumps(meta) and FAKE_KEY not in (tmp_path / "ext").as_posix()
    sp = json.loads((tmp_path / "ext" / "spend.json").read_text()) if (tmp_path / "ext" / "spend.json").exists() else json.loads((tmp_path / "cache" / ".." / "spend.json").read_text())
    assert sp["track"] == "MAIN/mf3d" and sp["cap_usd"] == 1.0 and sp["total_usd"] > 0
    # deterministic: a second run replays the cache and writes identical files
    before = (tmp_path / "out" / "easy_categories.tsv").read_bytes()
    assert ME.run(p, tmp_path / "out", log=lambda *_: None, cache_dir=tmp_path / "cache") == 0
    assert (tmp_path / "out" / "easy_categories.tsv").read_bytes() == before
    assert len(luna.bodies) == 1 and len(sol.bodies) == 1


def test_fewer_than_twelve_easy_returns_3_and_does_not_loosen(tmp_path, monkeypatch):
    monkeypatch.setattr(ME, "NAMER2_SPEND", tmp_path / "no_such_spend.json")
    luna = FakeAPI(easy_rule, model="gpt-6-luna")
    sol = FakeAPI(easy_rule, model="gpt-6.2-sol")
    models_api = {"gpt-6-luna": luna, "gpt-6.2-sol": sol}
    real_make = NJ.make_client
    monkeypatch.setattr(NJ, "make_client", lambda model, **kw: real_make(model, **dict(kw, opener=models_api[model], key=FAKE_KEY)))
    rc = ME.run(names_tsv(tmp_path), tmp_path / "out", log=lambda *_: None, cache_dir=tmp_path / "cache")
    assert rc == 3                                                                      # 7 EASY < 12: reported, not loosened
    assert sum(r["final"] == "EASY" for r in csv.DictReader(open(tmp_path / "out" / "easy_categories.tsv"), delimiter="\t")) == 7


def test_dry_run_reads_no_key_and_sends_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(NJ, "load_key", lambda: (_ for _ in ()).throw(AssertionError("key read in a dry run")))
    assert ME.run(names_tsv(tmp_path), tmp_path / "out", dry_run=True, log=lambda *_: None) == 0
    assert not (tmp_path / "out" / "easy_categories.tsv").exists()
