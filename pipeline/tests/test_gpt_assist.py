"""Opt-in GPT calorie-density assist: mocked OpenAI client only, no network. Off by default; consent required; kcal/g only; L1 fallbacks."""
from __future__ import annotations

import copy
import io
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan import gpt_assist as ga  # noqa: E402
from foodscan import main as fm  # noqa: E402
from foodscan import nutrition as N  # noqa: E402
from _data_gate import needs_fndds  # noqa: E402

JPG = io.BytesIO()
Image.new("RGB", (8, 8), (200, 180, 60)).save(JPG, "JPEG")
CROPS = [JPG.getvalue()]
GEOM = {"carved": 200.0, "fp": 60.0, "hh": 40.0}


def _item(name="rice"):
    return {"id": 1, "name": name, "name_source": "vlm", "volume_ml": 200.0, "volume_envelope_ml": 200.0, "mass_volume_ml": 200.0,
            "footprint_cm2": 60.0, "height_mm": 40.0, "mask_color": "#e6194b", "mask_ids": [1], "warnings": []}


class FakeClient:
    """cl.responses.create: step 1 (name) then step 2 (pick of fndds_id, or text2 verbatim)."""

    def __init__(self, fndds_id="F1", fail=None, text2=None):
        self.fndds_id, self.fail, self.text2, self.calls = fndds_id, fail, text2, []
        self.responses = self

    def create(self, **kw):
        self.calls.append(kw)
        if self.fail:
            raise self.fail
        text = json.dumps({"name": "avocado", "confidence": 0.8}) if kw["instructions"] == ga.SYSTEM1 else (
            self.text2 or json.dumps({"name": "avocado", "differs_from_vlm": True, "is_composite": False, "components": [], "fndds_id": self.fndds_id,
                                      "density_id": "none", "adjusted_bulk_g_ml": 0.5, "density_reason": "", "kind_override": "pile", "kind_override_reason": "",
                                      "confidence": 0.7, "questions": []}))
        return type("R", (), {"output_text": text})()


def _wire(monkeypatch, client):
    made = []
    monkeypatch.setattr(ga, "_make_client", lambda: made.append(1) or client)
    return made


def _on(monkeypatch):
    monkeypatch.setitem(fm.SETTINGS, "gpt_assist", True)


def _price(consent, **kw):
    it = _item(**kw)
    fm._price(it, consent_gpt=consent, crops=CROPS)
    return it


def test_defaults():
    assert fm.SETTINGS["gpt_assist"] is False and fm.SETTINGS["gpt_model"] == "gpt-6.2-sol"
    with pytest.raises(ValueError):
        ga.check_model("gpt-astra-1")
    with pytest.raises(ValueError):
        ga.check_model("gpt-6-healthcare")


