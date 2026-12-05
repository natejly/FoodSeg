"""name_judge: pairs, rubric, batching, parsing, the judge runner through the REAL Responses-API backend with a FAKE HTTP opener (no network, no key), cache and ledger, budget stop,
key scrubbing, controls, statistics, levels, what-if arithmetic, sheets, agreement, embeddings with a fake endpoint, and the registered values reproduced from the committed rows."""
import collections
import io
import json
import sys
import urllib.error
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import name_judge as NJ  # noqa: E402

FAKE_KEY = "sk-proj-TESTKEY0123456789abcdefghijklmnopqrstuvwxyz"


# ------------------------------------------------------------------------------------------------------------------ helpers
class FakeResp:
    def __init__(self, body):
        self.b = json.dumps(body).encode()

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def responses_body(text, model="gpt-6-luna", inp=900, out=400):
    return {"model": model, "status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
            "usage": {"input_tokens": inp, "output_tokens": out, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 100}}}


class FakeAPI:
    """Answers a request by a rule on (reference, predicted); records bodies and headers.  `omit` = {call number: ids to leave out}."""

    def __init__(self, rule, model="gpt-6-luna", omit=None):
        self.rule, self.model, self.omit = rule, model, omit or {}
        self.bodies, self.auth = [], []

    def __call__(self, req, timeout=0):
        body = json.loads(req.data)
        self.bodies.append(body)
        self.auth.append(req.get_header("Authorization"))
        text = body["input"][0]["content"][0]["text"]
        pairs = [json.loads(ln) for ln in text.splitlines() if ln.startswith("{")]
        skip = self.omit.get(len(self.bodies), set())
        js = [{"id": p["id"], "relation": self.rule(p["reference"], p["predicted"]), "confidence": "high"} for p in pairs if p["id"] not in skip]
        return FakeResp(responses_body(json.dumps({"judgments": js}), self.model))


def rule_basic(ref, pred):
    if ref == pred:
        return "same"
    if pred.endswith(ref):
        return "narrower"
    if ref.endswith(pred):
        return "broader"
    return "different"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(NJ, "JUDGES", tmp_path / "judges.json")
    monkeypatch.setattr(NJ, "JUDG", tmp_path / "judgments.jsonl")
    monkeypatch.setattr(NJ, "OUT", tmp_path / "out")
    return tmp_path


def run_judge(env, pairs, api, run="j1a", seed=1, model="gpt-6-luna", **kw):
    return NJ.judge_pairs(pairs, model=model, run=run, seed=seed, opener=api, key=FAKE_KEY, cache_dir=env / "llm_cache", judgments_path=env / "judgments.jsonl", log=lambda *_: None,
                          workers=2, **kw)


# ------------------------------------------------------------------------------------------------------------------ names, rubric, batching, parsing
def test_norm_name_is_the_registered_one():
    try:
        from eval import cropname_core as C
    except Exception:                                              # pragma: no cover - the heavy import chain may be missing
        pytest.skip("eval.cropname_core is not importable here")
    for n in ["Chicken_nugget", "french fries", "asparagus", "Cookies", "hershey's fun size", "tomatoes", "sweet-potato chips", "glass", "couscous"]:
        assert NJ.norm_name(n) == C.norm_name(n)


def test_judge_form_keeps_words_whole():
    assert NJ.judge_form("French_fries") == "french fries"
    assert NJ.judge_form("couscous") == "couscous" and NJ.norm_name("couscous") == "couscou"
    assert NJ.judge_form("Hershey's  fun-size") == "hershey's fun size"
    assert NJ.judge_form("crème brûlée") == "creme brulee"
    assert NJ.judge_form("'quoted'") == "quoted"


def test_rubric_is_verbatim_and_hash_is_stable():
    r = NJ.RUBRIC
    assert r.startswith("You compare food names. Each pair has a REFERENCE name (what the food really is) and a PREDICTED name (what a system called it).")
    assert r.endswith("If unsure between same and different, answer different. If unsure between broader and group, answer group.")
    assert r.count("\n") == 6 and "reference 'rice', predicted 'brown rice'" in r and "reference 'spaghetti', predicted 'pasta'" in r and "reference 'apple', predicted 'pear'" in r
    assert NJ.RUBRIC_HASH == "ec7c60256a6b"                        # the hash declared in docs/NAME_JUDGE.md section 0: any edit of the instructions changes it


def test_controls_are_the_42_declared_pairs():
    assert len(NJ.CONTROLS) == 42
    assert collections.Counter(e for *_, e in NJ.CONTROLS) == {"same": 12, "narrower": 6, "broader": 6, "group": 6, "different": 12}
    assert len({(a, b) for a, b, _ in NJ.CONTROLS}) == 42


def test_batches_cover_every_pair_once_and_are_seeded():
    pairs = [(f"a{i}", f"b{i}") for i in range(1911)]
    b1, b1b, b2 = NJ.make_batches(pairs, 1), NJ.make_batches(pairs, 1), NJ.make_batches(pairs, 2)
    assert b1 == b1b and b1 != b2
    assert len(b1) == 77 and max(map(len, b1)) <= 25 and min(map(len, b1)) >= 24
    assert sorted(p for b in b1 for p in b) == sorted(pairs)
    assert [len(b) for b in NJ.make_batches(NJ.control_pairs(), 0)] == [21, 21]
    assert NJ.make_batches([], 0) == []


def test_user_text_has_only_ids_and_names():
    t = NJ.user_text([("eggplant", "aubergine"), ("rice", "brown rice")])
    assert t.splitlines()[0] == "Pairs:" and json.loads(t.splitlines()[1]) == {"id": 1, "reference": "eggplant", "predicted": "aubergine"}
    assert "/" not in t.replace("Judge each of the 2 pair ids once.", "") and "results" not in t


