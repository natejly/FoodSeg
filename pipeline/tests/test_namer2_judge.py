"""namer2_judge: the level "both judges accept" of track MAIN/namer2 on top of name_judge.  pairs_of, the cached / missing split by the roles J1 and J2 only (never J1b or REV),
judge_missing through name_judge's REAL runner with a FAKE HTTP opener and a fake key (no network, no real key; a temporary copy of the cache and of judges.json, never the committed
files), additive registration of the new runs, the 15 USD track cap and the per-call limit, levels, key hygiene, the CLI, and the committed data (the tables of name_judge still rebuild
byte for byte after the new runs are added to a copy of the cache)."""
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import name_judge as NJ  # noqa: E402
from eval import namer2_judge as N2  # noqa: E402

FAKE_KEY = "sk-proj-NM2TESTKEY9876543210zyxwvutsrqponmlkjihgfedcba"
REAL_OUT = NJ.OUT                                    # results/namejudge of this checkout, captured before any test redirects anything
ORIG_CACHE_DIR = N2.CACHE_DIR
REAL_HAVE = all((REAL_OUT / f).exists() for f in ("judges.json", "judgments.jsonl", "pairs.tsv", "tables.md", "similarity.tsv")) and (NJ.SETS["sealed"] / "rows_items.csv").exists()
needs_real = pytest.mark.skipif(not REAL_HAVE, reason="committed results/namejudge files or row files not present")
GUARDED = ("judges.json", "judgments.jsonl", "ledger.jsonl", "spend.json", "tables.md", "pairs.tsv")


def quiet(*_a, **_k):
    return None


def _digests():
    return {f: hashlib.sha256((REAL_OUT / f).read_bytes()).hexdigest() for f in GUARDED if (REAL_OUT / f).exists()}


@pytest.fixture(scope="module", autouse=True)
def committed_files_are_never_written():
    before = _digests()
    yield
    assert _digests() == before, "a test wrote one of the committed results/namejudge files"


@pytest.fixture(autouse=True)
def guard(tmp_path, monkeypatch):
    """No test can reach the committed cache, judges.json, a real request cache or the key file: every path is redirected into the test's temporary directory (the key file to a path
    that does not exist, so an accidental key read stops with 'no OPENAI_API_KEY')."""
    monkeypatch.setattr(NJ, "JUDGES", tmp_path / "judges.json")
    monkeypatch.setattr(NJ, "JUDG", tmp_path / "judgments.jsonl")
    monkeypatch.setattr(NJ, "CACHE", tmp_path / "namejudge_cache")
    monkeypatch.setattr(NJ, "KEY_FILE", str(tmp_path / "no_such_key.env"))
    monkeypatch.setattr(N2, "CACHE_DIR", tmp_path / "namer2" / "llm_cache")
    return tmp_path


# ------------------------------------------------------------------------------------------------------------------ a fake API and a synthetic cache
class FakeResp:
    def __init__(self, body):
        self.b = json.dumps(body).encode()

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def responses_body(text, model, inp=900, out=400):
    return {"model": model, "status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
            "usage": {"input_tokens": inp, "output_tokens": out, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 100}}}


class FakeAPI:
    """Answers a request from table[(reference, predicted)] = (relation of gpt-6-luna, relation of gpt-6.2-sol), 'different' for a pair not in the table.  Records bodies and headers.
    omit = {call number: ids to leave out of that answer}."""

    def __init__(self, table=None, omit=None):
        self.table, self.omit = table or {}, omit or {}
        self.bodies, self.auth = [], []
        self.on_call = None

    def __call__(self, req, timeout=0):
        body = json.loads(req.data)
        self.bodies.append(body)
        self.auth.append(req.get_header("Authorization"))
        if self.on_call:
            self.on_call(len(self.bodies))
        pairs = [json.loads(ln) for ln in body["input"][0]["content"][0]["text"].splitlines() if ln.startswith("{")]
        idx = 0 if body["model"] == "gpt-6-luna" else 1
        skip = self.omit.get(len(self.bodies), set())
        js = [{"id": p["id"], "relation": self.table.get((p["reference"], p["predicted"]), ("different", "different"))[idx], "confidence": "high"} for p in pairs if p["id"] not in skip]
        return FakeResp(responses_body(json.dumps({"judgments": js}), body["model"]))


def rec(run, ref, pred, rel, model, rubric=None):
    return dict(ref=ref, pred=pred, relation=rel, confidence="high", model=model, req_model=model, rubric=rubric or NJ.RUBRIC_HASH, run=run)


def role(run, model, seed):
    return dict(effort="low", model=model, models_returned=[model], pairs=7, rubric=NJ.RUBRIC_HASH, run=run, seed=seed)


# pair -> (relation of J1 in the registered run j1a, relation of J2 in the registered run j2)
BASE = {
    ("rice", "brown rice"): ("narrower", "narrower"),          # both ok
    ("apple", "pear"): ("different", "different"),
    ("gyoza", "dumpling"): ("same", "narrower"),               # both ok
    ("gyoza", "potstickers"): ("same", "different"),           # J1 ok, J2 not
    ("bread", "toast"): ("different", "same"),                 # J2 ok, J1 not
    ("apple", "fruit"): ("group", "group"),
    ("spaghetti", "pasta"): ("broader", "broader"),            # both ok
}


@pytest.fixture()
def world(guard, monkeypatch):
    """A synthetic committed cache in the shape of the real one: runs j1a (role J1), j1b (J1b, disagrees with j1a on purpose), j2 (J2), rev (REV, the reversed pairs, all 'same'), a
    pair only J1 judged, a pair only J2 judged, a pair whose lines carry another rubric hash; judges.json with the four roles."""
    lines = []
    for (ref, pred), (r1, r2) in BASE.items():
        lines += [rec("j1a", ref, pred, r1, "gpt-6-luna"), rec("j2", ref, pred, r2, "gpt-6.2-sol"),
                  rec("j1b", ref, pred, "different" if r1 in NJ.OK_RELATIONS else "same", "gpt-6-luna"), rec("rev", pred, ref, "same", "gpt-6-luna")]
    lines += [rec("j1a", "fish", "salmon", "narrower", "gpt-6-luna"), rec("j2", "cake", "pie", "different", "gpt-6.2-sol"),
              rec("j1a", "tea", "coffee", "different", "gpt-6-luna", "000000000000"), rec("j2", "tea", "coffee", "different", "gpt-6.2-sol", "000000000000")]
    NJ.JUDG.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines))
    judges = {"J1": role("j1a", "gpt-6-luna", 1), "J1b": role("j1b", "gpt-6-luna", 2), "J2": role("j2", "gpt-6.2-sol", 3), "REV": role("rev", "gpt-6-luna", 5)}
    NJ.JUDGES.write_text(json.dumps(judges, indent=1, sort_keys=True))
    monkeypatch.setattr(NJ, "OUT", guard / "out")                  # no measured-token prior unless a test writes one
    return guard


