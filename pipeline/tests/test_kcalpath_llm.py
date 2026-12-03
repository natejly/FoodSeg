"""kcalpath_llm: key handling, cache/offline/ledger/cap, agent loop and ToolBox sandbox, all with a MOCKED anthropic client (no network, no SDK needed)."""
import builtins
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import kcalpath_llm as L  # noqa: E402

FAKE_KEY = "sk-ant-FAKEKEY0123456789abcdefSECRET"


# ---- fakes ------------------------------------------------------------------------------------------------------------
class RateLimitError(Exception):
    pass


class Blk:
    def __init__(self, **kw):
        self.kw = kw

    def model_dump(self, exclude_none=True):
        return dict(self.kw)


def msg(blocks, stop="end_turn", inp=100, out=50, cr=0, cw=0, model="claude-opus-5-5-20260101"):
    return SimpleNamespace(content=blocks, stop_reason=stop, model=model,
                           usage=SimpleNamespace(input_tokens=inp, output_tokens=out, cache_read_input_tokens=cr, cache_creation_input_tokens=cw))


class FakeClient:
    """scripted responses; records every request (kwargs of messages.stream)."""

    def __init__(self, script):
        self.script, self.requests, self.fail_first = list(script), [], 0
        self.messages = self

    def stream(self, **kw):
        self.requests.append(kw)
        if self.fail_first:
            self.fail_first -= 1
            raise RateLimitError("429")
        m = self.script.pop(0)

        class Ctx:
            def __enter__(s):
                return s

            def __exit__(s, *a):
                return False

            def get_final_message(s):
                return m
        return Ctx()


def toy(tmp_path: Path) -> Path:
    def w(p, t):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t)
    w(tmp_path / "fndds/fndds_2019_2020_per100g.csv",
      "food_code,description,kcal,protein_g,carb_g,fat_g\n11000001,\"Rice, white, cooked\",130,2.7,28,0.3\n11000003,\"Apple, raw\",52,0.3,14,0.2\n")
    w(tmp_path / "nutrition_local.csv", "name,kcal,protein_g,carb_g,fat_g,source\nkiwi,61,1.1,14.7,0.5,USDA\n")
    h = "food,kind,bulk_density_g_ml,material_density_g_ml,synonyms,source,basis,is_estimate,uncertainty\n"
    w(tmp_path / "density/bulk_density.csv", h + "white rice cooked,pile,0.668,1.45,rice,USDA,cup 158 g,0,\n")
    w(tmp_path / "density/bulk_density_fao.csv", h)
    w(tmp_path / "density/fndds_cup_density.csv", "food_code,description,n_portions,density_g_ml,basis\n11000001,\"Rice, white, cooked\",2,0.69,1 cup\n")
    w(tmp_path / "density/ausnut_density.csv", "public_food_key,food_name,density_g_ml\n")
    w(tmp_path / "density/fao/fao_infoods_density_v2_values.csv", "food,density_g_ml,specific_gravity,biblio_id\n")
    return tmp_path


def script_two_turns():
    return [msg([Blk(type="text", text="searching"), Blk(type="tool_use", id="tu1", name="search_nutrition", input={"query": "cooked white rice", "k": 3})],
                stop="tool_use", cw=80),
            msg([Blk(type="text", text='{"ok": true}')], cr=80)]


def make(tmp_path, script, **kw):
    fake = FakeClient(script)
    be = L.AnthropicBackend(client=fake, sleep=lambda s: None)
    cl = L.LLMClient(be, cache_dir=tmp_path / "cache", **kw)
    return fake, cl


def run(cl, tmp_path, name="rice"):
    tb = L.ToolBox(toy(tmp_path / "data"))
    return L.run_agent(cl, "SYS", tb.tool_defs(), tb, f"Food: {name}", max_turns=5, tag="t"), tb