def test_parse_verdicts():
    ok = json.dumps({"judgments": [{"id": 1, "relation": "same", "confidence": "high"}, {"id": 2, "relation": "group", "confidence": "low"}]})
    got, prob = NJ.parse_verdicts(ok, 2)
    assert got == {1: ("same", "high"), 2: ("group", "low")} and prob == []
    got, prob = NJ.parse_verdicts(ok, 3)
    assert set(got) == {1, 2}                                     # id 3 simply missing: the runner re-asks it
    dup = json.dumps({"judgments": [{"id": 1, "relation": "same", "confidence": "high"}, {"id": 1, "relation": "different", "confidence": "high"}]})
    got, prob = NJ.parse_verdicts(dup, 2)
    assert got == {} and any("duplicate" in p for p in prob)
    bad = json.dumps({"judgments": [{"id": 1, "relation": "similar", "confidence": "high"}, {"id": 9, "relation": "same", "confidence": "high"}]})
    got, prob = NJ.parse_verdicts(bad, 2)
    assert got == {} and len(prob) == 2
    assert NJ.parse_verdicts("not json", 2)[0] == {} and NJ.parse_verdicts('{"a": 1}', 2)[0] == {}


# ------------------------------------------------------------------------------------------------------------------ the judge runner
PAIRS = [("rice", "brown rice"), ("brown rice", "rice"), ("apple", "pear"), ("rice", "rice"), ("bread", "sourdough bread")] + [(f"food{i}", f"other{i}") for i in range(52)]


def test_runner_request_cache_judgments_and_secrets(env):
    api = FakeAPI(rule_basic)
    s = run_judge(env, PAIRS, api, role="J1")
    assert s["requests"] == 3 and s["calls"] == 3 and s["missing"] == 0 and s["usd"] > 0
    # request content: strict schema, rubric verbatim, effort recorded, no temperature, no reasoning blobs, no key in the body, names only
    b = api.bodies[0]
    assert b["instructions"] == NJ.INSTRUCTIONS and b["text"]["format"]["strict"] is True and b["text"]["format"]["schema"] == NJ.SCHEMA
    assert "temperature" not in b and "include" not in b and b["store"] is False and b["reasoning"] == {"effort": "low"} and b["model"] == "gpt-6-luna"
    assert all(FAKE_KEY not in json.dumps(x) for x in api.bodies) and set(api.auth) == {f"Bearer {FAKE_KEY}"}
    # verdicts stored once per pair, one line per pair and judge, rubric hash and returned model id recorded
    lines = [json.loads(x) for x in (env / "judgments.jsonl").read_text().splitlines()]
    assert len(lines) == len(PAIRS) and {x["run"] for x in lines} == {"j1a"} and {x["rubric"] for x in lines} == {NJ.RUBRIC_HASH} and {x["model"] for x in lines} == {"gpt-6-luna"}
    v = {(x["ref"], x["pred"]): x["relation"] for x in lines}
    assert v[("rice", "brown rice")] == "narrower" and v[("brown rice", "rice")] == "broader" and v[("apple", "pear")] == "different"
    assert set(lines[0]) == {"ref", "pred", "relation", "confidence", "model", "req_model", "rubric", "run"}
    assert json.loads((env / "judges.json").read_text())["J1"]["run"] == "j1a"
    # nothing on disk contains the key: cache files, ledger, spend record, judgments
    for p in env.rglob("*"):
        if p.is_file():
            assert FAKE_KEY not in p.read_text(errors="ignore"), p
    assert (env / "spend.json").exists() and json.loads((env / "spend.json").read_text())["total_usd"] == pytest.approx(NJ.spend_now(env / "llm_cache"))
    # a second run of the same run id sends nothing; the same batches under another run id are served from the request cache
    s2 = run_judge(env, PAIRS, api)
    assert s2["requests"] == 0 and len(api.bodies) == 3
    s3 = run_judge(env, PAIRS, api, run="j1a_copy")
    assert s3["cache_hits"] == 3 and s3["calls"] == 0 and len(api.bodies) == 3
    # a different shuffle is a different request
    s4 = run_judge(env, PAIRS, api, run="j1b", seed=2)
    assert s4["calls"] == 3 and len(api.bodies) == 6


def test_runner_reasks_unanswered_pairs_and_never_defaults(env):
    api = FakeAPI(rule_basic, omit={1: {3}})
    s = run_judge(env, PAIRS[:20], api)
    assert s["repairs"] == 1 and s["missing"] == 0 and len(api.bodies) == 2
    assert len((env / "judgments.jsonl").read_text().splitlines()) == 20
    never = FakeAPI(rule_basic, omit={1: {3}, 2: {1}, 3: {1}})
    s = run_judge(env, PAIRS[:20], never, run="j1x", seed=7, role="J1")
    assert s["missing"] == 1
    assert len([x for x in (env / "judgments.jsonl").read_text().splitlines() if json.loads(x)["run"] == "j1x"]) == 19
    assert not (env / "judges.json").exists()                                           # a run with a missing verdict is not recorded as a judge


def test_budget_stop_sends_nothing(env, monkeypatch):
    api = FakeAPI(rule_basic)
    monkeypatch.setattr(NJ, "TRACK_CAP_USD", 0.00001)
    with pytest.raises(NJ.BudgetStop):
        run_judge(env, PAIRS, api)
    assert api.bodies == []
    monkeypatch.setattr(NJ, "TRACK_CAP_USD", 6.0)
    (env / "llm_cache").mkdir(exist_ok=True)
    (env / "llm_cache" / "ledger.jsonl").write_text(json.dumps(dict(model="gpt-6-luna", usd=5.9999, tag="x")) + "\n")
    with pytest.raises(NJ.BudgetStop):
        run_judge(env, PAIRS, api, run="other", seed=5, model="gpt-6.2-sol")
    assert api.bodies == []