def no_key_anywhere(root: Path, key: str = FAKE_KEY):
    """No file under root holds the key or any 12-character window of it."""
    windows = [key[i:i + 12] for i in range(0, len(key) - 12, 4)]
    n = 0
    for p in root.rglob("*"):
        if p.is_file():
            t = p.read_text(errors="ignore")
            n += 1
            assert key not in t and not any(w in t for w in windows), p
    return n


# ------------------------------------------------------------------------------------------------------------------ pairs_of
def test_pairs_of_is_unique_ordered_judge_form_and_skips_identical_blank_and_missed():
    names = [("Apple_Pie", "apple pie slice"), ("apple pie", "Apple-Pie Slice"),               # one pair after judge_form
             ("rice", "rice"), ("Rice", "RICE "),                                               # identical judge forms: trivially the same food
             ("pear", "apple"), ("apple", "pear"), ("apple", "pear"),                           # ordered: both directions are pairs of their own
             ("crème brûlée", "creme brulee"),                                                  # identical after ASCII folding
             ("Hershey's  fun-size", "candy"),
             ("egg", None), ("egg", float("nan")), ("egg", ""), ("egg", "   "), (None, "egg"), ("", "egg"), ("egg", "!!!"), ("***", "egg")]
    got = N2.pairs_of(iter(names))                                                              # any iterable
    assert got == [("apple", "pear"), ("apple pie", "apple pie slice"), ("hershey's fun size", "candy"), ("pear", "apple")]
    assert N2.pairs_of(got) == got                                                              # idempotent
    assert N2.pairs_of([]) == []


def test_pairs_of_follows_name_judge_collect_pairs(tmp_path):
    """The same names, once through the tool's collector (a rows_items.csv with found / true_name / pred_name) and once through pairs_of."""
    rows = [("Gyoza", "dumpling", 1), ("gyoza", "Dumpling", 1), ("French_Fry", "french fries", 1), ("rice", "Rice", 1), ("egg", "", 0), ("egg", "egg", 1), ("Cookies", "cookie", 1),
            ("apple", "pear", 0)]
    d = tmp_path / "set"
    d.mkdir()
    (d / "rows_items.csv").write_text("found,true_name,pred_name\n" + "".join(f"{f},{t},{p}\n" for t, p, f in rows))
    theirs = [(p["ref"], p["pred"]) for p in NJ.collect_pairs({"x": d}, {})]
    mine = N2.pairs_of([(t, p) for t, p, f in rows if f == 1])
    assert mine == theirs and ("gyoza", "dumpling") in mine and len(mine) == 3


# ------------------------------------------------------------------------------------------------------------------ cached
def test_cached_splits_by_the_roles_j1_and_j2_and_nothing_else(world):
    asked = list(BASE) + [("toast", "bread"), ("brown rice", "rice"),         # judged only as the REVERSE of a base pair by the reversal run REV
                          ("fish", "salmon"),                                  # J1 only
                          ("cake", "pie"),                                     # J2 only
                          ("tea", "coffee"),                                   # only lines of another rubric hash
                          ("milk", "cream"),                                   # nowhere
                          ("rice", "rice")]                                    # identical forms: not a pair at all
    found, missing = N2.cached(asked)
    assert found == BASE                                                       # j1a for J1 (not the flipped j1b), j2 for J2, as (J1, J2) tuples
    assert missing == sorted([("toast", "bread"), ("brown rice", "rice"), ("fish", "salmon"), ("cake", "pie"), ("tea", "coffee"), ("milk", "cream")])
    assert N2.cached([]) == ({}, [])
    assert N2.cached([("Rice", "Brown_Rice")])[0] == {("rice", "brown rice"): ("narrower", "narrower")}      # raw spellings are put in judge form


def test_cached_needs_both_judges_assigned_and_as_declared(world):
    judges = json.loads(NJ.JUDGES.read_text())
    bad = {k: v for k, v in judges.items() if k != "J2"}
    NJ.JUDGES.write_text(json.dumps(bad, indent=1, sort_keys=True))
    with pytest.raises(RuntimeError, match="J2 is not assigned"):
        N2.cached(list(BASE))
    other = json.loads(json.dumps(judges))
    other["J1"]["model"] = "gpt-6.1-terra"
    NJ.JUDGES.write_text(json.dumps(other, indent=1, sort_keys=True))
    with pytest.raises(RuntimeError, match="gpt-6-luna"):
        N2.cached(list(BASE))
    other = json.loads(json.dumps(judges))
    other["J2"]["rubric"] = "000000000000"
    NJ.JUDGES.write_text(json.dumps(other, indent=1, sort_keys=True))
    with pytest.raises(RuntimeError, match="ec7c60256a6b"):
        N2.levels([dict(true="a", pred="b", exact=False)])
    other = json.loads(json.dumps(judges))
    other["J1_NM2"] = dict(run="some-other-run", model="gpt-6-luna", effort="low", rubric=NJ.RUBRIC_HASH, supplements="J1", seed=9, pairs=1, models_returned=["gpt-6-luna"])
    NJ.JUDGES.write_text(json.dumps(other, indent=1, sort_keys=True))
    with pytest.raises(RuntimeError, match="does not describe run nm2-j1"):          # a registered supplement must be the run this module writes
        N2.cached(list(BASE))


def test_the_base_run_wins_over_a_supplement_and_a_supplement_fills_the_gaps(world):
    NJ.append_judgments([rec("nm2-j1", "rice", "brown rice", "different", "gpt-6-luna"), rec("nm2-j1", "milk", "cream", "narrower", "gpt-6-luna"),
                         rec("nm2-j2", "milk", "cream", "same", "gpt-6.2-sol"), rec("nm2-j2", "fish", "salmon", "broader", "gpt-6.2-sol")])
    for j, run, model in (("J1", "nm2-j1", "gpt-6-luna"), ("J2", "nm2-j2", "gpt-6.2-sol")):
        NJ.set_role(N2.RUNS[j]["role"], dict(run=run, model=model, models_returned=[model], effort="low", seed=N2.RUNS[j]["seed"], rubric=NJ.RUBRIC_HASH, pairs=2, supplements=j))
    found, missing = N2.cached([("rice", "brown rice"), ("milk", "cream"), ("fish", "salmon"), ("cake", "pie")])
    assert found[("rice", "brown rice")] == ("narrower", "narrower")           # the registered run keeps its meaning
    assert found[("milk", "cream")] == ("narrower", "same") and found[("fish", "salmon")] == ("narrower", "broader")
    assert missing == [("cake", "pie")]