# ---- keys --------------------------------------------------------------------------------------------------------------
def test_key_lookup_order_and_empty(tmp_path):
    f1, f2 = tmp_path / "a.env", tmp_path / "b.env"
    f1.write_text("# c\nANTHROPIC_API_KEY=\nexport CLAUDE_KEY=''\n")
    f2.write_text(f'ANTHROPIC_API_KEY="{FAKE_KEY}"  \n')
    assert L.find_key({}, (str(f1),)) is None
    assert L.find_key({}, (str(f1), str(f2))) == FAKE_KEY
    assert L.find_key({"CLAUDE_KEY": "zzz"}, (str(f2),)) == "zzz"
    assert L.find_key({"ANTHROPIC_API_KEY": "yyy", "CLAUDE_KEY": "zzz"}, ()) == "yyy"
    with pytest.raises(SystemExit) as e:
        L.load_key({}, (str(f1),))
    assert "no Anthropic API key" in str(e.value)


def test_check_key_without_key_exits_2_without_network(monkeypatch, capsys):
    monkeypatch.setattr(L, "find_key", lambda *a, **k: None)
    assert L.main(["check-key"]) == 2
    assert capsys.readouterr().out.strip() == "no key"


# ---- request shape -----------------------------------------------------------------------------------------------------
def test_request_follows_model_rules(tmp_path):
    fake, cl = make(tmp_path, script_two_turns())
    run(cl, tmp_path)
    r = fake.requests[0]
    for bad in ("temperature", "top_p", "top_k", "thinking", "tool_choice"):
        assert bad not in r
    assert r["output_config"]["effort"] == "medium" and r["model"] == "claude-opus-5-5"
    assert r["system"][-1]["cache_control"] == {"type": "ephemeral"} and r["system"][-1]["text"] == "SYS"
    assert r["messages"][0] == {"role": "user", "content": "Food: rice"}
    assert cl.backend.metadata()["sampling"] == "temperature: not supported, default sampling"


# ---- cache / offline / ledger / cap --------------------------------------------------------------------------------------
def test_agent_loop_cache_hit_offline_and_ledger(tmp_path):
    fake, cl = make(tmp_path, script_two_turns())
    r1, tb = run(cl, tmp_path)
    assert r1["status"] == "ok" and r1["text"] == '{"ok": true}' and len(r1["tool_calls"]) == 1 and r1["n_turns"] == 2
    assert len(fake.requests) == 2 and cl.n_calls == 2
    # tool result was executed locally and sent back
    tr = fake.requests[1]["messages"][2]["content"][0]
    assert tr["type"] == "tool_result" and "Rice, white, cooked" in tr["content"]
    # second run: pure cache hits, no new client call
    fake2, cl2 = make(tmp_path, [])
    r2, _ = run(cl2, tmp_path)
    assert r2["text"] == r1["text"] and len(fake2.requests) == 0 and cl2.n_calls == 0 and r2["cached_turns"] == 2
    # offline replay through a client that has no SDK client at all
    cl3 = L.LLMClient(L.AnthropicBackend(), cache_dir=tmp_path / "cache", offline=True)
    r3, _ = run(cl3, tmp_path)
    assert r3["text"] == r1["text"]
    with pytest.raises(L.CacheMiss):
        run(cl3, tmp_path, name="never seen")
    # ledger: one line per real call, usd from PRICES, cache tokens recorded
    rows = [json.loads(x) for x in (tmp_path / "cache/ledger.jsonl").read_text().splitlines()]
    assert len(rows) == 2 and rows[0]["cache_creation_input_tokens"] == 80 and rows[1]["cache_read_input_tokens"] == 80
    want = (100 * 4 + 50 * 20 + 80 * 5.0) / 1e6
    assert rows[0]["usd"] == pytest.approx(want)
    assert cl.spend() == pytest.approx(want + (100 * 4 + 50 * 20 + 80 * 0.2) / 1e6)
    assert "calls 2" in _spend_out(tmp_path)