def test_dry_run_estimates_without_sending(env):
    api = FakeAPI(rule_basic)
    s = run_judge(env, PAIRS, api, dry_run=True)
    assert api.bodies == [] and s["estimate"]["requests"] == 3 and s["estimate"]["usd"] > 0 and not s["estimate"]["measured"]
    run_judge(env, PAIRS, api)
    s = run_judge(env, PAIRS, api, run="j1b", seed=2, dry_run=True)
    assert s["estimate"]["measured"] and s["estimate"]["out_per_pair"] == pytest.approx(3 * 400 / len(PAIRS))


def test_error_text_never_carries_the_key(env):
    body = json.dumps({"error": {"message": f"Incorrect API key provided: sk-proj-********************************ABCD. {FAKE_KEY} is wrong."}}).encode()

    def opener(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(body))
    with pytest.raises(NJ.JudgeError) as e:
        run_judge(env, PAIRS[:5], opener)
    msg = str(e.value)
    assert FAKE_KEY not in msg and "ABCD" not in msg and "HTTP 401" in msg
    assert "sk-" not in NJ.scrub(f"x {FAKE_KEY} y sk-abc-**** Bearer {FAKE_KEY}", FAKE_KEY)
    for p in env.rglob("*"):
        if p.is_file():
            assert FAKE_KEY not in p.read_text(errors="ignore")


def test_offline_replay_needs_no_key_and_misses_raise(env):
    api = FakeAPI(rule_basic)
    run_judge(env, PAIRS, api)
    s = NJ.judge_pairs(PAIRS, model="gpt-6-luna", run="replay", seed=1, offline=True, cache_dir=env / "llm_cache", judgments_path=env / "judgments.jsonl", log=lambda *_: None)
    assert s["calls"] == 0 and s["cache_hits"] == 3
    with pytest.raises(Exception, match="offline"):
        NJ.judge_pairs(PAIRS, model="gpt-6-luna", run="replay2", seed=99, offline=True, cache_dir=env / "llm_cache", judgments_path=env / "judgments.jsonl", log=lambda *_: None)


def test_key_comes_from_the_key_file_only(monkeypatch, tmp_path):
    f = tmp_path / "k.env"
    f.write_text("OPENAI_API_KEY=sk-from-file-123\n")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-environment-999")
    monkeypatch.setattr(NJ, "KEY_FILE", str(f))
    assert NJ.load_key() == "sk-from-file-123"
    f.write_text("OTHER=1\n")
    with pytest.raises(SystemExit):
        NJ.load_key()


def test_model_restrictions_follow_the_project_rule():
    with pytest.raises(SystemExit):
        NJ.make_client("gpt-6-astra", key=FAKE_KEY)
    with pytest.raises(SystemExit):
        NJ.make_client("gpt-6.2-sol-healthcare", key=FAKE_KEY)


# ------------------------------------------------------------------------------------------------------------------ controls and statistics
def test_control_scoring_and_pass_rule():
    perfect = {(a, b): e for a, b, e in NJ.CONTROLS}
    sc = NJ.score_controls(perfect)
    assert (sc["five"], sc["binary"], sc["passed"]) == (42, 42, True)
    v = dict(perfect)
    for a, b, e in NJ.CONTROLS[:6]:                                                      # six five-way misses: same -> narrower (binary still right)
        v[(a, b)] = "narrower"
    sc = NJ.score_controls(v)
    assert (sc["five"], sc["binary"]) == (36, 42) and sc["passed"]
    v[(NJ.CONTROLS[6][0], NJ.CONTROLS[6][1])] = "different"                              # same -> different: binary 41, five 35
    sc = NJ.score_controls(v)
    assert (sc["five"], sc["binary"], sc["passed"]) == (35, 41, False)
    v = dict(perfect)
    for a, b, e in NJ.CONTROLS[-3:]:
        v[(a, b)] = "same"                                                                # three binary misses: binary 39
    sc = NJ.score_controls(v)
    assert sc["binary"] == 39 and not sc["passed"]
    assert not NJ.score_controls({})["passed"]


def test_kappa_auc_f1_threshold_prf():
    assert NJ.cohen_kappa(list("aabb"), list("aabb")) == pytest.approx(1.0)
    assert NJ.cohen_kappa(list("aabb"), list("abab")) == pytest.approx(0.0)
    assert NJ.cohen_kappa(list("aabb"), list("bbaa")) == pytest.approx(-1.0)
    a, b = ["x"] * 45 + ["y"] * 5 + ["x"] * 25 + ["y"] * 25, ["x"] * 45 + ["x"] * 5 + ["y"] * 25 + ["y"] * 25
    assert NJ.cohen_kappa(a, b) == pytest.approx(0.4)                                    # agreement 0.70, chance 0.5 -> (0.7 - 0.5) / (1 - 0.5)
    k, lo, hi = NJ.kappa_ci(list("aabbab" * 10), list("aabbba" * 10), B=200)
    assert lo <= k <= hi
    assert NJ.roc_auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0 and NJ.roc_auc([1, 2, 3, 4], [1, 1, 0, 0]) == 0.0 and NJ.roc_auc([1, 1, 1, 1], [0, 1, 0, 1]) == 0.5
    assert NJ.roc_auc([1, 2, 2, 3], [0, 1, 0, 1]) == pytest.approx(0.875)                   # three wins and one tie out of four pairs
    assert NJ.roc_auc([0.1, 0.4, 0.35, 0.8], [0, 0, 1, 1]) == pytest.approx(0.75)           # the textbook example
    t, f1 = NJ.best_f1_threshold([0.1, 0.2, 0.8, 0.9, 0.85], [0, 0, 1, 1, 1])
    assert t == pytest.approx(0.8) and f1 == pytest.approx(1.0)
    t, f1 = NJ.best_f1_threshold([0.5, 0.5, 0.5], [1, 0, 1])
    assert t == 0.5 and f1 == pytest.approx(0.8)
    assert NJ.prf(np.array([1, 1, 0, 0], bool), np.array([1, 0, 1, 0], bool)) == (0.5, 0.5, 0.5)


