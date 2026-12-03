"""kcalpath P6: mixing math on hand-computed examples, parsing, resolve, and the runner with a MOCKED client (no API call)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import kcalpath_p6 as P  # noqa: E402
from tools import kcalpath_llm as L  # noqa: E402
import test_kcalpath_llm as T  # noqa: E402

WATER = dict(d=1.0, k=0.0)
OIL = dict(d=0.92, k=884.0)


def test_combine_volume_water_oil():
    c = P.combine([dict(w=1, **WATER), dict(w=1, **OIL)], "volume")
    assert c["density"] == pytest.approx(0.96)
    assert c["kcal_ml"] == pytest.approx(0.5 * 0.92 * 8.84)                  # 4.0664
    assert c["kcal100"] == pytest.approx(4.0664 * 100 / 0.96)               # 423.58


def test_combine_mass_water_oil_differs():
    c = P.combine([dict(w=3, **WATER), dict(w=3, **OIL)], "mass")            # weights normalise
    assert c["kcal100"] == pytest.approx(442.0)
    assert c["density"] == pytest.approx(1 / (0.5 / 1.0 + 0.5 / 0.92))       # 0.95833
    assert c["kcal_ml"] == pytest.approx(4.42 * 0.958333333)
    v = P.combine([dict(w=1, **WATER), dict(w=1, **OIL)], "volume")
    assert abs(c["density"] - v["density"]) > 0.001 and abs(c["kcal100"] - v["kcal100"]) > 10


def test_single_component_is_identity():
    for b in ("mass", "volume"):
        c = P.combine([dict(w=5, d=0.668, k=130.0)], b)
        assert (c["density"], c["kcal100"]) == pytest.approx((0.668, 130.0))
        assert c["density_lo"] == pytest.approx(0.668 * 0.8) and c["density_hi"] == pytest.approx(0.668 * 1.2)
        assert c["kcal100_lo"] == pytest.approx(117.0) and c["kcal100_hi"] == pytest.approx(143.0)


def test_convert_basis_roundtrip_and_consistency():
    d = [1.0, 0.92]
    v = P.convert_basis([1, 1], d, "mass", "volume")
    assert v == pytest.approx([0.92 / 1.92, 1 / 1.92] if False else [(0.5 / 1.0) / (0.5 + 0.5 / 0.92), (0.5 / 0.92) / (0.5 + 0.5 / 0.92)])
    assert P.convert_basis(v, d, "volume", "mass") == pytest.approx([0.5, 0.5])
    # same physical mixture described either way gives the same composite
    m = P.combine([dict(w=1, **WATER), dict(w=1, **OIL)], "mass")
    wv = P.convert_basis([1, 1], d, "mass", "volume")
    vv = P.combine([dict(w=wv[0], **WATER), dict(w=wv[1], **OIL)], "volume")
    assert (vv["density"], vv["kcal100"], vv["kcal_ml"]) == pytest.approx((m["density"], m["kcal100"], m["kcal_ml"]))


def test_range_uses_given_bounds_and_contains_point():
    comps = [dict(w=1, d=1.0, k=100.0, d_lo=0.9, d_hi=1.1, k_lo=90, k_hi=110), dict(w=1, d=0.5, k=300.0)]
    c = P.combine(comps, "volume")
    assert c["density_lo"] == pytest.approx(0.5 * 0.9 + 0.5 * 0.4) and c["density_hi"] == pytest.approx(0.5 * 1.1 + 0.5 * 0.6)
    assert c["kcal_ml_lo"] == pytest.approx(0.5 * 0.9 * 90 / 100 + 0.5 * 0.4 * 270 / 100)
    for k in ("density", "kcal100", "kcal_ml"):
        assert c[f"{k}_lo"] <= c[k] <= c[f"{k}_hi"]


# ---- answers ---------------------------------------------------------------------------------------------------------------
def answer(**kw):
    a = dict(food_name="rice and apple", strict_match=False, table_row_unchanged=False, weight_basis="mass",
             components=[dict(name="rice", fndds_code="11000001", density_source="hand_table", density_row="white rice cooked", kcal_ml_row=None,
                              est_bulk_density_g_ml=0.7, est_kcal_per_100g=125.0, weight=2),
                         dict(name="apple", fndds_code="11000003", density_source="fndds_cup", density_row=None, kcal_ml_row=None,
                              est_bulk_density_g_ml=0.6, est_kcal_per_100g=50.0, weight=1)],
             bulk_density_g_ml=dict(estimate=0.7, low=0.6, high=0.8), kcal_per_100g=dict(estimate=100, low=90, high=110), kcal_per_ml=dict(estimate=0.7, low=0.6, high=0.8),
             confidence=0.6, reasoning="r", sources_used=["FNDDS 11000001"])
    a.update(kw)
    return a


def test_parse_strict_tolerant_invalid():
    a = answer()
    assert P.parse_answer(json.dumps(a))["mode"] == "strict"
    assert P.parse_answer("```json\n" + json.dumps(a) + "\n```")["mode"] == "strict"
    p = P.parse_answer("Here you go: " + json.dumps(a) + " done")
    assert p["valid"] and p["mode"] == "tolerant"
    assert not P.parse_answer("no json")["valid"]
    bad = answer(weight_basis="grams")
    r = P.parse_answer(json.dumps(bad))
    assert not r["valid"] and r["mode"] == "invalid" and r["answer"]["weight_basis"] == "grams"   # reported, not repaired
    assert not P.parse_answer(json.dumps(answer(components=[answer()["components"][0]] * 7)))["valid"]
    assert not P.parse_answer(json.dumps(answer(confidence=1.5)))["valid"]
    w = P.parse_answer(json.dumps(answer(bulk_density_g_ml=dict(estimate=0.7, low=0.9, high=0.8))))
    assert w["valid"] and any("not ordered" in x for x in w["warnings"])


def test_schema_is_strict_compatible():
    def walk(s):
        if isinstance(s, dict):
            if s.get("type") == "object":
                assert s["additionalProperties"] is False and set(s["required"]) == set(s["properties"])
            for v in s.values():
                walk(v)
        elif isinstance(s, list):
            for v in s:
                walk(v)
    walk(P.ANSWER_SCHEMA)


def test_prompt_contains_only_name(tmp_path):
    assert P.user_message(dict(name="pad thai")) == "Food: pad thai\nReturn the JSON answer."
    assert "measured volume" not in P.user_message(dict(name="x", volume_ml=300))
    assert "context: measured volume 300 mL" in P.user_message(dict(name="x", volume_ml=300), "name_volume")
    img = tmp_path / "c.jpg"
    img.write_bytes(b"jpg")
    blocks = P.user_message(dict(name="x", crops=[img]), "name_crops")
    assert blocks[0]["type"] == "image" and blocks[-1]["type"] == "text"
    with pytest.raises(ValueError):
        P.user_message(dict(name="x"), "name_volume")


def test_resolve_uses_table_values(tmp_path):
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    r = P.resolve(answer(), tb)
    rice, apple = r["components"]
    assert rice["kcal100"] == 130 and rice["density"] == 0.668 and rice["model_est"] == dict(density=0.7, kcal100=125.0)
    assert apple["kcal100"] == 52 and apple["density_src"] == "model"                 # the toy table has no cup density for apple
    assert r["unresolved_components"][0]["name"] == "apple" and r["unresolved_components"][0]["missing"] == ["density"]
    assert r["source"] == "table_composite" and not r["fully_resolved"]
    want = P.combine([dict(w=2, d=0.668, k=130), dict(w=1, d=0.6, k=52)], "mass")
    assert r["kcal100"] == pytest.approx(want["kcal100"]) and r["density"] == pytest.approx(want["density"])
    # model's own range widens the interval
    assert r["kcal100_lo"] <= 90 and r["kcal100_hi"] >= 110


def test_resolve_cup_density_and_model_only(tmp_path):
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    one = answer(strict_match=True, table_row_unchanged=True, components=[dict(name="rice", fndds_code="11000001", density_source="fndds_cup", density_row=None,
                                                                              kcal_ml_row=None, est_bulk_density_g_ml=None, est_kcal_per_100g=None, weight=1)])
    r = P.resolve(one, tb)
    assert r["fully_resolved"] and r["density"] == 0.69 and r["kcal100"] == 130 and r["components"][0]["density_src"] == "fndds_cup:11000001"
    nocomp = P.resolve(answer(components=[]), tb)
    assert nocomp["source"] == "model_only" and nocomp["density"] == 0.7 and not nocomp["fully_resolved"]


# ---- runner ----------------------------------------------------------------------------------------------------------------
def p6_script(n_items):
    s = []
    for _ in range(n_items):
        s += [T.msg([T.Blk(type="tool_use", id="a", name="search_nutrition", input={"query": "rice", "k": 3})], stop="tool_use", cw=50),
              T.msg([T.Blk(type="text", text=json.dumps(answer()))], cr=50)]
    return s


def test_run_names_cache_dedupe_offline_ledger(tmp_path):
    names = tmp_path / "names.txt"
    names.write_text("Rice and Apple\nrice and  apple\n# c\nOther dish\n")
    out = tmp_path / "out.jsonl"
    fake, cl = T.make(tmp_path, p6_script(2))
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    items = P.read_names(names)
    assert [i["name"] for i in items] == ["Rice and Apple", "Other dish"]
    s = P.run_items(items, cl, tb, out)
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert s["n"] == 2 and s["valid"] == 2 and s["invalid"] == 0 and s["tool_calls"] == 2 and len(fake.requests) == 4
    assert rows[0]["valid"] and rows[0]["resolved"]["source"] == "table_composite" and rows[0]["n_tool_calls"] == 1 and rows[0]["cost_usd"] > 0
    assert (tmp_path / "cache/ledger.jsonl").exists()
    # same names again with a fresh out file: all served from the disk cache
    fake2, cl2 = T.make(tmp_path, [])
    s2 = P.run_items(items, cl2, tb, tmp_path / "out2.jsonl")
    assert s2["n"] == 2 and fake2.requests == [] and cl2.n_calls == 0
    # resume: existing ids in the out file are skipped
    assert P.run_items(items, cl2, tb, out)["n"] == 0
    # offline replay
    cl3 = L.LLMClient(L.AnthropicBackend(), cache_dir=tmp_path / "cache", offline=True)
    assert P.run_items(items, cl3, tb, tmp_path / "out3.jsonl")["valid"] == 2
    # the request system prompt is the stable P6 prompt and the user turn holds only the name
    assert fake.requests[0]["messages"][0]["content"] == "Food: Rice and Apple\nReturn the JSON answer."
    assert fake.requests[0]["system"][0]["text"] == P.SYSTEM
    assert fake.requests[0]["output_config"]["format"]["schema"] == P.ANSWER_SCHEMA


def test_invalid_answer_counted_not_repaired(tmp_path):
    fake, cl = T.make(tmp_path, [T.msg([T.Blk(type="text", text="I think about 100 kcal")])])
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    s = P.run_items([dict(name="mystery", id="mystery")], cl, tb, tmp_path / "o.jsonl")
    row = json.loads((tmp_path / "o.jsonl").read_text())
    assert s["invalid"] == 1 and row["valid"] is False and row["resolved"] is None and row["raw_text"] == "I think about 100 kcal"


def test_no_key_refuses_and_nothing_leaks(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "ENV_FILES", ())
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_KEY", raising=False)
    monkeypatch.setattr(L, "find_key", lambda env=None, env_files=(): None)
    (tmp_path / "n.txt").write_text("rice\n")
    with pytest.raises(SystemExit) as e:
        P.main(["run", "--names", str(tmp_path / "n.txt"), "--out", str(tmp_path / "o.jsonl"), "--cache", str(tmp_path / "c"),
                "--backend", "anthropic"])
    assert "no Anthropic API key" in str(e.value)
    monkeypatch.setattr(L, "find_openai_key", lambda env=None, env_files=(): None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(SystemExit) as e2:
        P.main(["run", "--names", str(tmp_path / "n.txt"), "--out", str(tmp_path / "o.jsonl"), "--cache", str(tmp_path / "c"), "--backend", "openai"])
    assert "no OpenAI key" in str(e2.value)
    # offline with an empty cache: a miss, not a network call and not a key demand
    with pytest.raises(L.CacheMiss):
        P.main(["run", "--names", str(tmp_path / "n.txt"), "--out", str(tmp_path / "o.jsonl"), "--cache", str(tmp_path / "c"), "--offline",
                "--data", str(T.toy(tmp_path / "data"))])


def test_key_not_in_any_cache_file(tmp_path, monkeypatch):
    fake = T.FakeClient(p6_script(1))
    be = L.AnthropicBackend(client=fake, key=T.FAKE_KEY)
    cl = L.LLMClient(be, cache_dir=tmp_path / "cache")
    tb = L.ToolBox(T.toy(tmp_path / "data"), kcalml_csv=tmp_path / "none.csv")
    P.run_items([dict(name="rice and apple", id="x")], cl, tb, tmp_path / "o.jsonl")
    blob = "".join(p.read_text() for p in (tmp_path / "cache").rglob("*") if p.is_file()) + (tmp_path / "o.jsonl").read_text()
    assert T.FAKE_KEY not in blob and "sk-ant" not in blob