def _spend_out(tmp_path):
    import io
    import contextlib
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        L.main(["spend", "--cache", str(tmp_path / "cache")])
    return b.getvalue()


def test_hard_cap_raises_before_call(tmp_path):
    fake, cl = make(tmp_path, script_two_turns(), max_usd=0.0001)
    (tmp_path / "cache").mkdir(parents=True)
    (tmp_path / "cache/ledger.jsonl").write_text(json.dumps({"usd": 0.0002}) + "\n")
    with pytest.raises(L.BudgetExceeded):
        run(cl, tmp_path)
    assert fake.requests == []


def test_rate_limit_backoff_retries(tmp_path):
    fake, cl = make(tmp_path, [msg([Blk(type="text", text="hi")])])
    fake.fail_first = 2
    r = cl.chat("S", [], [{"role": "user", "content": "x"}])
    assert r["content"][0]["text"] == "hi" and len(fake.requests) == 3


def test_stop_reasons(tmp_path):
    fake, cl = make(tmp_path, [msg([Blk(type="text", text="no")], stop="refusal")])
    tb = L.ToolBox(toy(tmp_path / "data"))
    assert L.run_agent(cl, "S", tb.tool_defs(), tb, "x")["status"] == "refusal"
    fake, cl = make(tmp_path / "b", [msg([Blk(type="text", text="cut")], stop="max_tokens")])
    assert L.run_agent(cl, "S", tb.tool_defs(), tb, "x")["status"] == "max_tokens"
    # pause_turn: continue with the assistant turn appended, then finish
    fake, cl = make(tmp_path / "c", [msg([Blk(type="text", text="p")], stop="pause_turn"), msg([Blk(type="text", text="done")])])
    r = L.run_agent(cl, "S", tb.tool_defs(), tb, "x")
    assert r["status"] == "ok" and r["text"] == "done" and r["n_turns"] == 2


def test_max_turns_cap(tmp_path):
    loop = [msg([Blk(type="tool_use", id=f"t{i}", name="kinds", input={})], stop="tool_use") for i in range(10)]
    fake, cl = make(tmp_path, loop)
    tb = L.ToolBox(toy(tmp_path / "data"))
    r = L.run_agent(cl, "S", tb.tool_defs(), tb, "x", max_turns=3)
    assert r["status"] == "max_turns" and r["n_turns"] == 3 and len(fake.requests) == 3
    assert any(b.get("type") == "text" and "Tool budget exhausted" in b["text"] for b in fake.requests[2]["messages"][-1]["content"])