def test_bootstrap_draws_are_the_scorers():
    rng = np.random.default_rng(3)
    k = rng.integers(0, 5, 12).astype(float)
    n = np.full(12, 5.0)
    idx = NJ.boot_idx(12, 300, 0)
    r0 = np.random.default_rng(0)
    seq = np.array([r0.integers(0, 12, 12) for _ in range(300)])
    assert np.array_equal(idx, seq)
    p, lo, hi = NJ.ratio_ci(k, n, idx)
    d = [np.concatenate([[k[i] / 5] * 5 for i in s]).mean() for s in seq]
    assert p == pytest.approx(k.sum() / n.sum()) and lo == pytest.approx(np.percentile(d, 2.5)) and hi == pytest.approx(np.percentile(d, 97.5))
    v = rng.normal(size=12)
    m, mlo, mhi = NJ.median_ci(v, idx)
    dm = [np.median(v[s]) for s in seq]
    assert m == pytest.approx(np.median(v)) and mlo == pytest.approx(np.percentile(dm, 2.5)) and mhi == pytest.approx(np.percentile(dm, 97.5))


# ------------------------------------------------------------------------------------------------------------------ rows, levels, what-ifs
def write_rows(d: Path, rows, scenes=None, cand=None):
    d.mkdir(parents=True, exist_ok=True)
    cols = ["arm", "scene", "gid", "true_name", "V_g", "found", "V_hat", "pred_name", "exact", "price", "true_kcal", "pred_kcal"]
    with open(d / "rows_items.csv", "w") as f:
        f.write(",".join(cols) + "\n")
        for r in rows:
            f.write(",".join(str(r.get(c, "")) for c in cols) + "\n")
    if scenes is not None:
        scols = ["arm", "scene", "kcal_pop", "tot_k_ape", "tot_k_sgn"]
        with open(d / "rows_scenes.csv", "w") as f:
            f.write(",".join(scols) + "\n")
            for r in scenes:
                f.write(",".join(str(r.get(c, "")) for c in scols) + "\n")
    if cand is not None:
        with open(d / "a5_candidates.csv", "w") as f:
            f.write("cap,scene,inst,rank,name,is_true_exact,is_true_price,true_name\n")
            for r in cand:
                f.write(",".join(str(x) for x in r) + "\n")


def item(arm, scene, gid, true, pred, found=1, v_g=100.0, v_hat=100.0, exact=0, price=0, tk=200.0, pk=100.0):
    return dict(arm=arm, scene=scene, gid=gid, true_name=true, pred_name=pred, found=found, V_g=v_g, V_hat=v_hat, exact=exact, price=price, true_kcal=tk, pred_kcal=pk)


def test_collect_pairs_from_row_and_candidate_files(tmp_path):
    write_rows(tmp_path / "s1", [item("A", "s1", 1, "Gyoza", "dumpling"), item("B", "s1", 1, "Gyoza", "dumpling"), item("A", "s2", 1, "Egg", "Egg"), item("A", "s2", 2, "Egg", "", found=0),
                                 item("A", "s2", 3, "French_fry", "french fries"), item("A", "s2", 4, "Cookies", "cookie")], cand=[("T0", "s1", "1", 1, "potsticker", 0, 0, "gyoza"), ("T0", "s1", "1", 2, "gyoza", 1, 1, "Gyoza")])
    pairs = NJ.collect_pairs({"x": tmp_path / "s1"}, {"x": tmp_path / "s1" / "a5_candidates.csv"})
    got = {(p["ref"], p["pred"]): p for p in pairs}
    assert set(got) == {("gyoza", "dumpling"), ("gyoza", "potsticker"), ("french fry", "french fries"), ("cookies", "cookie")}     # identical forms and missed items are left out
    assert got[("gyoza", "dumpling")]["row_x"] == 2 and got[("gyoza", "potsticker")]["cand_x"] == 1
    assert got[("cookies", "cookie")]["exact"] == 1 and got[("gyoza", "dumpling")]["exact"] == 0
    assert got[("french fry", "french fries")]["exact"] == 0                               # norm_name turns 'fries' into 'frie': the registered exact level misses this one
    assert len({p["id"] for p in pairs}) == 4


def make_set(tmp_path, name="sealed"):
    rows, scenes = [], []
    truth = {("s1", 1): ("rice", 100, 130.0), ("s1", 2): ("apple", 50, 26.0), ("s2", 1): ("gyoza", 80, 160.0), ("s2", 2): ("egg", 60, 90.0)}
    preds = {"BASE": {("s1", 1): "brown rice", ("s1", 2): "pear", ("s2", 1): "dumpling", ("s2", 2): "egg"},
             "FROZEN1": {("s1", 1): "rice", ("s1", 2): "fruit", ("s2", 1): "potstickers", ("s2", 2): None}}
    for arm, pr in preds.items():
        for (sc, g), (t, vg, tk) in truth.items():
            p = pr[(sc, g)]
            found = int(p is not None)
            rows.append(item(arm, sc, g, t, p or "", found=found, v_g=vg, v_hat=vg * 1.1 if found else 0.0, exact=int(found and p == t), price=int(found and p in (t, "brown rice")), tk=tk,
                             pk=(tk * 0.5 if found else 0.0)))
    for arm in preds:
        for sc in ("s1", "s2"):
            rs = [r for r in rows if r["arm"] == arm and r["scene"] == sc]
            tk = sum(r["true_kcal"] for r in rs)
            pk = sum(r["pred_kcal"] for r in rs) + 10.0                                                  # 10 kcal of extras
            scenes.append(dict(arm=arm, scene=sc, kcal_pop=1, tot_k_ape=100 * abs(pk / tk - 1), tot_k_sgn=100 * (pk / tk - 1)))
    write_rows(tmp_path / name, rows, scenes)
    return tmp_path