# ------------------------------------------------------------------------------------------------------------------ judge_missing
NEW = {("steak", "ribeye steak"): ("narrower", "different"), ("tea", "coffee"): ("different", "different"), ("cheese", "cheddar"): ("same", "same"), ("soup", "broth"): ("group", "broader")}


def test_judge_missing_appends_registers_and_the_second_call_sends_nothing(world):
    api = FakeAPI(NEW)
    judgments_before, judges_text_before = NJ.JUDG.read_text(), NJ.JUDGES.read_text()
    seen = []
    logs = []
    api.on_call = lambda n: seen.append(sum("estimate" in x for x in logs))        # the estimate lines printed before each request
    pairs = list(BASE) + list(NEW)
    res = N2.judge_missing(pairs, max_usd=1.0, opener=api, key=FAKE_KEY, log=logs.append)
    assert res["pairs"] == len(BASE) + len(NEW) and res["missing"] == {"J1": len(NEW), "J2": len(NEW)} and res["still_missing"] == []
    assert [b["model"] for b in api.bodies] == ["gpt-6-luna", "gpt-6.2-sol"] and seen[0] >= 2 and seen[1] >= 3          # J1 first, then J2; estimates printed first
    b = api.bodies[0]
    assert b["instructions"] == NJ.INSTRUCTIONS and b["text"]["format"]["strict"] is True and b["reasoning"] == {"effort": "low"} and b["store"] is False and "temperature" not in b
    assert set(api.auth) == {f"Bearer {FAKE_KEY}"}
    # appended to the cache, nothing rewritten
    text = NJ.JUDG.read_text()
    assert text.startswith(judgments_before)
    new = [json.loads(x) for x in text[len(judgments_before):].splitlines()]
    assert len(new) == 2 * len(NEW) and {x["run"] for x in new} == {"nm2-j1", "nm2-j2"} and {x["rubric"] for x in new} == {NJ.RUBRIC_HASH}
    assert {x["model"] for x in new if x["run"] == "nm2-j1"} == {"gpt-6-luna"} and {x["model"] for x in new if x["run"] == "nm2-j2"} == {"gpt-6.2-sol"}
    assert {(x["ref"], x["pred"]): x["relation"] for x in new if x["run"] == "nm2-j2"}[("steak", "ribeye steak")] == "different"
    # registered as two additive roles; the four existing entries are exactly what they were, byte for byte once the new keys are taken out
    judges = json.loads(NJ.JUDGES.read_text())
    assert set(judges) == {"J1", "J1b", "J2", "REV", "J1_NM2", "J2_NM2"}
    assert judges["J1_NM2"] == dict(run="nm2-j1", model="gpt-6-luna", models_returned=["gpt-6-luna"], effort="low", seed=9, rubric=NJ.RUBRIC_HASH, pairs=len(NEW), supplements="J1")
    assert judges["J2_NM2"] == dict(run="nm2-j2", model="gpt-6.2-sol", models_returned=["gpt-6.2-sol"], effort="low", seed=10, rubric=NJ.RUBRIC_HASH, pairs=len(NEW), supplements="J2")
    assert json.dumps({k: v for k, v in judges.items() if k not in ("J1_NM2", "J2_NM2")}, indent=1, sort_keys=True) == judges_text_before
    # cached sees the new runs for the roles J1 and J2
    found, missing = N2.cached(pairs)
    assert missing == [] and found[("steak", "ribeye steak")] == ("narrower", "different") and found[("soup", "broth")] == ("group", "broader") and found[("gyoza", "potstickers")] == ("same", "different")
    # the track's cache dir holds the requests and the ledger (not the name_judge cache), one line per request with the tool's tags
    ledger = [json.loads(x) for x in (N2.CACHE_DIR / "ledger.jsonl").read_text().splitlines()]
    assert [x["tag"].rsplit(":", 2)[0] for x in ledger] == ["nj:nm2-j1", "nj:nm2-j2"]
    assert res["spent_after"] == pytest.approx(sum(x["usd"] for x in ledger)) and res["spent_after"] > 0 and res["spent_before"] == 0.0
    assert not NJ.CACHE.exists() and any(N2.CACHE_DIR.glob("*/*.json"))
    # a second call finds nothing missing, sends nothing, needs neither key nor opener
    again = N2.judge_missing(pairs, max_usd=1.0)
    assert again["missing"] == {"J1": 0, "J2": 0} and again["summary"] == {} and again["spent_after"] == again["spent_before"] and len(api.bodies) == 2
    assert NJ.JUDG.read_text() == text and NJ.JUDGES.read_text() == json.dumps(judges, indent=1, sort_keys=True)
    # a new pair later joins the same runs: only it is sent, the registered pair counts and returned models are kept up to date
    res3 = N2.judge_missing(pairs + [("jam", "jelly")], max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    assert res3["missing"] == {"J1": 1, "J2": 1} and len(api.bodies) == 4
    judges3 = json.loads(NJ.JUDGES.read_text())
    assert judges3["J1_NM2"]["pairs"] == len(NEW) + 1 and judges3["J2_NM2"]["pairs"] == len(NEW) + 1 and judges3["J1_NM2"]["models_returned"] == ["gpt-6-luna"]
    assert {k: judges3[k] for k in ("J1", "J1b", "J2", "REV")} == {k: judges[k] for k in ("J1", "J1b", "J2", "REV")}
    assert N2.cached(pairs + [("jam", "jelly")])[1] == []


def test_judge_missing_judges_only_what_each_judge_lacks(world):
    """A pair only J1 judged gets a J2 verdict only (and the other way round): the existing verdict is never asked for again."""
    api = FakeAPI({("fish", "salmon"): ("different", "narrower"), ("cake", "pie"): ("same", "different")})
    res = N2.judge_missing([("fish", "salmon"), ("cake", "pie")], max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    assert res["missing"] == {"J1": 1, "J2": 1} and [b["model"] for b in api.bodies] == ["gpt-6-luna", "gpt-6.2-sol"]
    sent = {b["model"]: json.loads(b["input"][0]["content"][0]["text"].splitlines()[1]) for b in api.bodies}
    assert sent["gpt-6-luna"]["reference"] == "cake" and sent["gpt-6.2-sol"]["reference"] == "fish"
    found, missing = N2.cached([("fish", "salmon"), ("cake", "pie")])
    assert missing == [] and found == {("fish", "salmon"): ("narrower", "narrower"), ("cake", "pie"): ("same", "different")}


def test_judge_missing_keeps_what_it_got_when_a_pair_stays_unanswered_and_resumes(world):
    api = FakeAPI(NEW, omit={1: {3}, 2: {1}, 3: {1}})                            # J1's third pair is never answered (the first call and its two repairs)
    res = N2.judge_missing(list(NEW), max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    assert len(res["still_missing"]) == 1 and res["summary"]["J1"]["missing"] == 1 and res["summary"]["J2"]["missing"] == 0
    gap = res["still_missing"][0]
    judges = json.loads(NJ.JUDGES.read_text())
    assert judges["J1_NM2"]["pairs"] == len(NEW) - 1 and judges["J2_NM2"]["pairs"] == len(NEW)
    assert gap not in N2.cached(list(NEW))[0]                                    # never defaulted
    # asked again inside a larger batch (an identical one-pair request would be replayed from the request cache, answer included), the gap is filled
    res2 = N2.judge_missing(list(NEW) + [("jam", "jelly")], max_usd=1.0, opener=FakeAPI(NEW), key=FAKE_KEY, log=quiet)
    assert res2["missing"] == {"J1": 2, "J2": 1} and res2["still_missing"] == []
    judges2 = json.loads(NJ.JUDGES.read_text())
    assert judges2["J1_NM2"]["pairs"] == len(NEW) + 1 and judges2["J2_NM2"]["pairs"] == len(NEW) + 1


def test_judge_missing_refuses_a_batch_above_max_usd_and_sends_nothing(world):
    api = FakeAPI(NEW)
    plan = N2._plan(list(NEW), N2.CACHE_DIR)
    before = (NJ.JUDG.read_text(), NJ.JUDGES.read_text())
    logs = []
    with pytest.raises(NJ.BudgetStop, match="max-usd"):
        N2.judge_missing(list(NEW), max_usd=plan["usd"] / 2, opener=api, key=FAKE_KEY, log=logs.append)
    assert api.bodies == [] and (NJ.JUDG.read_text(), NJ.JUDGES.read_text()) == before and not N2.CACHE_DIR.exists()
    assert any("estimate" in x for x in logs)                                    # the estimate is printed before the refusal
    res = N2.judge_missing(list(NEW), max_usd=plan["usd"] * 1.01, opener=api, key=FAKE_KEY, log=quiet)       # just above the estimate: allowed
    assert res["still_missing"] == [] and len(api.bodies) == 2
    assert res["spent_after"] - res["spent_before"] <= plan["usd"]               # the estimate (with its safety factor) is an upper bound of the real cost here


def test_judge_missing_tracks_the_15_usd_cap_of_the_ledger_not_name_judges_6(world):
    api = FakeAPI(NEW)
    plan = N2._plan(list(NEW), N2.CACHE_DIR)
    N2.CACHE_DIR.mkdir(parents=True)
    ledger = N2.CACHE_DIR / "ledger.jsonl"
    # the ledger is close to the cap: refused although max_usd is generous, nothing sent
    ledger.write_text(json.dumps(dict(model="gpt-6.1-terra", usd=15.0 - plan["usd"] / 2, tag="arm:N2")) + "\n")
    with pytest.raises(NJ.BudgetStop, match="track cap of 15.00"):
        N2.judge_missing(list(NEW), max_usd=5.0, opener=api, key=FAKE_KEY, log=quiet)
    assert api.bodies == []
    # the ledger is above name_judge's own 6 USD cap but below 15: the calls go through (name_judge alone would refuse them)
    ledger.write_text(json.dumps(dict(model="gpt-6.1-terra", usd=10.0, tag="arm:N2")) + "\n")
    with pytest.raises(NJ.BudgetStop, match="6.00"):
        NJ.judge_pairs(list(NEW), model="gpt-6-luna", run="x", seed=1, opener=api, key=FAKE_KEY, cache_dir=N2.CACHE_DIR, log=quiet)
    assert api.bodies == []
    res = N2.judge_missing(list(NEW), max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    assert res["still_missing"] == [] and len(api.bodies) == 2 and res["spent_before"] == pytest.approx(10.0) and res["spent_after"] > 10.0


def test_the_clients_hard_stop_is_the_cap_and_the_per_call_limit(world, monkeypatch):
    """Even when the estimate lets a batch through (here a rigged estimate of 0), the client refuses before sending when the ledger plus the request would pass 15 USD, or pass the
    ledger at the start plus max_usd."""
    monkeypatch.setattr(NJ, "estimate_cost", lambda *a, **k: dict(requests=1, tokens_in=0, tokens_out=0, out_per_pair=1.0, measured=True, usd=0.0))
    api = FakeAPI(NEW)
    N2.CACHE_DIR.mkdir(parents=True)
    (N2.CACHE_DIR / "ledger.jsonl").write_text(json.dumps(dict(model="gpt-6.1-terra", usd=14.99999, tag="arm:N2")) + "\n")
    with pytest.raises(NJ.L.BudgetExceeded, match=r"max-usd 15\.0"):
        N2.judge_missing(list(NEW), max_usd=50.0, opener=api, key=FAKE_KEY, log=quiet)
    (N2.CACHE_DIR / "ledger.jsonl").write_text(json.dumps(dict(model="gpt-6.1-terra", usd=5.0, tag="arm:N2")) + "\n")
    with pytest.raises(NJ.L.BudgetExceeded, match=r"max-usd 5\.00001"):
        N2.judge_missing(list(NEW), max_usd=0.00001, opener=api, key=FAKE_KEY, log=quiet)
    assert api.bodies == []


def test_name_judge_is_put_back_after_every_call_and_the_track_spend_record_is_left_alone(world):
    saved = (NJ.TRACK_CAP_USD, NJ.make_client, NJ.write_spend, NJ.measured_out_per_pair)
    assert saved[0] == 6.0
    spend = N2.CACHE_DIR.parent / "spend.json"
    spend.parent.mkdir(parents=True)
    spend.write_text('{"track": "MAIN/namer2", "sentinel": 1}')
    N2.judge_missing(list(NEW), max_usd=1.0, opener=FakeAPI(NEW), key=FAKE_KEY, log=quiet)
    assert (NJ.TRACK_CAP_USD, NJ.make_client, NJ.write_spend, NJ.measured_out_per_pair) == saved
    assert spend.read_text() == '{"track": "MAIN/namer2", "sentinel": 1}'        # name_judge's own call would have rewritten it as a MAIN/namejudge record

    def refuse(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b"{}"))
    with pytest.raises(NJ.JudgeError):
        N2.judge_missing([("a b", "c d")], max_usd=1.0, opener=refuse, key=FAKE_KEY, log=quiet)
    assert (NJ.TRACK_CAP_USD, NJ.make_client, NJ.write_spend, NJ.measured_out_per_pair) == saved       # restored after a failure too
    assert spend.read_text() == '{"track": "MAIN/namer2", "sentinel": 1}'


def test_estimate_uses_the_measured_tokens_of_the_ledger_then_the_namejudge_prior_then_the_default(world):
    pairs = list(NEW)
    many = [(f"food{i}", f"other{i}") for i in range(1000)]
    assert N2._plan(pairs, N2.CACHE_DIR)["est"]["J2"]["out_per_pair"] == 150.0 and not N2._plan(pairs, N2.CACHE_DIR)["est"]["J2"]["measured"]
    assert N2._plan(many, N2.CACHE_DIR)["usd"] > 2.0                             # name_judge's blind default (150 output tokens per pair) would price a thousand pairs above the 2 USD reserve
    (world / "out").mkdir()
    prior = [dict(model="gpt-6-luna", tag="nj:j1a:b0:n25", usd=0.001, output_tokens=25 * 21, input_tokens=1000),
             dict(model="gpt-6.2-sol", tag="nj:j2:b0:n25", usd=0.01, output_tokens=25 * 17, input_tokens=1000)]
    (world / "out" / "ledger.jsonl").write_text("".join(json.dumps(x) + "\n" for x in prior))
    est = N2._plan(pairs, N2.CACHE_DIR)["est"]
    assert est["J1"]["out_per_pair"] == pytest.approx(21.0) and est["J2"]["out_per_pair"] == pytest.approx(17.0) and est["J2"]["measured"]
    assert N2._plan(many, N2.CACHE_DIR)["usd"] < 1.0                             # with the measured tokens the same thousand pairs are estimated (safety factor included) well under the reserve
    N2.CACHE_DIR.mkdir(parents=True)
    (N2.CACHE_DIR / "ledger.jsonl").write_text(json.dumps(dict(model="gpt-6.2-sol", tag="nj:nm2-j2:b0:n10", usd=0.01, output_tokens=1000, input_tokens=1000)) + "\n")
    est = N2._plan(pairs, N2.CACHE_DIR)["est"]
    assert est["J2"]["out_per_pair"] == pytest.approx(100.0) and est["J1"]["out_per_pair"] == pytest.approx(21.0)      # the call's own ledger wins, per model


def test_nothing_to_judge_never_reads_the_key(world, monkeypatch):
    def no_key():
        raise AssertionError("the key was loaded")
    monkeypatch.setattr(NJ, "load_key", no_key)
    assert N2.judge_missing([], max_usd=1.0)["pairs"] == 0
    assert N2.judge_missing(list(BASE) + [("rice", "rice")], max_usd=1.0)["still_missing"] == []
    with pytest.raises(AssertionError, match="key was loaded"):                    # sanity: sending something does reach load_key when no key is given
        N2.judge_missing([("a b", "c d")], max_usd=1.0, log=quiet)
    with pytest.raises(Exception, match="offline"):                                # offline replay: no key, an unseen request is an error
        N2.judge_missing([("a b", "c d")], max_usd=1.0, offline=True, log=quiet)


def test_max_usd_must_be_a_positive_number(world):
    for bad in (0, -1.0, math.nan, math.inf, None, True, "1"):
        with pytest.raises(ValueError, match="max_usd"):
            N2.judge_missing([("a b", "c d")], max_usd=bad, log=quiet)


def test_judge_missing_refuses_to_append_to_a_cache_without_a_final_newline(world):
    NJ.JUDG.write_text(NJ.JUDG.read_text().rstrip("\n"))
    api = FakeAPI(NEW)
    with pytest.raises(RuntimeError, match="newline"):
        N2.judge_missing(list(NEW), max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    assert api.bodies == []


def test_offline_replay_rebuilds_verdicts_from_the_request_cache(world):
    api = FakeAPI(NEW)
    judgments_before, judges_before = NJ.JUDG.read_text(), NJ.JUDGES.read_text()
    N2.judge_missing(list(NEW), max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    after = NJ.JUDG.read_text()
    NJ.JUDG.write_text(judgments_before)                                          # the committed cache is lost, the request cache survives
    NJ.JUDGES.write_text(judges_before)
    res = N2.judge_missing(list(NEW), max_usd=1.0, offline=True, log=quiet)
    assert res["still_missing"] == [] and len(api.bodies) == 2 and res["summary"]["J1"]["calls"] == 0 and res["summary"]["J1"]["cache_hits"] == 1
    assert NJ.JUDG.read_text() == after and set(json.loads(NJ.JUDGES.read_text())) == {"J1", "J1b", "J2", "REV", "J1_NM2", "J2_NM2"}


# ------------------------------------------------------------------------------------------------------------------ key hygiene
def test_the_key_is_in_no_file_written_by_the_tool(world):
    api = FakeAPI(NEW)
    N2.judge_missing(list(NEW), max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    assert set(api.auth) == {f"Bearer {FAKE_KEY}"}                                # the key was used for the requests ...
    assert no_key_anywhere(world) >= 5                                            # ... and is in no file: cache lines, judges.json, request cache, ledger


def test_an_api_error_never_carries_the_key_into_the_message_or_a_file(world, monkeypatch, capsys):
    body = json.dumps({"error": {"message": f"Incorrect API key provided: sk-proj-********************************ABCD. {FAKE_KEY} is wrong."}}).encode()

    def opener(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(body))
    with pytest.raises(NJ.JudgeError) as e:
        N2.judge_missing(list(NEW), max_usd=1.0, opener=opener, key=FAKE_KEY, log=quiet)
    assert FAKE_KEY not in str(e.value) and "ABCD" not in str(e.value) and "HTTP 401" in str(e.value)
    no_key_anywhere(world)
    # the CLI prints scrubbed text only
    names = world / "n.tsv"
    names.write_text("a b\tc d\n")
    monkeypatch.setattr(N2, "judge_missing", lambda *a, **k: (_ for _ in ()).throw(RuntimeError(f"failed with {FAKE_KEY}")))
    capsys.readouterr()
    assert N2.main(["judge", "--names", str(names), "--max-usd", "1"]) == 1
    out = capsys.readouterr().out
    assert "ERROR RuntimeError" in out and FAKE_KEY not in out and "NM2TESTKEY" not in out


# ------------------------------------------------------------------------------------------------------------------ levels
def test_levels_exact_short_circuit_and_the_both_ok_logic(world):
    rows = [
        dict(true="rice", pred="brown rice", exact=False),             # 0: J1 narrower, J2 narrower -> every level
        dict(true="gyoza", pred="potstickers", exact=False),           # 1: J1 same, J2 different -> judge_ok_j1 only
        dict(true="bread", pred="toast", exact=False),                 # 2: J1 different, J2 same -> judge_ok_j2 only
        dict(true="apple", pred="pear", exact=False),                  # 3: neither
        dict(true="apple", pred="fruit", exact=False),                 # 4: group is not ok
        dict(true="Spaghetti", pred="Pasta", exact=0),                 # 5: broader, broader -> every level (raw spellings, an int flag)
        dict(true="Some Unjudged Food", pred="Some Unjudged Foods", exact=True),     # 6: exact: no verdict is looked up or needed
        dict(true="Zzz", pred="ZZZ", exact=False),                     # 7: the same words after judge_form: no verdict needed
        dict(true="cafe", pred="café", exact=False),                   # 8: the same after ASCII folding
        dict(true="rice", pred=None, exact=False),                     # 9: missed
        dict(true="rice", pred=None, exact=True),                      # 10: missed is False at every level whatever the flag says
        dict(true="rice", pred=float("nan"), exact=float("nan")),      # 11: missed, flag not even read
        dict(true="rice", pred="", exact=False),                       # 12: missed
        dict(true="gyoza", pred="dumpling", exact=True),               # 13: exact wins over the verdicts
    ]
    yes, no = dict(judge_ok_j1=True, judge_ok_j2=True, both_ok=True), dict(judge_ok_j1=False, judge_ok_j2=False, both_ok=False)
    got = N2.levels(rows)
    assert got == [yes, dict(judge_ok_j1=True, judge_ok_j2=False, both_ok=False), dict(judge_ok_j1=False, judge_ok_j2=True, both_ok=False), no, no, yes, yes, yes, yes, no, no, no, no, yes]
    assert all(type(v) is bool for g in got for v in g.values()) and N2.levels([]) == []
    # nesting: both_ok implies both single-judge levels
    assert all((not g["both_ok"]) or (g["judge_ok_j1"] and g["judge_ok_j2"]) for g in got)


def test_levels_raises_listing_the_missing_pairs_and_returns_nothing(world):
    rows = [dict(true="rice", pred="brown rice", exact=False),
            dict(true="Milk", pred="Cream", exact=False), dict(true="milk", pred="cream", exact=False),      # one pair, two rows
            dict(true="fish", pred="salmon", exact=False),                  # J1 only
            dict(true="cake", pred="pie", exact=False),                     # J2 only
            dict(true="toast", pred="bread", exact=False),                  # only the reversal run judged it (as the reverse of bread -> toast)
            dict(true="apple", pred="apple", exact=True)]
    with pytest.raises(N2.MissingVerdicts) as e:
        N2.levels(rows)
    want = sorted([("milk", "cream"), ("fish", "salmon"), ("cake", "pie"), ("toast", "bread")])
    assert e.value.pairs == want and isinstance(e.value, RuntimeError)
    msg = str(e.value)
    assert "4 (true, predicted) pair(s)" in msg and "J1 lacks 3, J2 lacks 3" in msg
    assert all(f"{a!r} -> {b!r}" in msg for a, b in want) and "nothing is defaulted" in msg
    # once the verdicts are there the same call works; J1 is judged for milk / cake / toast, J2 for milk / fish / toast (the other verdicts exist already)
    api = FakeAPI({("milk", "cream"): ("narrower", "narrower"), ("fish", "salmon"): ("different", "narrower"), ("cake", "pie"): ("same", "same"), ("toast", "bread"): ("broader", "different")})
    N2.judge_missing(N2.pairs_of([(r["true"], r["pred"]) for r in rows]), max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)
    got = N2.levels(rows)
    # rows: rice ok/ok; Milk, milk narrower/narrower; fish J1 narrower (old) J2 narrower (new); cake J1 same (new) J2 different (old); toast broader/different; apple exact
    assert [g["both_ok"] for g in got] == [True, True, True, True, False, False, True]
    assert (got[4]["judge_ok_j1"], got[4]["judge_ok_j2"]) == (True, False) and (got[5]["judge_ok_j1"], got[5]["judge_ok_j2"]) == (True, False)


def test_levels_rejects_unusable_rows(world):
    with pytest.raises(ValueError, match="row 1.*exact"):
        N2.levels([dict(true="rice", pred="brown rice", exact=False), dict(true="rice", pred="brown rice", exact=None)])
    with pytest.raises(ValueError, match="exact"):
        N2.levels([dict(true="rice", pred="brown rice", exact="1")])
    with pytest.raises(ValueError, match="row 0.*true name"):
        N2.levels([dict(true="", pred="brown rice", exact=False)])
    with pytest.raises(ValueError, match="true name"):
        N2.levels([dict(true=None, pred="brown rice", exact=False)])
    with pytest.raises(KeyError):
        N2.levels([dict(true="rice", pred="brown rice")])


# ------------------------------------------------------------------------------------------------------------------ the CLI
def test_cli_missing_judge_and_levels(world, capsys, monkeypatch):
    names = world / "names.tsv"
    names.write_text("true\tpred\n" + "Rice\tBrown_Rice\n" + "apple\tpear\n" + "\n" + "Steak\tRibeye Steak\n" + "egg\t\n" + "Tea\tcoffee\textra column\n" + "rice\trice\n" + "cheese\tcheddar\n")
    assert N2.read_names(names) == [("Rice", "Brown_Rice"), ("apple", "pear"), ("Steak", "Ribeye Steak"), ("egg", ""), ("Tea", "coffee"), ("rice", "rice"), ("cheese", "cheddar")]
    assert N2.main(["missing", "--names", str(names)]) == 0
    out = capsys.readouterr().out
    assert "unique pairs (judge form, identical forms and blank names left out): 5\n" in out and "cached (a verdict of J1 and of J2 in the committed cache): 2\n" in out
    assert "missing (a verdict of J1 or of J2 absent): 3   (J1 lacks 3, J2 lacks 3)\n" in out and "estimate " in out and "of 15.00 USD" in out
    assert not N2.CACHE_DIR.exists()                                              # missing sends and writes nothing
    # levels: per pair the two relations, MISSING where absent, exit 1 while something is missing
    assert N2.main(["levels", "--names", str(names)]) == 1
    cap = capsys.readouterr()
    rows = [x.split("\t") for x in cap.out.splitlines()]
    assert rows[0] == ["true", "pred", "J1", "J2"] and ["rice", "brown rice", "narrower", "narrower"] in rows and ["apple", "pear", "different", "different"] in rows
    assert ["steak", "ribeye steak", "MISSING", "MISSING"] in rows and len(rows) == 6 and "3 of 5 pairs lack a verdict" in cap.err
    # judge needs --max-usd; a limit below the estimate stops with the budget code and nothing is sent or read
    with pytest.raises(SystemExit):
        N2.main(["judge", "--names", str(names)])
    capsys.readouterr()
    monkeypatch.setattr(NJ, "load_key", lambda: (_ for _ in ()).throw(AssertionError("the key was loaded")))
    assert N2.main(["judge", "--names", str(names), "--max-usd", "0.000001"]) == 4
    assert "STOPPED, budget" in capsys.readouterr().out
    # an offline judge with an empty request cache is an error that names the cause, still no key
    assert N2.main(["judge", "--names", str(names), "--max-usd", "1", "--offline"]) == 1
    assert "offline replay" in capsys.readouterr().out
    # online (a fake opener), then the CLI replays the same request cache offline into a fresh copy of the cache
    table = {("steak", "ribeye steak"): ("narrower", "narrower"), ("tea", "coffee"): ("different", "different"), ("cheese", "cheddar"): ("same", "same")}
    before = (NJ.JUDG.read_text(), NJ.JUDGES.read_text())
    N2.judge_missing(N2.pairs_of(N2.read_names(names)), max_usd=1.0, opener=FakeAPI(table), key=FAKE_KEY, log=quiet)
    NJ.JUDG.write_text(before[0])
    NJ.JUDGES.write_text(before[1])
    assert N2.main(["judge", "--names", str(names), "--max-usd", "1", "--offline"]) == 0
    assert "still missing 0" in capsys.readouterr().out
    assert N2.main(["levels", "--names", str(names)]) == 0
    assert "MISSING" not in capsys.readouterr().out
    bad = world / "bad.tsv"
    bad.write_text("no tab here\n")
    assert N2.main(["missing", "--names", str(bad)]) == 1
    assert "no tab" in capsys.readouterr().out


def test_cli_judge_exit_code_follows_the_pairs_still_missing(world, capsys, monkeypatch):
    names = world / "n.tsv"
    names.write_text("a b\tc d\n")
    monkeypatch.setattr(N2, "judge_missing", lambda *a, **k: dict(pairs=1, missing={"J1": 1, "J2": 1}, summary={}, still_missing=[("a b", "c d")], spent_before=0.0, spent_after=0.01))
    assert N2.main(["judge", "--names", str(names), "--max-usd", "1"]) == 1
    out = capsys.readouterr().out
    assert "still missing 1" in out and "'a b' -> 'c d'" in out


def test_the_script_starts_under_python_dash_I_from_any_directory(tmp_path):
    r = subprocess.run([sys.executable, "-I", str(N2.HERE), "--help"], capture_output=True, text=True, timeout=120, cwd=tmp_path)
    assert r.returncode == 0 and all(w in r.stdout for w in ("missing", "judge", "levels"))
    r = subprocess.run([sys.executable, "-I", str(N2.HERE), "judge", "--names", "x.tsv"], capture_output=True, text=True, timeout=120, cwd=tmp_path)
    assert r.returncode == 2 and "--max-usd" in r.stderr                              # a ceiling must be stated


@needs_real
def test_the_cli_reads_the_committed_cache_as_a_subprocess(tmp_path):
    """missing and levels on three pairs of the committed cache, in a fresh `python3 -I` process (the real files, read only; neither command can reach the key)."""
    pairs = NJ.load_pairs()[:3]
    names = tmp_path / "n.tsv"
    names.write_text("true\tpred\n" + "".join(f"{p['ref'].title()}\t{p['pred']}\n" for p in pairs) + "\n")
    r = subprocess.run([sys.executable, "-I", str(N2.HERE), "missing", "--names", str(names)], capture_output=True, text=True, timeout=120, cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unique pairs (judge form, identical forms and blank names left out): 3\n" in r.stdout and "cached (a verdict of J1 and of J2 in the committed cache): 3\n" in r.stdout
    assert "(J1 lacks 0, J2 lacks 0)" in r.stdout
    r = subprocess.run([sys.executable, "-I", str(N2.HERE), "levels", "--names", str(names)], capture_output=True, text=True, timeout=120, cwd=tmp_path)
    rows = [x.split("\t") for x in r.stdout.splitlines()]
    assert r.returncode == 0 and rows[0] == ["true", "pred", "J1", "J2"] and len(rows) == 4
    assert all(x[2] in NJ.RELATIONS and x[3] in NJ.RELATIONS for x in rows[1:])


# ------------------------------------------------------------------------------------------------------------------ what the code records
def test_declared_constants_and_distinct_seeds():
    assert ORIG_CACHE_DIR == Path("/home/nate/data/foodseg_main/namer2/llm_cache") and N2.TRACK_CAP_USD == 15.0
    assert N2.RUBRIC_HASH == "ec7c60256a6b" == NJ.RUBRIC_HASH and N2.EFFORT == NJ.EFFORT == "low"
    assert N2.RUNS["J1"]["run"] == "nm2-j1" and N2.RUNS["J2"]["run"] == "nm2-j2"
    assert N2.RUNS["J1"]["model"] == "gpt-6-luna" and N2.RUNS["J2"]["model"] == "gpt-6.2-sol"
    seeds = [N2.RUNS[j]["seed"] for j in N2.RUNS]
    assert len(set(seeds)) == 2 and not set(seeds) & set(NJ.SEEDS.values())          # distinct from each other and from every seed name_judge uses
    assert len({N2.RUNS[j]["role"] for j in N2.RUNS} | {"J1", "J1b", "J2", "REV"}) == 6


def test_models_pass_the_projects_model_restrictions():
    for j in N2.RUNS:
        NJ.L.check_openai_model(N2.RUNS[j]["model"])


# ------------------------------------------------------------------------------------------------------------------ the committed data
@needs_real
def test_the_committed_cache_covers_every_pair_and_only_the_roles_j1_and_j2_count(guard):
    shutil.copy(REAL_OUT / "judges.json", NJ.JUDGES)
    shutil.copy(REAL_OUT / "judgments.jsonl", NJ.JUDG)
    N2.check_definitions(json.loads(NJ.JUDGES.read_text()))                        # the models of J1 and J2 are the declared ones
    pairs = [(p["ref"], p["pred"]) for p in NJ.load_pairs()]
    found, missing = N2.cached(pairs)
    assert missing == [] and len(found) == len(pairs) == 1911
    runs = NJ.load_judgments()
    V1 = NJ.run_verdicts(runs, "J1", NJ.load_judges())
    assert all(found[p][0] == V1[p] for p in pairs)
    for new_run, base_run in (("nm2-j1", "j1a"), ("nm2-j2", "j2")):               # a new run never holds a pair its judge's registered run already has
        assert not set(runs.get(new_run, {})) & set(runs[base_run])
    # the repeat run j1b disagrees with j1a on some pairs: J1 stays j1a
    flips = [p for p in pairs if runs["j1b"][p]["relation"] != runs["j1a"][p]["relation"]]
    assert flips and all(found[p][0] == runs["j1a"][p]["relation"] for p in flips)
    # the reversal run judged reversed pairs: a reversed pair that J1 never judged forward is MISSING, not found
    reversed_only = [k for k in runs["rev"] if k not in V1]
    assert len(reversed_only) >= 100
    assert N2.cached(reversed_only) == ({}, sorted(reversed_only))


@needs_real
@pytest.mark.parametrize("sname", ["sealed", "val", "dev"])
def test_levels_equal_name_judges_own_levels_on_the_committed_rows(guard, sname):
    """The same rows through name_judge.item_levels (judge_ok, j2_ok, both_ok) and through levels: identical on every arm of the set (the missed items included)."""
    shutil.copy(REAL_OUT / "judges.json", NJ.JUDGES)
    shutil.copy(REAL_OUT / "judgments.jsonl", NJ.JUDG)
    runs, judges = NJ.load_judgments(), NJ.load_judges()
    V1, V2 = NJ.run_verdicts(runs, "J1", judges), NJ.run_verdicts(runs, "J2", judges)
    per_arm = NJ.load_set_rows(sname)
    assert {"BASE", "FROZEN1"} <= set(per_arm)
    for arm, rows in per_arm.items():
        theirs = NJ.item_levels(rows, V1, V2)
        mine = N2.levels([dict(true=r["true"], pred=(r["pred"] if r["found"] else None), exact=bool(r["exact"])) for r in rows])
        assert len(mine) == len(rows) > 0
        assert [m["judge_ok_j1"] for m in mine] == [bool(x) for x in theirs["judge_ok"]], (sname, arm)
        assert [m["judge_ok_j2"] for m in mine] == [bool(x) for x in theirs["j2_ok"]], (sname, arm)
        assert [m["both_ok"] for m in mine] == [bool(x) for x in theirs["both_ok"]], (sname, arm)
        if arm in ("BASE", "FROZEN1"):                                              # (the oracle arms name every item right: all True by construction)
            assert any(m["both_ok"] for m in mine) and not all(m["both_ok"] for m in mine)
            assert sum(m["both_ok"] for m in mine) <= sum(m["judge_ok_j1"] for m in mine)


@needs_real
def test_adding_the_nm2_runs_to_a_copy_leaves_every_name_judge_table_byte_identical(guard):
    """judge_missing (fake opener, fake key) on a copy of the committed cache and judges.json: the old lines and the four old roles are untouched, and `name_judge.py score` rebuilds every
    committed table byte for byte from the changed copy."""
    shutil.copy(REAL_OUT / "judges.json", NJ.JUDGES)
    shutil.copy(REAL_OUT / "judgments.jsonl", NJ.JUDG)
    old_judges_text, old_cache = NJ.JUDGES.read_text(), NJ.JUDG.read_bytes()
    assert old_judges_text == json.dumps(json.loads(old_judges_text), indent=1, sort_keys=True)          # the committed file is in the tool's own format: an additive edit stays a pure addition
    table = {("zzz new dish a", "zzz new dish b"): ("same", "narrower"), ("zzz new dish c", "zzz new dish d"): ("different", "same")}
    api = FakeAPI(table)
    res = N2.judge_missing(list(table) + [("apple", "apple sliced"), ("apple", "apples")], max_usd=1.0, opener=api, key=FAKE_KEY, log=quiet)      # the last two are cached already
    assert res["missing"] == {"J1": 2, "J2": 2} and res["still_missing"] == [] and len(api.bodies) == 2
    new_cache = NJ.JUDG.read_bytes()
    assert new_cache.startswith(old_cache) and len(new_cache[len(old_cache):].splitlines()) == 4
    judges, old = json.loads(NJ.JUDGES.read_text()), json.loads(old_judges_text)
    base_roles = ("J1", "J1b", "J2", "REV")
    assert set(judges) == set(old) | {"J1_NM2", "J2_NM2"}
    assert {k: judges[k] for k in base_roles} == {k: old[k] for k in base_roles}                            # what the four existing roles mean is untouched
    assert json.dumps({k: v for k, v in judges.items() if k in old and k not in ("J1_NM2", "J2_NM2")}, indent=1, sort_keys=True) == json.dumps(
        {k: v for k, v in old.items() if k not in ("J1_NM2", "J2_NM2")}, indent=1, sort_keys=True)
    out = guard / "tables"
    assert NJ.main(["score", "--out", str(out)]) == 0
    produced = sorted(p.name for p in out.iterdir())
    assert len(produced) >= 14 and "tables.md" in produced and "T1_levels.csv" in produced
    for name in produced:
        assert (out / name).read_bytes() == (REAL_OUT / name).read_bytes(), name
    found, missing = N2.cached(list(table) + [("apple", "apple sliced")])
    assert missing == [] and found[("zzz new dish a", "zzz new dish b")] == ("same", "narrower")
    no_key_anywhere(guard)