# ---- secrets + images ----------------------------------------------------------------------------------------------------
def test_key_never_written_and_images_hashed(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    img = tmp_path / "crop.jpg"
    img.write_bytes(b"\xff\xd8fakejpegbytes")
    fake, cl = make(tmp_path, [msg([Blk(type="text", text="ok")])])
    be_key_holder = L.AnthropicBackend(client=fake, key=FAKE_KEY)
    cl.backend = be_key_holder
    content = [L.image_block(img), {"type": "text", "text": f"Food: rice; header sk-ant-api03-{'x' * 30}"}]
    cl.chat("S", [], [{"role": "user", "content": content}])
    sent = fake.requests[0]["messages"][0]["content"][0]
    assert sent["source"]["data"] and "_path" not in sent                     # bytes go to the API, private marker does not
    blob = "".join(p.read_text() for p in (tmp_path / "cache").rglob("*") if p.is_file())
    assert FAKE_KEY not in blob and "sk-ant-api03-xxxx" not in blob
    assert "data_sha256" in blob and "fakejpegbytes" not in blob and str(img) in blob
    import base64
    assert base64.b64encode(b"\xff\xd8fakejpegbytes").decode() not in blob


def test_redact_headers():
    assert L.redact({"headers": {"x-api-key": "abc", "Authorization": "Bearer q", "ok": 1}}) == {"headers": {"x-api-key": "[REDACTED]", "Authorization": "[REDACTED]", "ok": 1}}


# ---- ToolBox ---------------------------------------------------------------------------------------------------------------
def test_toolbox_tools_and_caps(tmp_path):
    tb = L.ToolBox(toy(tmp_path / "data"), kcalml_csv=tmp_path / "absent.csv")
    assert {t["name"] for t in tb.tool_defs()} == set(L.ToolBox.NAMES)
    assert "11000001" in tb.execute("search_nutrition", {"query": "rice"})
    assert "household-measure density: 0.690" in tb.execute("nutrition", {"code": "11000001"})
    assert "white rice cooked" in tb.execute("search_density", {"query": "rice", "k": 3})
    assert "density stats" in tb.execute("density_stats", {"query": "rice"})
    assert "pile" in tb.execute("kinds", {})
    assert "table not available" in tb.execute("search_kcal_per_ml", {"query": "rice"})
    assert "unknown tool" in tb.execute("bash", {"cmd": "ls"})
    assert all(len(tb.execute("search_nutrition", {"query": "rice " * 50})) <= L.TOOL_CAP for _ in range(1))


def test_kcal_per_ml_table(tmp_path):
    csvp = tmp_path / "k.csv"
    csvp.write_text("food_code,description,kcal_per_100g,density_g_ml,kcal_per_ml,source,basis\n9001,\"Olive oil\",884,0.92,8.13,x,y\n")
    tb = L.ToolBox(toy(tmp_path / "data"), kcalml_csv=csvp)
    assert "8.13" in tb.execute("search_kcal_per_ml", {"query": "olive oil"})
    assert tb.lookup_kcal_ml("9001")["kcal100"] == 884


def test_toolbox_cannot_read_outside_data_dir(tmp_path, monkeypatch):
    data = toy(tmp_path / "data")
    secret = tmp_path / "secret.txt"
    secret.write_text("TOPSECRET")
    tb = L.ToolBox(data, kcalml_csv=tmp_path / "absent.csv")
    opened = []
    real_open = builtins.open
    real_read = Path.read_text

    def spy_open(f, *a, **k):
        opened.append(str(f))
        return real_open(f, *a, **k)

    def spy_read(self, *a, **k):
        opened.append(str(self))
        return real_read(self, *a, **k)
    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(Path, "read_text", spy_read)
    evil = [str(secret), "../secret.txt", "/etc/passwd", "../../../etc/passwd"]
    outs = []
    for n in L.ToolBox.NAMES:
        for e in evil:
            outs.append(tb.execute(n, {"query": e, "code": e, "k": e, "path": e}))
    assert not any("TOPSECRET" in o or "root:" in o for o in outs)
    assert all(Path(p).resolve().is_relative_to(Path(data).resolve()) for p in opened), opened
    assert opened, "tables should have been read"


def test_openai_backend_roundtrip():
    class R:
        def __init__(s, b):
            s.b = b

        def read(s):
            return json.dumps(s.b).encode()

        def __enter__(s):
            return s

        def __exit__(s, *a):
            return False
    seen = {}

    def opener(req, timeout=0):
        seen["url"], seen["body"] = req.full_url, json.loads(req.data)
        return R({"model": "qwen", "choices": [{"finish_reason": "tool_calls", "message": {"content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "kinds", "arguments": "{}"}}]}}], "usage": {"prompt_tokens": 7, "completion_tokens": 3}})
    be = L.OpenAICompatBackend("qwen", base_url="http://x/v1", opener=opener)
    tb = L.ToolBox.tool_defs()
    req = be.build_request("SYS", tb, [{"role": "user", "content": "hi"}], None, 100)
    out = be.complete(req)
    assert seen["url"] == "http://x/v1/chat/completions" and seen["body"]["tools"][0]["type"] == "function"
    assert out["stop_reason"] == "tool_use" and out["content"][0]["name"] == "kinds" and out["usage"]["input_tokens"] == 7