V_TOY = {("rice", "brown rice"): "narrower", ("apple", "pear"): "different", ("apple", "fruit"): "group", ("gyoza", "dumpling"): "same", ("gyoza", "potstickers"): "same"}


def test_levels_from_rows(tmp_path):
    make_set(tmp_path)
    sl = NJ.SetLv("sealed", {**V_TOY, ("apple", "fruit"): "group"}, None, B=50, sets={"sealed": tmp_path / "sealed"})
    base, fro = sl.lv["BASE"], sl.lv["FROZEN1"]
    # order (s1,1) rice, (s1,2) apple, (s2,1) gyoza, (s2,2) egg
    assert list(base["exact"]) == [0, 0, 0, 1] and list(base["judge_same"]) == [0, 0, 1, 1] and list(base["judge_ok"]) == [1, 0, 1, 1] and list(base["price"]) == [1, 0, 0, 1]
    assert list(fro["exact"]) == [1, 0, 0, 0] and list(fro["judge_ok"]) == [1, 0, 1, 0] and list(fro["judge_same"]) == [1, 0, 1, 0]     # the missed egg stays wrong everywhere
    for a in (base, fro):
        assert (a["exact"] <= a["judge_same"]).all() and (a["judge_same"] <= a["judge_ok"]).all()
    assert sl.rate("BASE", "judge_ok")[0] == pytest.approx(0.75)
    assert sl.diff("FROZEN1", "BASE", "judge_ok")[0] == pytest.approx((2 - 3) / 4)
    with pytest.raises(KeyError):
        NJ.SetLv("sealed", {}, None, B=50, sets={"sealed": tmp_path / "sealed"})                 # an unjudged pair is an error, never a default


def test_second_judge_columns_and_both_ok(tmp_path):
    make_set(tmp_path)
    V2 = dict(V_TOY)
    V2[("rice", "brown rice")] = "different"
    sl = NJ.SetLv("sealed", V_TOY, V2, B=50, sets={"sealed": tmp_path / "sealed"})
    base = sl.lv["BASE"]
    assert list(base["j2_ok"]) == [0, 0, 1, 1] and list(base["both_ok"]) == [0, 0, 1, 1] and list(base["judge_ok"]) == [1, 0, 1, 1]


def test_whatif_arithmetic_by_hand(tmp_path):
    make_set(tmp_path)
    sets = {"sealed": tmp_path / "sealed"}
    sl = NJ.SetLv("sealed", V_TOY, None, B=50, sets=sets)
    NJ_SETS = dict(NJ.SETS)
    NJ.SETS["sealed"] = sets["sealed"]
    try:
        data = NJ.kcal_scene_data("sealed", "BASE", sl, sets)
    finally:
        NJ.SETS.clear()
        NJ.SETS.update(NJ_SETS)
    assert data["scenes"] == ["s1", "s2"] and list(data["tk"]) == pytest.approx([130 + 26, 160 + 90])
    # scene s1: true 130 + 26 = 156 kcal; pred rows 65 + 13 = 78, extras 10 -> other recovered = 10
    assert data["other"] == pytest.approx([10.0, 10.0])
    assert data["pub_ape"][0] == pytest.approx(100 * abs((78 + 10) / (130 + 26) - 1))
    ape, n_rep, n_found = NJ.whatif_ape(data, lambda r: r["price"] == 0 and r["true"] == "apple")
    # s1: apple row re-priced to V_hat * true_kcal / V_g = 55 * 26 / 50 = 28.6 instead of 13 -> pk = 65 + 28.6 + 10
    assert n_rep == 1 and n_found == 4 and ape[0] == pytest.approx(100 * abs((65 + 28.6 + 10) / 156 - 1))
    ape_all, n_all, _ = NJ.whatif_ape(data, lambda r: True)
    # every found item re-priced at the true kcal per mL: V_hat / V_g = 1.1 -> 1.1 x true kcal (+ extras)
    assert n_all == 4 and ape_all[0] == pytest.approx(100 * abs((1.1 * 156 + 10) / 156 - 1))


def test_reversal_stats():
    V1 = {("rice", "brown rice"): "narrower", ("spaghetti", "pasta"): "broader", ("a", "b"): "same", ("c", "d"): "different", ("e", "f"): "narrower"}
    Vrev = {("brown rice", "rice"): "broader", ("pasta", "spaghetti"): "narrower", ("b", "a"): "narrower", ("d", "c"): "different", ("f", "e"): "different"}
    r = NJ.reversal_stats(V1, Vrev)
    assert r["n"] == 5 and r["violations"] == {"same": 1, "narrower": 1, "broader": 0} and r["ok_flips"] == 1


# ------------------------------------------------------------------------------------------------------------------ similarity
def toy_pairs(n=60):
    return [dict(id=f"p{i:03d}", ref=f"r{i}", pred=f"q{i}", exact=0, row_sealed=1, row_val=0, row_dev=0, cand_val=0, cand_dev=0) for i in range(n)]


