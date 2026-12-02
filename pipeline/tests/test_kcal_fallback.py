"""Calorie fallback (foodscan/kcal_fallback.py + main._nutrition_fallback): a fake LLM client and a tiny fake nutrition table; no network, no FNDDS data."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from foodscan import kcal_fallback as K  # noqa: E402
from foodscan import main as fm  # noqa: E402
from foodscan import nutrition as N  # noqa: E402

TABLE = {
    "pasta": (158.0, 5.8, 31.0, 0.9),
    "rice": (130.0, 2.7, 28.0, 0.3),
    "chicken": (165.0, 31.0, 0.0, 3.6),
    "olive oil": (884.0, 0.0, 0.0, 100.0),
    "tomato": (18.0, 0.9, 3.9, 0.2),
    "lettuce": (15.0, 1.4, 2.9, 0.2),
}


def table(name):
    """The fake matcher: a table row when a table word occurs in the name (longest first), else None."""
    low = f" {str(name).lower()} "
    for k in sorted(TABLE, key=len, reverse=True):
        if f" {k} " in low:
            kc, p, c, f = TABLE[k]
            return {"kcal": kc, "protein_g": p, "carb_g": c, "fat_g": f, "source": "fake table", "matched": k}
    return None


GENERIC = {"kcal": 100.0, "protein_g": 5.0, "carb_g": 15.0, "fat_g": 3.0, "source": "generic_fallback", "matched": "median"}


class Chat:
    """Fake chat endpoint: answers[name] is the raw text (or an Exception to raise); counts calls."""
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, messages, model):
        n_fs = len(K.FEWSHOT)
        name = messages[1 + 2 * n_fs]["content"]
        repair = len(messages) > 2 + 2 * n_fs + 1
        key = name + "|repair" if repair else name
        self.calls.append(key)
        a = self.answers[key]
        if isinstance(a, Exception):
            raise a
        return a if isinstance(a, str) else json.dumps(a)


def ing(*pairs):
    return {"ingredients": [{"name": n, "fraction": f} for n, f in pairs]}


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("KCAL_FALLBACK_CACHE", str(tmp_path / "cache.json"))
    monkeypatch.setattr(K, "SHIPPED_CACHE", tmp_path / "no_shipped.json")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    K.reset()
    yield
    K.reset()


def price(name, chat=None, enabled=True):
    return K.price_per100(name, table_fn=table, generic_fn=lambda: GENERIC, enabled=enabled, chat=chat, model="fake")


def test_happy_path_mass_weighted():
    chat = Chat({"fajita": ing(("grilled chicken", 0.5), ("tomato", 0.3), ("olive oil", 0.2))})
    per, prov, warn = price("fajita", chat)
    assert prov["kind"] == "llm_ingredients" and per["source"] == "llm_ingredients"
    assert per["kcal"] == pytest.approx(0.5 * 165 + 0.3 * 18 + 0.2 * 884)
    assert per["protein_g"] == pytest.approx(0.5 * 31 + 0.3 * 0.9)
    assert [i["name"] for i in prov["ingredients"]] == ["grilled chicken", "tomato", "olive oil"]
    assert all(i["matched"] and "fraction" in i for i in prov["ingredients"]) and prov["model"] == "fake" and prov["cache_hit"] is False
    assert warn and "fajita" in warn


def test_single_ingredient_is_a_synonym():
    per, prov, _ = price("orzo", Chat({"orzo": ing(("cooked pasta", 1.0))}))
    assert prov["kind"] == "llm_ingredients" and per["kcal"] == 158.0 and len(prov["ingredients"]) == 1


def test_fraction_sum_renormalised_inside_range():
    per, prov, _ = price("xdish", Chat({"xdish": ing(("pasta", 0.55), ("tomato", 0.55))}))     # sums to 1.1
    assert per["kcal"] == pytest.approx(0.5 * 158 + 0.5 * 18) and prov["fraction_sum_raw"] == pytest.approx(1.1)
    assert sum(i["fraction"] for i in prov["ingredients"]) == pytest.approx(1.0, abs=1e-3)


@pytest.mark.parametrize("raw", ["not json at all", "{\"ingredients\": []}", "{\"ingredients\": \"pasta\"}", json.dumps(ing(("pasta", -1.0))),
                                 json.dumps(ing(("pasta", 0.0))), json.dumps({"ingredients": [{"name": "pasta"}]}),
                                 json.dumps(ing(*[(f"pasta {i}", 0.1) for i in range(9)])), json.dumps(ing(("", 1.0)))])
def test_bad_answers_fall_to_generic(raw):
    per, prov, warn = price("zzz", Chat({"zzz": raw}))
    assert prov["kind"] == "generic" and per is GENERIC and prov["fallback_reason"] and "generic" in warn


def test_fractions_out_of_range_rejected():
    for fr in ((0.3, 0.3), (0.9, 0.9, 0.9)):        # sums 0.6 and 2.7: outside [0.8, 1.2]
        per, prov, _ = price("zzz", Chat({"zzz": ing(*[("pasta", f) for f in fr])}))
        assert prov["kind"] == "generic" and "sum" in prov["fallback_reason"]


def test_mostly_unmatched_rejected_but_small_remainder_dropped():
    per, prov, _ = price("zzz", Chat({"zzz": ing(("pasta", 0.3), ("unobtainium", 0.7))}))
    assert prov["kind"] == "generic" and "matched" in prov["fallback_reason"]
    per, prov, _ = price("zzzb", Chat({"zzzb": ing(("pasta", 0.9), ("unobtainium", 0.1))}))     # 90 % matched: the rest dropped, recorded, renormalised
    assert prov["kind"] == "llm_ingredients" and per["kcal"] == pytest.approx(158.0)
    assert prov["dropped"] == [{"name": "unobtainium", "fraction": 0.1}] and prov["matched_mass"] == pytest.approx(0.9)


def test_repair_round_rescues_an_unmatched_ingredient_and_is_cached():
    chat = Chat({"zork": ing(("zorkium", 1.0)), "zork|repair": ing(("cooked pasta", 1.0))})
    per, prov, _ = price("zork", chat)
    assert prov["kind"] == "llm_ingredients" and per["kcal"] == 158.0 and chat.calls == ["zork", "zork|repair"]
    assert prov["repair"]["unmatched_first_answer"] == [{"name": "zorkium", "fraction": 1.0}]
    K.reset()
    per, prov, _ = K.price_per100("zork", table_fn=table, generic_fn=lambda: GENERIC, model="fake")      # both answers from the cache
    assert prov["kind"] == "llm_ingredients" and prov["cache_hit"] is True and prov["repair"]["cache_hit"] is True


def test_repair_round_failure_and_only_one_round():
    chat = Chat({"zork": ing(("zorkium", 1.0)), "zork|repair": ing(("zorkon", 1.0))})
    per, prov, _ = price("zork", chat)
    assert per is GENERIC and prov["kind"] == "generic" and "repair round" in prov["fallback_reason"] and len(chat.calls) == 2
    chat = Chat({"zork2": ing(("zorkium", 1.0)), "zork2|repair": ConnectionError("x")})
    per, prov, _ = price("zork2", chat)
    assert prov["kind"] == "generic" and "repair round: LLM call failed" in prov["fallback_reason"]


def test_head_noun_guard_rejects_a_state_word_match():
    rows = {"cooked farro": {"kcal": 64.0, "protein_g": 2, "carb_g": 12, "fat_g": 0.5, "source": "s", "matched": "Cereal, cooked, NFS"},
            "cooked pasta": {"kcal": 158.0, "protein_g": 6, "carb_g": 31, "fat_g": 1, "source": "s", "matched": "pasta"}}
    fn = lambda n: rows.get(n)          # noqa: E731
    assert not K.head_ok("cooked farro", rows["cooked farro"]) and K.head_ok("cooked pasta", rows["cooked pasta"])
    assert K.head_ok("grilled chicken breasts", {"matched": "Chicken breast, grilled"}) and K.head_ok("tomatoes", {"matched": "Tomato, raw"})
    per, prov, _ = K.price_per100("farro", table_fn=lambda n: None, generic_fn=lambda: GENERIC, per100_fn=fn, chat=Chat({"farro": ing(("cooked farro", 1.0)), "farro|repair": ing(("cooked pasta", 1.0))}), model="fake")
    assert prov["kind"] == "llm_ingredients" and per["kcal"] == 158.0       # the 64 kcal state-word row was refused, the repair round named a real row


def test_implausible_kcal_rejected():
    per, prov, _ = price("zzz", Chat({"zzz": ing(("olive oil", 1.0))}))      # 884 is inside; push it out with a made-up table row
    assert prov["kind"] == "llm_ingredients"
    T = lambda n: {"kcal": 1500.0, "protein_g": 0, "carb_g": 0, "fat_g": 0, "source": "s", "matched": "lard"} if "lard" in n else None
    per, prov, _ = K.price_per100("zzzfat", table_fn=T, generic_fn=lambda: GENERIC, chat=Chat({"zzzfat": ing(("lard", 1.0))}), model="fake")
    assert prov["kind"] == "generic" and "plausible" in prov["fallback_reason"]


def test_endpoint_unreachable_never_raises_and_is_not_retried():
    chat = Chat({"a": ConnectionError("down"), "b": ConnectionError("down")})
    per, prov, warn = price("a", chat)
    assert per is GENERIC and prov["kind"] == "generic" and "LLM call failed" in prov["fallback_reason"]
    assert len(chat.calls) == 1


def test_default_endpoint_down_flag_and_unconfigured(monkeypatch):
    per, prov, _ = K.price_per100("orzo", table_fn=table, generic_fn=lambda: GENERIC)           # OPENAI_BASE_URL unset, no cache
    assert prov["kind"] == "generic" and "OPENAI_BASE_URL" in prov["fallback_reason"]
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")                               # nothing listens: connection refused, fast
    calls = []

    def refused(messages, model):
        calls.append(1)
        raise ConnectionError("refused")
    monkeypatch.setattr(K, "default_chat", refused)                                              # what the openai client raises when nothing listens
    per, prov, _ = K.price_per100("orzo", table_fn=table, generic_fn=lambda: GENERIC)
    assert prov["kind"] == "generic" and K._DOWN[0] is True
    per, prov, _ = K.price_per100("farro", table_fn=table, generic_fn=lambda: GENERIC)           # second name: not even tried
    assert "unreachable earlier" in prov["fallback_reason"] and len(calls) == 1


def test_cache_hit_avoids_a_call_and_survives_a_new_process(tmp_path):
    chat = Chat({"orzo": ing(("pasta", 1.0))})
    price("orzo", chat)
    assert chat.calls == ["orzo"]
    per, prov, _ = price("  Orzo ", chat)                         # normalised key
    assert chat.calls == ["orzo"] and prov["cache_hit"] is True and per["kcal"] == 158.0
    K.reset()                                                    # new process: read from disk, no chat at all
    per, prov, _ = K.price_per100("orzo", table_fn=table, generic_fn=lambda: GENERIC, model="fake")
    assert prov["kind"] == "llm_ingredients" and prov["cache_hit"] is True
    assert json.loads((tmp_path / "cache.json").read_text())["entries"][f"fake|{K.PROMPT_VERSION}|orzo"]["raw"]


def test_cache_keyed_by_model_and_prompt_version(monkeypatch):
    chat = Chat({"orzo": ing(("pasta", 1.0))})
    price("orzo", chat)
    K.price_per100("orzo", table_fn=table, generic_fn=lambda: GENERIC, chat=chat, model="other-model")
    assert chat.calls == ["orzo", "orzo"]
    monkeypatch.setattr(K, "PROMPT_VERSION", "v-next")
    price("orzo", chat)
    assert len(chat.calls) == 3


def test_shipped_cache_is_read_and_never_rewritten(tmp_path, monkeypatch):
    shipped = tmp_path / "shipped.json"
    shipped.write_text(json.dumps({"entries": {K.cache_key("fake", "farro"): {"raw": json.dumps(ing(("rice", 1.0)))}}}))
    monkeypatch.setattr(K, "SHIPPED_CACHE", shipped)
    before = shipped.read_text()
    per, prov, _ = price("farro")
    assert prov["kind"] == "llm_ingredients" and prov["cache_hit"] is True
    price("orzo", Chat({"orzo": ing(("pasta", 1.0))}))
    assert shipped.read_text() == before


def test_existing_match_untouched_and_no_llm_call():
    chat = Chat({})
    per, prov, warn = price("tomato", chat)
    assert prov == {"kind": "table"} and per["source"] == "fake table" and warn is None and chat.calls == []


def test_disabled_and_unnamed():
    per, prov, _ = price("orzo", Chat({"orzo": ing(("pasta", 1.0))}), enabled=False)
    assert prov["kind"] == "generic"
    chat = Chat({})
    per, prov, warn = price("food", chat)                       # unnamed item: generic median, the LLM is not asked
    assert prov["kind"] == "generic" and chat.calls == [] and "unnamed" in warn
    per, prov, _ = K.price_per100("orzo", table_fn=table, generic_fn=lambda: None, enabled=False)
    assert per is None and prov["kind"] == "none"


# ---- main.py: items, provenance, dish totals ------------------------------------------------------------
def _item(i, name, kcal, mass=100.0, src="x"):
    return {"id": i, "name": name, "lookup_name": None, "mass_g": mass, "kcal": kcal, "protein_g": None if kcal is None else 1.0, "carb_g": None if kcal is None else 1.0,
            "fat_g": None if kcal is None else 1.0, "nutrition_source": None if kcal is None else src,
            "warnings": [] if kcal is not None else [f"{fm.NUTRITION_PREFIX}no nutrition data for '{name}' (not in nutrition_local.csv; FDC offline/disabled)"]}


@pytest.fixture
def patched_main(monkeypatch):
    monkeypatch.setattr(N, "local_per100g", lambda n, *a, **k: table(n))
    monkeypatch.setattr(N, "generic_per100g", lambda *a, **k: GENERIC)
    from foodscan import matching
    monkeypatch.setattr(matching, "set_level", lambda v: None)
    monkeypatch.setitem(fm.SETTINGS, "kcal_fallback", "auto")


def test_main_fallback_prices_the_missing_item_and_leaves_the_rest(patched_main, monkeypatch):
    monkeypatch.setattr(K, "default_chat", Chat({"orzo": ing(("cooked pasta", 1.0))}))
    monkeypatch.setenv("OPENAI_BASE_URL", "http://fake/v1")
    items = [_item(1, "tomato", 18.0, 100.0, "fake table"), _item(2, "orzo", None, 200.0), _item(3, "mystery", None, None)]
    items[2]["warnings"] = []
    fm._nutrition_fallback(items)
    t, o, m = items
    assert t["kcal"] == 18.0 and t["nutrition_provenance"] == {"kind": "table"}
    assert o["kcal"] == pytest.approx(2 * 158.0) and o["nutrition_source"] == "llm_ingredients" and o["nutrition_per_100g"]["kcal"] == 158.0
    assert o["nutrition_provenance"]["kind"] == "llm_ingredients" and o["nutrition_provenance"]["ingredients"][0]["matched"] == "pasta"
    assert not any("no nutrition data" in w for w in o["warnings"]) and any(w.startswith(fm.NUTRITION_PREFIX) and "LLM ingredient" in w for w in o["warnings"])
    assert m["kcal"] is None and m["nutrition_provenance"]["kind"] == "none"            # no mass (detection failure): not priced, flagged
    totals, tw = fm._totals(items)
    assert totals["kcal"] == pytest.approx(18.0 + 316.0) and "mystery" in tw[0] and "orzo" not in tw[0]
    s = fm._nutrition_summary(items)
    assert s == {"items_by_kind": {"table": 1, "llm_ingredients": 1, "none": 1}, "totals_incomplete": True, "totals_approximate": True}
    assert fm._status(items[:2]) == "ok"                                                # an LLM-priced item does not make the run partial


def test_main_chain_ends_in_flagged_generic_with_no_endpoint(patched_main):
    items = [_item(1, "orzo", None, 50.0)]
    fm._nutrition_fallback(items)
    it = items[0]
    assert it["kcal"] == 50.0 and it["nutrition_provenance"]["kind"] == "generic" and it["nutrition_source"] == "generic_fallback"
    assert any("generic nutrition (low confidence)" in w for w in it["warnings"])
    assert fm._nutrition_summary(items)["totals_incomplete"] is False and fm._status(items) == "ok"


def test_main_switch_off_keeps_the_old_contract(patched_main, monkeypatch):
    monkeypatch.setitem(fm.SETTINGS, "kcal_fallback", False)
    items = [_item(1, "orzo", None, 50.0)]
    fm._nutrition_fallback(items)
    assert items[0]["kcal"] is None and items[0]["nutrition_provenance"]["kind"] == "none" and any("no nutrition data" in w for w in items[0]["warnings"])
    assert fm._status(items) == "failed"


def test_price_recompute_path_uses_the_fallback(patched_main, monkeypatch):
    """_price (rename / recompute) goes down the same chain."""
    import foodscan.density_table as D
    monkeypatch.setattr(D, "estimate_mass", lambda *a, **k: {"kind": "grain", "mass_g": 120.0, "density_used_g_ml": 0.8, "mass_confidence": 0.5})
    monkeypatch.setattr(K, "default_chat", Chat({"farro": ing(("rice", 1.0))}))
    monkeypatch.setenv("OPENAI_BASE_URL", "http://fake/v1")
    it = {"name": "farro", "lookup_name": None, "volume_envelope_ml": 100.0, "mass_volume_ml": 100.0, "footprint_cm2": 20.0, "height_mm": 20.0, "warnings": []}
    fm._price(it)
    assert it["kcal"] == pytest.approx(1.2 * 130.0) and it["nutrition_provenance"]["kind"] == "llm_ingredients" and it["mass_g"] == 120.0
    assert it["nutrition_per_100g"]["kcal"] == 130.0


# ---- review fixes ----------------------------------------------------------------------------------------
def test_percentages_instead_of_fractions_are_accepted():
    per, prov, _ = price("fajita", Chat({"fajita": ing(("grilled chicken", 50), ("tomato", 30), ("olive oil", 20))}))
    assert prov["kind"] == "llm_ingredients" and per["kcal"] == pytest.approx(0.5 * 165 + 0.3 * 18 + 0.2 * 884)
    _, prov, _ = price("fajita2", Chat({"fajita2": ing(("tomato", 30), ("rice", 20))}))       # 50: neither fractions nor percentages
    assert prov["kind"] == "generic"


def test_head_noun_ignores_trailing_state_word():
    assert K.head_ok("pasta, cooked", {"matched": "pasta"})
    assert K.head_ok("rice (cooked)", {"matched": "Rice, white"})
    assert not K.head_ok("cooked farro", {"matched": "Cereal, cooked, NFS"})      # still rejected: head is farro
    assert not K.head_ok("tomato sauce", {"matched": "tomato"})


def test_summary_derives_kind_for_results_without_provenance():
    old = {"name": "x", "kcal": 50.0, "nutrition_source": "offline FNDDS"}
    gen = {"name": "y", "kcal": 50.0, "nutrition_source": "generic_fallback"}
    none = {"name": "z", "kcal": None}
    s = fm._nutrition_summary([old, gen, none])
    assert s["items_by_kind"] == {"table": 1, "generic": 1, "none": 1} and s["totals_incomplete"] and s["totals_approximate"]
    assert fm._nutrition_summary([old])["totals_incomplete"] is False