def test_off_byte_identical_and_client_never_built(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("client constructed while assist is off")
    monkeypatch.setattr(ga, "_make_client", boom)
    monkeypatch.setitem(sys.modules, "openai", type(sys)("openai"))
    sys.modules["openai"].OpenAI = boom
    base = _item()
    fm._price(base)
    for consent in (False, True):                                  # even with consent and crops, the setting being off means nothing is sent
        assert json.dumps(_price(consent), sort_keys=True) == json.dumps(base, sort_keys=True)
    assert "kcal_source" not in base and not any(k in base for k in fm.GPT_FIELDS)


def test_on_without_consent_is_l1(monkeypatch):
    _on(monkeypatch)
    made = _wire(monkeypatch, FakeClient())
    base = _item()
    fm._price(base)
    assert json.dumps(_price(False), sort_keys=True) == json.dumps(base, sort_keys=True) and not made


@needs_fndds
def test_on_with_consent_uses_gpt_kcal_per_g_mass_unchanged(monkeypatch):
    base = _item("rice")
    fm._price(base)
    _on(monkeypatch)
    cl = FakeClient("F1")
    _wire(monkeypatch, cl)
    it = _price(True)
    code = ga.candidates(["avocado", "rice"], 12, 9)["fn"][0]["code"]   # step 2 retrieves for GPT's name first, then the VLM name
    want = N.fndds_by_code(code)
    assert it["kcal_source"] == "gpt" and it["gpt_name"] == "avocado" and it["gpt_code"] == str(want["food_code"]) and it["gpt_model"] == "gpt-6.2-sol"
    assert it["kcal"] == pytest.approx(want["kcal"] * base["mass_g"] / 100) and it["kcal"] != base["kcal"]
    for k in ("mass_g", "density_g_per_ml", "kind", "volume_ml", "volume_envelope_ml", "mass_volume_ml", "mass_confidence"):   # GPT's density / kind / adjustment are ignored
        assert it[k] == base[k], k
    assert it["name"] == "rice" and len(cl.calls) == 2 and all(c["model"] == "gpt-6.2-sol" for c in cl.calls)


@pytest.mark.parametrize("how", ["error", "timeout", "none", "invalid", "badjson", "nokey"])
def test_fallbacks_to_l1(monkeypatch, how):
    base = _item()
    fm._price(base)
    _on(monkeypatch)
    if how == "nokey":
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.setitem(sys.modules, "dotenv", type(sys)("dotenv"))
        sys.modules["dotenv"].load_dotenv = lambda *a, **k: False
    else:
        _wire(monkeypatch, {"error": FakeClient(fail=RuntimeError("sk-secret boom")), "timeout": FakeClient(fail=TimeoutError()), "none": FakeClient("none"),
                            "invalid": FakeClient("F99"), "badjson": FakeClient(text2="not json")}[how])
    it = _price(True)
    assert it["kcal_source"] == "l1" and not any(k in it for k in fm.GPT_FIELDS)
    assert {k: v for k, v in it.items() if k != "kcal_source"} == base


def test_error_log_has_no_message(monkeypatch, capsys):
    _wire(monkeypatch, FakeClient(fail=RuntimeError("sk-secret boom")))
    assert ga.assist(CROPS, ["rice"], GEOM) is None
    out = capsys.readouterr().out
    assert "RuntimeError" in out and "sk-secret" not in out


@needs_fndds
def test_assist_never_returns_density_or_kind(monkeypatch):
    _wire(monkeypatch, FakeClient("F1"))
    a = ga.assist(CROPS, ["rice"], GEOM)
    assert set(a) == {"name", "code", "confidence", "per100", "composite", "model"}
    with pytest.raises(ValueError):
        ga.assist(CROPS, ["rice"], GEOM, model="gpt-astra-1")


@needs_fndds
def test_rename_drops_gpt_pick(monkeypatch):
    _on(monkeypatch)
    _wire(monkeypatch, FakeClient("F1"))
    it = _price(True)
    res = {"status": "ok", "warnings": [], "items": [it], "totals": {}}
    new = fm.recompute(res, {1: "broccoli"}, set())["items"][0]
    assert new["kcal_source"] == "l1" and not any(k in new for k in fm.GPT_FIELDS)


def test_eval_imports_shared_logic():
    from eval import agentic_food as af
    from eval import agentic_hybrid as ah
    for n in ("candidates", "SYSTEM1", "SYSTEM2", "SCHEMA1", "SCHEMA2", "payload_s1", "payload_s2", "s2_text", "geom_text"):
        assert getattr(af, n) is getattr(ga, n), n
    assert ah.pick_per100 is ga.pick_per100


@needs_fndds
def test_run_path_item_crops_and_gpt_items(monkeypatch, tmp_path):
    (tmp_path / "rgb").mkdir()
    (tmp_path / "masks").mkdir()
    for i in range(4):
        Image.new("RGB", (64, 48), (90, 90, 90)).save(tmp_path / "rgb" / f"{i:06d}.jpg")
        m = np.zeros((24, 32), np.uint8)
        m[4:4 + 4 * (i + 1), 4:4 + 4 * (i + 1)] = 1
        Image.fromarray(m).save(tmp_path / "masks" / f"{i:06d}.png")
    crops = ga.item_crops(tmp_path, tmp_path / "masks", [1])
    assert len(crops) == 3 and all(Image.open(io.BytesIO(c)).size[0] > 0 for c in crops)
    it = {**_item(), "mass_g": 150.0, "kcal": 1.0}
    items = [it]
    made = _wire(monkeypatch, FakeClient("F1"))
    fm._gpt_items(copy.deepcopy(items), tmp_path, tmp_path / "masks", True, False)          # not enabled: untouched, no client
    fm._gpt_items(items, tmp_path, tmp_path / "masks", False, True)                          # no consent: untouched, no client
    assert "kcal_source" not in it and not made
    fm._gpt_items(items, tmp_path, tmp_path / "masks", True, True)
    assert it["kcal_source"] == "gpt" and it["mass_g"] == 150.0 and it["kcal"] != 1.0