def test_similarity_eval_perfect_and_random():
    pairs = toy_pairs(80)
    V1 = {(p["ref"], p["pred"]): ("same" if i % 2 == 0 else "different") for i, p in enumerate(pairs)}
    perfect = {"openai": {p["id"]: (0.9 if i % 2 == 0 else 0.2) for i, p in enumerate(pairs)}, "local": {}}
    res = NJ.similarity_eval(pairs, V1, None, perfect)
    row = [r for r in res["rows"] if r["population"] == "all pairs" and r["target"] == "judge_ok"][0]
    assert row["auc"] == 1.0 and row["f1"] == pytest.approx(1.0) and row["prec"] == 1.0
    assert res["nA"] + res["nB"] == 80 and not (res["A"] & res["B"])
    assert len(res["lists"]) == 2
    rng = np.random.default_rng(0)
    noise = {"openai": {p["id"]: float(rng.random()) for p in pairs}, "local": {}}
    row = [r for r in NJ.similarity_eval(pairs, V1, None, noise)["rows"] if r["population"] == "all pairs" and r["target"] == "judge_ok"][0]
    assert 0.3 < row["auc"] < 0.7
    exact_only = [dict(p, exact=1) for p in pairs]
    assert NJ.similarity_eval(exact_only, V1, None, perfect)["n"] == 0                  # exact pairs are not part of the comparison


def test_cosine_table_and_embeddings_through_a_fake_endpoint(env, monkeypatch):
    names = ["apple", "pear", "gyoza", "dumpling"]
    calls = []

    def opener(req, timeout=0):
        body = json.loads(req.data)
        calls.append(body)
        assert body["model"] == NJ.EMBED_MODEL and set(body["input"]) <= set(names) and "Bearer" in req.get_header("Authorization")
        vec = {"apple": [1, 0, 0], "pear": [0.8, 0.6, 0], "gyoza": [0, 1, 0], "dumpling": [0, 0.6, 0.8]}
        return FakeResp({"model": NJ.EMBED_MODEL, "usage": {"prompt_tokens": 8, "total_tokens": 8}, "data": [{"index": i, "embedding": vec[n]} for i, n in enumerate(body["input"])]})
    v = NJ.embed_names_openai(names, cache_dir=env / "llm_cache", opener=opener, key=FAKE_KEY, log=lambda *_: None)
    assert len(calls) == 1 and v["pear"] == [0.8, 0.6, 0]
    NJ.embed_names_openai(names, cache_dir=env / "llm_cache", opener=opener, key=FAKE_KEY, log=lambda *_: None)
    assert len(calls) == 1                                                              # cached
    assert NJ.spend_now(env / "llm_cache") == pytest.approx(8 * NJ.EMBED_USD_PER_M / 1e6)
    monkeypatch.setattr(NJ, "EXT", env)
    NJ.store_vectors("openai", v, {"model": NJ.EMBED_MODEL})
    pairs = [dict(id="x1", ref="apple", pred="pear", exact=0), dict(id="x2", ref="gyoza", pred="dumpling", exact=0)]
    tab = NJ.cosine_table(pairs)
    assert float(tab[0]["cos_openai"]) == pytest.approx(0.8) and float(tab[1]["cos_openai"]) == pytest.approx(0.6) and tab[0]["cos_local"] == ""
    for p in env.rglob("*"):
        if p.is_file():
            assert FAKE_KEY not in p.read_text(errors="ignore")


# ------------------------------------------------------------------------------------------------------------------ sheets and agreement
def judged_world(n=400):
    pairs = []
    for i in range(n):
        rel = NJ.RELATIONS[i % 5]
        pairs.append(dict(id=NJ.pair_id(f"r{i}", f"p{i}"), ref=f"r{i}", pred=f"p{i}", exact=0, row_sealed=int(i % 3 != 0), row_val=0, row_dev=0, cand_val=int(i % 3 == 0), cand_dev=0))
    runs = {"j1a": {}, "j2": {}}
    for i, p in enumerate(pairs):
        rel = NJ.RELATIONS[i % 5]
        runs["j1a"][(p["ref"], p["pred"])] = dict(relation=rel, confidence="high", model="m1")
        runs["j2"][(p["ref"], p["pred"])] = dict(relation=(rel if i % 7 else "different"), confidence="medium", model="m2")
    return pairs, runs, {"J1": {"run": "j1a", "model": "m1"}, "J2": {"run": "j2", "model": "m2"}}


def test_sheets_are_blind_seeded_and_stratified(tmp_path):
    pairs, runs, judges = judged_world()
    info = NJ.make_sheets(pairs, runs, judges, tmp_path)
    hc = list(__import__("csv").DictReader(open(tmp_path / "human_check.csv")))
    key = {r["id"]: r for r in __import__("csv").DictReader(open(tmp_path / "human_check_key.csv"))}
    assert len(hc) == 60 and set(hc[0]) == {"id", "reference", "predicted", "verdict"} and all(r["verdict"] == "" for r in hc)
    assert collections.Counter(key[r["id"]]["J1_relation"] for r in hc) == {r: 12 for r in NJ.RELATIONS}
    assert "J1" not in (tmp_path / "human_check.csv").read_text().splitlines()[0]
    bl = NJ.read_tsv(tmp_path / "blind_sample.tsv")
    assert len(bl) == 300 and list(bl[0]) == ["id", "reference", "predicted"] and info["blind_sample"] == {r: 60 for r in NJ.RELATIONS}
    txt = (tmp_path / "blind_sample.tsv").read_text()
    assert all(r not in txt.split("\n", 1)[1] for r in NJ.RELATIONS)                    # no verdict anywhere in the blind file
    rub = (tmp_path / "rubric.md").read_text()
    assert NJ.RUBRIC in rub and "TSV" in rub and "gpt" not in rub
    dis = NJ.read_tsv(tmp_path / "disagreements.tsv")
    assert len(dis) == info["disagreements"] > 0 and all((d["J1"] in NJ.OK_RELATIONS) != (d["J2"] in NJ.OK_RELATIONS) for d in dis)
    # seeded: a second call gives the same files
    before = (tmp_path / "blind_sample.tsv").read_text(), (tmp_path / "human_check.csv").read_text()
    NJ.make_sheets(pairs, runs, judges, tmp_path)
    assert before == ((tmp_path / "blind_sample.tsv").read_text(), (tmp_path / "human_check.csv").read_text())


def test_blind_sample_short_stratum_is_filled_from_the_others(tmp_path):
    pairs, runs, judges = judged_world(400)
    for i, p in enumerate(pairs):                                                          # make 'group' rare: 10 pairs
        runs["j1a"][(p["ref"], p["pred"])]["relation"] = "group" if i < 10 else ["same", "narrower", "broader", "different"][i % 4]
    info = NJ.make_sheets(pairs, runs, judges, tmp_path)
    assert info["blind_sample"]["group"] == 10 and sum(info["blind_sample"].values()) == 300


def test_agreement_command_prints_kappa_for_both_judges(env, monkeypatch, capsys):
    pairs, runs, judges = judged_world(100)
    NJ.write_tsv(env / "out" / "pairs.tsv", pairs, NJ.PAIR_COLS)
    NJ.append_judgments([dict(ref=k[0], pred=k[1], relation=v["relation"], confidence=v["confidence"], model=v["model"], req_model=v["model"], rubric=NJ.RUBRIC_HASH, run=run)
                         for run, d in runs.items() for k, v in d.items()])
    NJ.JUDGES.write_text(json.dumps(judges))
    other = env / "other.tsv"
    other.write_text("id\trelation\n" + "\n".join(f"{p['id']}\t{runs['j1a'][(p['ref'], p['pred'])]['relation']}" for p in pairs[:50]) + "\n")
    assert NJ.main(["agreement", str(other)]) == 0
    out = capsys.readouterr().out
    assert "J1 against the other verdicts: n = 50" in out and "kappa five-way 1.000" in out and "J2 against the other verdicts" in out
    other.write_text("id\trelation\nzzz\tsame\n")
    with pytest.raises(SystemExit):
        NJ.main(["agreement", str(other)])
    other.write_text("id\trelation\n" + f"{pairs[0]['id']}\tsimilar\n")
    with pytest.raises(SystemExit):
        NJ.main(["agreement", str(other)])


def test_shortlist_table_recomputes_flags_against_the_file_flags(tmp_path, monkeypatch):
    # one scene, one item: true name 'gyoza'; shortlist: potsticker (rank 1), dumpling, gyoza (rank 3) -> exact only in the top 10; judge_same at top-1 through the verdict
    d = tmp_path / "val"
    rows = [item("SEG", "s1", 1, "gyoza", "potsticker"), item("FROZEN1", "s1", 1, "gyoza", "gyoza", exact=1, price=1)]
    write_rows(d, rows, cand=[("T0", "s1", "1", 1, "potsticker", 0, 0, "gyoza"), ("T0", "s1", "1", 2, "dumpling", 0, 1, "gyoza"), ("T0", "s1", "1", 3, "gyoza", 1, 1, "gyoza"),
                              ("T2", "s1", "1", 1, "gyoza", 1, 1, "gyoza"), ("T2", "s1", "1", 2, "pear", 0, 0, "gyoza")])
    with open(d / "kcal_inputs.csv", "w") as f:
        f.write("label,arm,cap,scene,role,gid,true_name,a5_inst,a5_in_shortlist_exact,a5_in_shortlist_price\n")
        f.write("auto,SEG,T0,s1,scored,1,gyoza,1,1,1\nauto,FROZEN1,T2,s1,scored,1,gyoza,1,1,1\n")
    monkeypatch.setitem(NJ.SETS, "val", d)
    monkeypatch.setitem(NJ.CANDIDATES, "val", d / "a5_candidates.csv")
    V = {("gyoza", "potsticker"): "same", ("gyoza", "dumpling"): "same", ("gyoza", "pear"): "different"}
    sl = NJ.SetLv("val", V, None, B=50, sets={"val": d})
    idl = []
    md, csv_rows, good = NJ.table_t6({"val": sl}, V, None, idl)
    assert good
    got = {(r["capture"], r["top"], r["level"]): float(r["pct"]) for r in csv_rows}
    assert got[("T0", 1, "exact")] == 0 and got[("T0", 10, "exact")] == 100 and got[("T0", 1, "judge_same")] == 100 and got[("T0", 1, "price")] == 0 and got[("T0", 10, "price")] == 100
    assert got[("T2", 1, "exact")] == 100 and got[("T2", 10, "judge_ok")] == 100
    # a wrong flag in the committed file is caught
    (d / "a5_candidates.csv").write_text((d / "a5_candidates.csv").read_text().replace("T0,s1,1,3,gyoza,1,1", "T0,s1,1,3,gyoza,0,1"))
    assert not NJ.table_t6({"val": sl}, V, None, [])[2]


# ------------------------------------------------------------------------------------------------------------------ the committed data
REAL = NJ.SETS["sealed"] / "rows_items.csv"


@pytest.mark.skipif(not REAL.exists(), reason="committed row files not present")
def test_registered_levels_and_kcal_reproduce_from_the_committed_rows():
    """The identity checks of `score` on the real files: exact and price per arm, the per-plate kcal APE and the shortlist flags equal the scorer's published values
    (summary.json, point and interval, B = 10 000) and the numbers printed in docs/CONFIRM_RESULTS.md and docs/VAL_DEV_TABLE.md.  Needs no verdict: every pair is called 'different'."""
    V = collections.defaultdict(lambda: "different")
    sls = {s: NJ.SetLv(s, V, None, NJ.BOOT_B) for s in NJ.SETS}
    lines: list[str] = []
    assert NJ.identity_checks(sls, lines), "\n".join(lines[-60:])
    assert NJ.table_t5(sls, V, lines)[2], "\n".join(lines[-60:])
    assert NJ.table_t6(sls, V, None, lines)[2], "\n".join(lines[-60:])
    assert "FAIL" not in "\n".join(lines)


@pytest.mark.skipif(not REAL.exists(), reason="committed row files not present")
def test_pairs_file_matches_the_row_files_if_present():
    p = NJ.OUT / "pairs.tsv"
    if not p.exists():
        pytest.skip("pairs.tsv not written yet")
    assert [r["id"] for r in NJ.read_tsv(p)] == [r["id"] for r in NJ.collect_pairs()]


# ------------------------------------------------------------------------------------------------------------------ the committed judgments and tables
HAVE_JUDGMENTS = (NJ.OUT / "judges.json").exists() and (NJ.OUT / "judgments.jsonl").exists() and (NJ.OUT / "T1_levels.csv").exists()


@pytest.mark.skipif(not (REAL.exists() and HAVE_JUDGMENTS), reason="no committed judgments yet")
def test_committed_t1_equals_an_independent_plain_python_recomputation():
    """exact / price / judge_ok per arm and set recomputed straight from the CSV rows and the raw judgments.jsonl lines (no SetLv, no numpy), against T1_levels.csv."""
    import csv
    judges = json.loads((NJ.OUT / "judges.json").read_text())
    V1 = {}
    for line in (NJ.OUT / "judgments.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["run"] == judges["J1"]["run"] and r["rubric"] == NJ.RUBRIC_HASH:
            V1[(r["ref"], r["pred"])] = r["relation"]
    committed = {(r["set"], r["arm"], r["level"]): float(r["pct"]) for r in csv.DictReader(open(NJ.OUT / "T1_levels.csv"))}
    for sname, d in NJ.SETS.items():
        rows = list(csv.DictReader(open(d / "rows_items.csv")))
        for arm in NJ.ARMS_MAIN:
            sel = [r for r in rows if r["arm"] == arm]
            n = len(sel)
            ok = same = 0
            for r in sel:
                if int(r["exact"]):
                    ok += 1
                    same += 1
                elif r["found"] == "1" and r["pred_name"]:
                    ref, pred = NJ.judge_form(r["true_name"]), NJ.judge_form(r["pred_name"])
                    rel = "same" if ref == pred else V1[(ref, pred)]
                    ok += rel in ("same", "narrower", "broader")
                    same += rel == "same"
            assert committed[(sname, arm, "exact")] == pytest.approx(100 * sum(int(r["exact"]) for r in sel) / n, abs=1e-3)
            assert committed[(sname, arm, "price")] == pytest.approx(100 * sum(int(r["price"]) for r in sel) / n, abs=1e-3)
            assert committed[(sname, arm, "judge_ok")] == pytest.approx(100 * ok / n, abs=1e-3), (sname, arm)
            assert committed[(sname, arm, "judge_same")] == pytest.approx(100 * same / n, abs=1e-3), (sname, arm)


@pytest.mark.skipif(not (REAL.exists() and HAVE_JUDGMENTS), reason="no committed judgments yet")
def test_score_rebuilds_the_committed_tables_offline(tmp_path):
    """Every table is rebuilt from the committed files with no key and no network, byte for byte."""
    assert NJ.main(["score", "--out", str(tmp_path)]) == 0
    for fn in ("T1_levels.csv", "T2_differences.csv", "T3_pairs.csv", "T5_calorie_whatifs.csv", "T6_shortlist_recall.csv", "similarity_eval.csv", "tables.md", "identity_checks.md"):
        assert (tmp_path / fn).read_text() == (NJ.OUT / fn).read_text(), fn


def test_the_key_is_in_no_committed_file_and_no_cache():
    """The API key (read here into memory only, never printed) does not occur, whole or in any 12-character window, in the repo files of this track, the document, the spend record
    or the request caches (whose opaque reasoning blobs are long random-looking strings: a generic 'sk-' pattern would hit them by chance, a 12-character window of the key cannot)."""
    import re
    try:
        key = NJ.load_key()
    except SystemExit:
        pytest.skip("no key file on this machine")
    windows = [key[i:i + 12] for i in range(0, len(key) - 12, 4)]
    repo = [p for p in NJ.OUT.rglob("*") if p.is_file()] + [NJ.HERE.parents[2] / "docs" / "NAME_JUDGE.md", NJ.HERE, Path(__file__)]
    cache = []
    for base in (NJ.EXT / "llm_cache", NJ.EXT / "emb_cache"):
        if base.exists():
            cache += [p for p in base.rglob("*") if p.is_file()]
    cache += [p for p in NJ.EXT.glob("*.json*") if p.is_file()]
    bad = []
    for p in repo + cache:
        t = p.read_text(errors="ignore")
        if key in t or any(w in t for w in windows):
            bad.append(str(p))
    assert not bad, f"key text found in {len(bad)} file(s): {bad[:3]}"
    tests_text = Path(__file__).read_text()
    for p in NJ.OUT.rglob("*"):
        if p.is_file():
            assert not re.search(r"sk-(proj-)?[A-Za-z0-9_\-]{20,}", p.read_text(errors="ignore")), p                 # no key-shaped token in the committed result files either
    assert tests_text.count(FAKE_KEY) >= 1                                                                        # (the only key-shaped text in the tests is the fake one)
